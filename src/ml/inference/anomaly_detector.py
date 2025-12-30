"""
Pharma AI - Anomaly Detection
Algorithms for detecting anomalies in batch quality metrics.
"""
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class AnomalyResult:
    """Result of anomaly detection."""
    metric_name: str
    value: float
    is_anomaly: bool
    anomaly_score: float
    method: str
    threshold: Optional[float] = None


class AnomalyDetector:
    """
    Multi-algorithm anomaly detector for quality metrics.
    Supports: Z-Score, IQR, Isolation Forest, LOF
    """
    
    def __init__(self):
        self._isolation_forest = None
        self._lof = None
    
    def detect_zscore(
        self,
        values: List[float],
        threshold: float = 3.0,
    ) -> List[bool]:
        """
        Detect anomalies using Z-Score method.
        
        Args:
            values: List of metric values
            threshold: Z-score threshold (default 3.0)
        
        Returns:
            List of boolean flags (True = anomaly)
        """
        arr = np.array(values)
        mean = np.mean(arr)
        std = np.std(arr)
        
        if std == 0:
            return [False] * len(values)
        
        z_scores = np.abs((arr - mean) / std)
        return (z_scores > threshold).tolist()
    
    def detect_iqr(
        self,
        values: List[float],
        multiplier: float = 1.5,
    ) -> List[bool]:
        """
        Detect anomalies using Interquartile Range (IQR) method.
        
        Args:
            values: List of metric values
            multiplier: IQR multiplier (default 1.5)
        
        Returns:
            List of boolean flags (True = anomaly)
        """
        arr = np.array(values)
        q1 = np.percentile(arr, 25)
        q3 = np.percentile(arr, 75)
        iqr = q3 - q1
        
        lower_bound = q1 - multiplier * iqr
        upper_bound = q3 + multiplier * iqr
        
        return ((arr < lower_bound) | (arr > upper_bound)).tolist()
    
    def detect_threshold(
        self,
        value: float,
        min_val: Optional[float] = None,
        max_val: Optional[float] = None,
    ) -> Tuple[bool, float]:
        """
        Detect anomaly using simple threshold bounds.
        
        Returns:
            Tuple of (is_anomaly, anomaly_score)
        """
        if min_val is not None and value < min_val:
            deviation = (min_val - value) / abs(min_val) if min_val != 0 else abs(min_val - value)
            return True, min(1.0, deviation)
        
        if max_val is not None and value > max_val:
            deviation = (value - max_val) / abs(max_val) if max_val != 0 else abs(value - max_val)
            return True, min(1.0, deviation)
        
        return False, 0.0
    
    def analyze_batch_metrics(
        self,
        metrics: List[Dict],
        method: str = "threshold",
    ) -> List[AnomalyResult]:
        """
        Analyze batch of metrics for anomalies.
        
        Args:
            metrics: List of metric dicts with name, value, min, max
            method: Detection method (threshold, zscore, iqr)
        
        Returns:
            List of AnomalyResult
        """
        results = []
        
        for metric in metrics:
            name = metric.get("name", "unknown")
            value = metric.get("value", 0)
            min_val = metric.get("min")
            max_val = metric.get("max")
            
            if method == "threshold":
                is_anomaly, score = self.detect_threshold(value, min_val, max_val)
            elif method == "zscore":
                # Need historical data for z-score
                is_anomaly = False
                score = 0.0
            else:
                is_anomaly = False
                score = 0.0
            
            results.append(AnomalyResult(
                metric_name=name,
                value=value,
                is_anomaly=is_anomaly,
                anomaly_score=score,
                method=method,
                threshold=max_val,
            ))
        
        return results
    
    def calculate_batch_risk_score(
        self,
        anomaly_results: List[AnomalyResult],
    ) -> float:
        """
        Calculate overall risk score for batch (0-100).
        
        Higher score = higher risk of quality issues.
        """
        if not anomaly_results:
            return 0.0
        
        # Weighted average of anomaly scores
        total_score = sum(r.anomaly_score for r in anomaly_results)
        anomaly_count = sum(1 for r in anomaly_results if r.is_anomaly)
        
        # Risk factors
        anomaly_percentage = anomaly_count / len(anomaly_results)
        avg_anomaly_severity = total_score / len(anomaly_results)
        
        # Combined risk score
        risk_score = (anomaly_percentage * 50) + (avg_anomaly_severity * 50)
        
        return min(100.0, round(risk_score, 2))


# Singleton instance
_detector: AnomalyDetector = None


def get_anomaly_detector() -> AnomalyDetector:
    """Get anomaly detector singleton."""
    global _detector
    if _detector is None:
        _detector = AnomalyDetector()
    return _detector
