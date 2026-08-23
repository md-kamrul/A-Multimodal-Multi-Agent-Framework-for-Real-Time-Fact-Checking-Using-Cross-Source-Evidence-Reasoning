import asyncio
import json
import logging
import shutil
from pathlib import Path
from typing import Optional

from backend.config import get_settings
from backend.models.schemas import FactCheckReport
import backend.services.reporting as reporting

logger = logging.getLogger(__name__)

settings = get_settings()


def _write_bytes(path: Path, content: bytes) -> None:
    path.write_bytes(content)


def _read_bytes(path: Path) -> bytes:
    return path.read_bytes()


def _write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def init_directories() -> None:
    """Initialize all required directories from config."""
    settings.ensure_directories()


async def save_uploaded_file(content: bytes, filename: str, fact_check_id: str) -> str:
    """Save an uploaded file and optionally copy it to images directory."""
    init_directories()
    
    # Create fact check specific upload directory
    ext = Path(filename).suffix
    new_filename = f"{fact_check_id}{ext}"
    upload_path = settings.uploads_dir / new_filename
    
    await asyncio.to_thread(_write_bytes, upload_path, content)
    logger.info(f"Saved uploaded file to {upload_path}")
    
    # If image, copy to images directory
    if ext.lower() in [".jpg", ".jpeg", ".png", ".webp"]:
        image_path = settings.images_dir / new_filename
        await asyncio.to_thread(shutil.copy, upload_path, image_path)
        logger.info(f"Copied image to {image_path}")
        return str(image_path)
        
    return str(upload_path)


async def save_json(data: dict, subdir: str, filename: str) -> str:
    """Save a dictionary to a JSON file in a specified subdirectory."""
    init_directories()
    
    dir_path = Path(settings.data_dir) / subdir
    dir_path.mkdir(parents=True, exist_ok=True)
    
    file_path = dir_path / filename
    json_str = json.dumps(data, indent=2, ensure_ascii=False)
    
    await asyncio.to_thread(_write_text, file_path, json_str)
    return str(file_path)


async def load_json(subdir: str, filename: str) -> Optional[dict]:
    """Load a dictionary from a JSON file in a specified subdirectory."""
    file_path = Path(settings.data_dir) / subdir / filename
    if not file_path.exists():
        return None
        
    try:
        json_str = await asyncio.to_thread(_read_text, file_path)
        return json.loads(json_str)
    except Exception as e:
        logger.error(f"Error reading JSON from {file_path}: {e}")
        return None


def get_cache_path(key: str) -> Path:
    """Get the path for a cache file given a key."""
    init_directories()
    # Replace potentially invalid characters
    safe_key = "".join(c if c.isalnum() else "_" for c in key)
    return settings.cache_dir / f"{safe_key}.json"


async def save_report(report: FactCheckReport, fact_check_id: str, format: str) -> str:
    """Save a generated report in the specified format."""
    init_directories()
    
    filename = f"{fact_check_id}.{format.lower()}"
    report_path = settings.reports_dir / filename
    
    if format.lower() == "json":
        json_str = reporting.generate_json_report(report)
        await asyncio.to_thread(_write_text, report_path, json_str)
    elif format.lower() == "txt":
        txt_str = reporting.generate_text_report(report)
        await asyncio.to_thread(_write_text, report_path, txt_str)
    elif format.lower() == "pdf":
        # Note: PDF generation might be synchronous and write directly to the path
        await asyncio.to_thread(reporting.generate_pdf_report, report, str(report_path))
    else:
        raise ValueError(f"Unsupported report format: {format}")
        
    logger.info(f"Saved {format} report to {report_path}")
    return str(report_path)


async def delete_fact_check_files(fact_check_id: str) -> None:
    """Delete all files associated with a specific fact check ID."""
    try:
        # We need to search through all directories for files containing the fact_check_id
        dirs_to_check = [
            settings.uploads_dir,
            settings.images_dir,
            settings.ocr_dir,
            settings.search_results_dir,
            settings.evidence_dir,
            settings.reports_dir
        ]
        
        deleted_count = 0
        for directory in dirs_to_check:
            if not directory.exists():
                continue
                
            for file_path in directory.glob(f"*{fact_check_id}*"):
                if file_path.is_file():
                    await asyncio.to_thread(file_path.unlink)
                    deleted_count += 1
                    
        logger.info(f"Deleted {deleted_count} files associated with fact check {fact_check_id}")
    except Exception as e:
        logger.error(f"Error deleting files for fact check {fact_check_id}: {e}")
