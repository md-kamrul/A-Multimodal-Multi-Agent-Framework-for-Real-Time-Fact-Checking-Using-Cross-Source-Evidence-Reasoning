import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

def compute_classification_metrics(y_true: list[str], y_pred: list[str]) -> dict:
    """Classification: accuracy, precision, recall, f1."""
    if not y_true or not y_pred:
        return {}
        
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average='macro', zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average='macro', zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average='macro', zero_division=0)),
        "f1_weighted": float(f1_score(y_true, y_pred, average='weighted', zero_division=0)),
    }

def compute_brier_score(confidences: list[float], correct: list[bool]) -> float:
    """Confidence calibration: Brier score."""
    if not confidences or not correct:
        return 0.0
    
    conf = np.array(confidences)
    corr = np.array(correct, dtype=float)
    return float(np.mean((conf - corr) ** 2))

def compute_ece(confidences: list[float], correct: list[bool], n_bins: int = 10) -> float:
    """Confidence calibration: Expected Calibration Error (ECE)."""
    if not confidences or not correct:
        return 0.0
        
    conf = np.array(confidences)
    corr = np.array(correct, dtype=float)
    
    bin_boundaries = np.linspace(0, 1, n_bins + 1)
    bin_lowers = bin_boundaries[:-1]
    bin_uppers = bin_boundaries[1:]
    
    ece = 0.0
    for bin_lower, bin_upper in zip(bin_lowers, bin_uppers):
        in_bin = (conf > bin_lower) & (conf <= bin_upper)
        prop_in_bin = np.mean(in_bin)
        
        if prop_in_bin > 0:
            accuracy_in_bin = np.mean(corr[in_bin])
            avg_confidence_in_bin = np.mean(conf[in_bin])
            ece += np.abs(avg_confidence_in_bin - accuracy_in_bin) * prop_in_bin
            
    return float(ece)

def compute_performance_metrics(latencies: list[float], llm_calls: list[int], searches: list[int]) -> dict:
    """Performance metrics."""
    res = {}
    if latencies:
        res["avg_latency"] = float(np.mean(latencies))
        res["median_latency"] = float(np.median(latencies))
        res["p95_latency"] = float(np.percentile(latencies, 95))
    if llm_calls:
        res["avg_llm_calls"] = float(np.mean(llm_calls))
    if searches:
        res["avg_searches"] = float(np.mean(searches))
    return res
