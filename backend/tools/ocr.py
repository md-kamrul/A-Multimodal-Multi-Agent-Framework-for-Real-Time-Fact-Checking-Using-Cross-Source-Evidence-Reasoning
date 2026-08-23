import logging
from typing import Any, Dict, List, Optional
import os

from PIL import Image, ImageEnhance, ImageFilter

logger = logging.getLogger(__name__)

# Lazy loading of EasyOCR to save memory when not in use
_reader = None

def _get_reader(languages: List[str]):
    global _reader
    if _reader is None:
        try:
            import easyocr
            # easyocr uses ['en', 'bn'] for languages
            logger.info("Initializing EasyOCR reader...")
            _reader = easyocr.Reader(languages, gpu=True) # Will fallback to CPU if GPU not available
        except ImportError:
            logger.error("easyocr is not installed.")
            raise
    return _reader

def preprocess_image(image: Image.Image) -> Image.Image:
    """
    Preprocess image for better OCR results.
    Includes contrast enhancement and denoising.
    """
    # Convert to RGB if not
    if image.mode != 'RGB':
        image = image.convert('RGB')
        
    # Enhance contrast
    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(1.5)
    
    # Sharpness
    enhancer = ImageEnhance.Sharpness(image)
    image = enhancer.enhance(1.2)
    
    return image

def extract_text(image_path: str, languages: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Extract text from an image using EasyOCR.
    Supports English and Bangla by default.
    
    Returns a dictionary containing:
    - text: The full extracted text
    - confidence: The average confidence score
    - regions: List of bounding boxes and text
    """
    if languages is None:
        languages = ['en', 'bn']
        
    if not os.path.exists(image_path):
        logger.error(f"Image not found at path: {image_path}")
        return {"text": "", "confidence": 0.0, "regions": []}

    try:
        # Preprocess the image
        img = Image.open(image_path)
        img = preprocess_image(img)
        
        # Save temp image for easyocr to read (easyocr accepts path or numpy array)
        import numpy as np
        img_np = np.array(img)
        
        reader = _get_reader(languages)
        
        # Read text
        results = reader.readtext(img_np)
        
        full_text = []
        regions = []
        total_confidence = 0.0
        
        for bbox, text, conf in results:
            full_text.append(text)
            regions.append({
                "bbox": [[int(coord) for coord in point] for point in bbox],
                "text": text,
                "confidence": float(conf)
            })
            total_confidence += conf
            
        avg_confidence = total_confidence / len(results) if results else 0.0
        
        return {
            "text": " ".join(full_text),
            "confidence": avg_confidence,
            "regions": regions
        }
        
    except Exception as e:
        logger.error(f"OCR processing failed for {image_path}: {e}")
        return {"text": "", "confidence": 0.0, "regions": []}
