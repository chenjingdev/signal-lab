from __future__ import annotations

import csv
import json
import math
import statistics
from pathlib import Path

from .telemetry import Sample

def append_sample(sample: Sample, path: Path) -> None:
    is_new = not path.exists()
    with path.open("a", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(sample.__dict__.keys()))
        if is_new:
            writer.writeheader()
        writer.writerow(sample.__dict__)


def load_samples(path: Path) -> list[Sample]:
    if not path.exists():
        return []
    samples: list[Sample] = []
    with path.open(newline="") as fh:
        for row in csv.DictReader(fh):
            samples.append(
                Sample(
                    timestamp=float(row["timestamp"]),
                    label=row["label"],
                    signal_dbm=to_float(row["signal_dbm"]),
                    noise_dbm=to_float(row["noise_dbm"]),
                    tx_rate_mbps=to_float(row["tx_rate_mbps"]),
                    mcs_index=to_float(row["mcs_index"]),
                    ping_ms=to_float(row["ping_ms"]),
                )
            )
    return samples


def to_float(value: str | None) -> float | None:
    if value in (None, "", "None"):
        return None
    return float(value)


def feature_vector(sample: Sample) -> dict[str, float]:
    raw = sample.__dict__
    return {
        key: float(raw[key])
        for key in ("signal_dbm", "noise_dbm", "tx_rate_mbps", "mcs_index", "ping_ms")
        if raw[key] is not None
    }


def train(path: Path, model_path: Path) -> dict[str, object]:
    samples = load_samples(path)
    labels = sorted({sample.label for sample in samples})
    if len(labels) < 2:
        raise SystemExit("Need at least two labels, for example present and away.")

    features = ["signal_dbm", "noise_dbm", "tx_rate_mbps", "mcs_index", "ping_ms"]
    model: dict[str, object] = {"labels": {}, "features": features}
    for label in labels:
        group = [sample for sample in samples if sample.label == label]
        stats = {}
        for feature in features:
            values = [getattr(sample, feature) for sample in group if getattr(sample, feature) is not None]
            if values:
                stats[feature] = {
                    "mean": statistics.mean(values),
                    "stdev": statistics.pstdev(values) or 1.0,
                    "count": len(values),
                }
        model["labels"][label] = stats

    model_path.write_text(json.dumps(model, indent=2), encoding="utf-8")
    return model


def classify(sample: Sample, model: dict[str, object]) -> tuple[str, float]:
    scores: dict[str, float] = {}
    values = feature_vector(sample)
    for label, stats in model["labels"].items():  # type: ignore[index, union-attr]
        score = 0.0
        used = 0
        for feature, value in values.items():
            feature_stats = stats.get(feature)  # type: ignore[union-attr]
            if not feature_stats:
                continue
            mean = feature_stats["mean"]
            stdev = max(feature_stats["stdev"], 0.5)
            score += ((value - mean) / stdev) ** 2
            used += 1
        scores[label] = score / used if used else math.inf

    ranked = sorted(scores.items(), key=lambda item: item[1])
    if len(ranked) == 1:
        return ranked[0][0], 0.0
    margin = ranked[1][1] - ranked[0][1]
    confidence = 1.0 / (1.0 + math.exp(-margin))
    return ranked[0][0], confidence
