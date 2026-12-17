"""Scores for a next-day rainfall proxy and, separately, episode overlap."""

from __future__ import annotations

import numpy as np
import pandas as pd
from risk_trigger import TriggerConfig, process_prediction_history
from sklearn.metrics import average_precision_score, roc_auc_score


def _binary(values) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or not np.isin(values[~np.isnan(values)], [0, 1]).all():
        raise ValueError("Expected binary labels or missing targets")
    return values


def _ratio(numerator, denominator):
    return float(numerator / denominator) if denominator else None


def classify(labels, scores, cutoffs, *, calibration: bool = True) -> dict:
    """Per-row cutoffs allow pooling predictions with distinct training histories."""
    y = _binary(labels)
    p = np.asarray(scores, dtype=float)
    t = np.asarray(cutoffs, dtype=float)
    if p.shape != y.shape or t.shape not in ((), y.shape):
        raise ValueError("Unaligned predictions, labels or cutoffs")
    if ((p < 0) | (p > 1)).any() or not ((t >= 0) & (t <= 1)).all():
        raise ValueError("Expected scores and decision cutoffs in [0, 1]")
    keep = ~np.isnan(y) & ~np.isnan(p)
    result = {
        "rows": len(y),
        "n": int(keep.sum()),
        "unlabelled": int(np.isnan(y).sum()),
        "unscored": int(np.isnan(p).sum()),
    }
    predicted = (p >= t)[keep]
    y, p = y[keep], p[keep]
    tp = int(np.sum(predicted & (y == 1)))
    fp = int(predicted.sum()) - tp
    fn = int(y.sum()) - tp
    tn = len(y) - tp - fp - fn
    result.update(
        positives=int(y.sum()),
        prevalence=_ratio(y.sum(), len(y)),
        mean_score=float(p.mean()) if len(p) else None,
        average_precision=float(average_precision_score(y, p)) if y.sum() else None,
        roc_auc=float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) else None,
        precision=_ratio(tp, tp + fp),
        recall=_ratio(tp, tp + fn),
        f1=_ratio(2 * tp, 2 * tp + fp + fn),
        brier=float(np.mean((p - y) ** 2)) if len(y) else None,
        confusion=[[tn, fp], [fn, tp]],
    )
    if calibration:
        bins = []
        indices = np.minimum((p * 10).astype(int), 9)
        for group in range(10):
            sel = indices == group
            bins.append(
                {
                    "lower": group / 10,
                    "n": int(sel.sum()),
                    "mean_score": float(p[sel].mean()) if sel.any() else None,
                    "observed": float(y[sel].mean()) if sel.any() else None,
                }
            )
        result["calibration"] = bins
    return result


def _runs(mask: np.ndarray, dates: pd.DatetimeIndex):
    """Inclusive positional runs. A missing calendar day always separates episodes."""
    positions = np.flatnonzero(mask)
    if not len(positions):
        return
    first = last = int(positions[0])
    for pos in positions[1:]:
        if pos != last + 1 or (dates[pos] - dates[last]).days != 1:
            yield first, last
            first = int(pos)
        last = int(pos)
    yield first, last


def _day(timestamp: pd.Timestamp) -> str:
    return timestamp.date().isoformat()


def persistence(frame: pd.DataFrame, config: TriggerConfig, start=None, end=None) -> dict:
    """Process full score history before restricting to an inclusive target-date window.

    A trigger can overlap several stress runs. Each run uses the first overlapping
    activation. Missing labels cannot establish a false alarm.
    """
    if config.max_gap_days != 1:
        raise ValueError("This daily evaluation requires consecutive calendar observations")
    data = frame.reset_index(drop=True)
    feature = pd.to_datetime(data["date"])
    target = pd.to_datetime(data["target_date"])
    if not (target - feature == pd.Timedelta(days=1)).all():
        raise ValueError("Expected one-day target horizon")
    labels = _binary(data["y_true"])
    history = process_prediction_history(data, config=config)
    selected = history.target_date.between(
        start if start is not None else target.min(), end if end is not None else target.max()
    )
    if not selected.any():
        raise ValueError("Empty persistence window")
    history = history[selected]
    labels = labels[selected.to_numpy()]
    dates = pd.DatetimeIndex(history.target_date)
    active = history.trigger_active.to_numpy()
    streak = history.consecutive_high_count.to_numpy()
    runs = list(_runs(active, dates))
    triggers, sequences, waits, offsets = [], [], [], []
    origins = {}
    for a, b in runs:
        # In a continuous active run the first qualifying feature day precedes
        # activation by persistence_days - 1. Carry that origin across slices.
        origin = dates[a] - pd.Timedelta(days=int(streak[a]) - config.persistence_days)
        origins[a] = origin
        truth = labels[a : b + 1]
        outcome = "overlap" if np.any(truth == 1) else "unresolved" if np.isnan(truth).any() else "false"
        triggers.append(
            {
                "start": _day(dates[a]),
                "end": _day(dates[b]),
                "activation_target": _day(origin),
                "duration_days": b - a + 1,
                "outcome": outcome,
            }
        )
        if origin == dates[a]:
            waits.append(int(streak[a]) - 1)
    for a, b in _runs(labels == 1, dates):
        first = next((origins[i] for i, j in runs if i <= b and j >= a), None)
        offset = None if first is None else (first - dates[a]).days
        if offset is not None:
            offsets.append(offset)
        sequences.append(
            {"start": _day(dates[a]), "end": _day(dates[b]), "activation_minus_onset_days": offset}
        )
    return {
        "rows": len(history),
        "positive_days": int((labels == 1).sum()),
        "missing_dates": (dates[-1] - dates[0]).days + 1 - len(dates),
        "missing_scores": int(history.risk_score.isna().sum()),
        "missing_labels": int(np.isnan(labels).sum()),
        "qualifying_days": int((streak > 0).sum()),
        "longest_streak": int(streak.max()),
        "active_days": int(active.sum()),
        "episodes": len(triggers),
        "carry_in": int(active[0] and streak[0] > config.persistence_days),
        "detected": len(offsets),
        "missed": len(sequences) - len(offsets),
        "false_episodes": sum(row["outcome"] == "false" for row in triggers),
        "unresolved_episodes": sum(row["outcome"] == "unresolved" for row in triggers),
        "false_active_days": int((active & (labels == 0)).sum()),
        "unlabelled_active_days": int((active & np.isnan(labels)).sum()),
        "duration_days": [row["duration_days"] for row in triggers],
        "activation_wait_days": waits,
        "activation_minus_onset_days": offsets,
        "issue_lead_days": [1 - offset for offset in offsets],
        "trigger_episodes": triggers,
        "stress_sequences": sequences,
    }
