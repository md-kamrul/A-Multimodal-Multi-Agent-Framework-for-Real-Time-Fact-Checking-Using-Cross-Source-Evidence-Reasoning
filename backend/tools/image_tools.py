import base64
import io
import logging
import os
import uuid
from typing import Dict, Any, Optional

from PIL import Image, ExifTags

logger = logging.getLogger(__name__)

SUPPORTED_FORMATS = {'JPEG', 'PNG', 'GIF', 'WEBP', 'BMP'}

def load_and_validate_image(file_path: str) -> Image.Image:
    """
    Load an image from disk and validate its format and integrity.
    Raises ValueError if invalid or corrupted.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Image not found: {file_path}")
        
    try:
        img = Image.open(file_path)
        img.verify() # Verify integrity
        
        if img.format not in SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported image format: {img.format}. Supported: {SUPPORTED_FORMATS}")
            
        # Reopen because verify() closes the file pointer in some Pillow versions
        return Image.open(file_path)
    except Exception as e:
        logger.error(f"Image validation failed for {file_path}: {e}")
        raise ValueError(f"Invalid or corrupted image: {e}")


def encode_image_base64(file_path: str, max_size: int = 2048) -> str:
    """
    Load, resize (if needed), and base64 encode an image for OpenAI Vision API.
    Limits the longest side to max_size.
    """
    try:
        img = load_and_validate_image(file_path)
        
        # Resize if too large
        width, height = img.size
        if width > max_size or height > max_size:
            ratio = min(max_size / width, max_size / height)
            new_size = (int(width * ratio), int(height * ratio))
            img = img.resize(new_size, Image.Resampling.LANCZOS)
            
        # Convert to RGB if necessary (e.g. for RGBA PNGs being saved as JPEG)
        if img.mode in ('RGBA', 'P') and img.format == 'JPEG':
            img = img.convert('RGB')
            
        # Encode to base64
        buffered = io.BytesIO()
        save_format = img.format if img.format else 'JPEG'
        img.save(buffered, format=save_format)
        
        img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
        
        # Return with data URI prefix
        mime_type = f"image/{save_format.lower()}"
        return f"data:{mime_type};base64,{img_str}"
        
    except Exception as e:
        logger.error(f"Failed to encode image {file_path}: {e}")
        raise


def extract_metadata(file_path: str) -> Dict[str, Any]:
    """
    Extract EXIF metadata from an image.
    Returns date, location, and camera info if available.
    """
    metadata = {}
    try:
        img = Image.open(file_path)
        metadata['format'] = img.format
        metadata['mode'] = img.mode
        metadata['size'] = img.size
        
        exif = img.getexif()
        if exif:
            exif_dict = {}
            for tag_id, value in exif.items():
                tag = ExifTags.TAGS.get(tag_id, tag_id)
                
                # Filter out raw byte data which is not JSON serializable
                if isinstance(value, bytes):
                    continue
                    
                exif_dict[tag] = value
                
            metadata['exif'] = exif_dict
            
            # Extract common useful fields specifically
            if 'DateTimeOriginal' in exif_dict:
                metadata['date_taken'] = exif_dict['DateTimeOriginal']
            if 'Make' in exif_dict and 'Model' in exif_dict:
                metadata['camera'] = f"{exif_dict['Make']} {exif_dict['Model']}"
                
        # GPS Info is in a separate IFD
        if hasattr(img, '_getexif') and img._getexif() is not None:
            exif_data = img._getexif()
            for tag_id, value in exif_data.items():
                if ExifTags.TAGS.get(tag_id) == 'GPSInfo':
                    # Extracting actual coordinates is complex, just store the raw struct for now
                    metadata['has_gps'] = True
                    break
                    
    except Exception as e:
        logger.warning(f"Failed to extract metadata from {file_path}: {e}")
        
    return metadata


def save_uploaded_image(file_content: bytes, filename: str, upload_dir: str) -> str:
    """
    Save uploaded bytes to the upload directory with a safe name.
    Returns the absolute path to the saved file.
    """
    os.makedirs(upload_dir, exist_ok=True)
    
    # Generate safe unique filename
    ext = os.path.splitext(filename)[1].lower()
    if not ext:
        ext = '.jpg' # default
        
    safe_filename = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(upload_dir, safe_filename)
    
    with open(file_path, 'wb') as f:
        f.write(file_content)
        
    return os.path.abspath(file_path)
