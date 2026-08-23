import json
import os
from typing import List, Dict, Any
from backend.models.schemas import EvaluationSample
from research.datasets.dataset_schema import AnnotatedSample

def load_dataset(path: str) -> List[EvaluationSample]:
    """Load evaluation dataset from JSON file."""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [EvaluationSample(**item) for item in data]

def save_dataset(samples: List[EvaluationSample], path: str) -> None:
    """Save evaluation dataset to JSON file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump([s.model_dump(mode='json') for s in samples], f, indent=2, ensure_ascii=False)

def dataset_stats(samples: List[EvaluationSample]) -> Dict[str, Any]:
    """Summary statistics (total, by verdict, by language, by input type)."""
    stats = {
        "total": len(samples),
        "by_verdict": {},
        "by_language": {},
        "by_input_type": {}
    }
    for s in samples:
        v = s.ground_truth.value
        l = s.language
        i = s.input_type.value
        
        stats["by_verdict"][v] = stats["by_verdict"].get(v, 0) + 1
        stats["by_language"][l] = stats["by_language"].get(l, 0) + 1
        stats["by_input_type"][i] = stats["by_input_type"].get(i, 0) + 1
        
    return stats
