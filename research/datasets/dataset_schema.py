from pydantic import BaseModel, Field
from backend.models.schemas import EvaluationSample

class AnnotatedSample(EvaluationSample):
    """Extended sample with annotation metadata."""
    annotator: str = ""
    annotation_date: str = ""
    annotation_notes: str = ""
    difficulty: str = "medium"  # easy, medium, hard
