from __future__ import annotations

import csv
import statistics
from pathlib import Path


FIELDS = [
    "timestamp",
    "label",
    "app",
    "system_power_w",
    "system_load_w",
    "system_voltage_v",
    "system_current_a",
    "thermal_warning",
]


def append_power_sample(sample: dict[str, float | str | None], label: str, path: Path, app: str | None = None) -> None:
    row = {field: sample.get(field) for field in FIELDS}
    row["label"] = label
    row["app"] = app or ""
    is_new = not path.exists()
    with path.open("a", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow(row)


def load_power_rows(path: Path) -> list[dict[str, float | str | None]]:
    if not path.exists():
        return []
    rows: list[dict[str, float | str | None]] = []
    with path.open(newline="") as fh:
        for row in csv.DictReader(fh):
            rows.append(
                {
                    "timestamp": to_float(row.get("timestamp")),
                    "label": row.get("label") or "",
                    "app": row.get("app") or "",
                    "system_power_w": to_float(row.get("system_power_w")),
                    "system_load_w": to_float(row.get("system_load_w")),
                    "system_voltage_v": to_float(row.get("system_voltage_v")),
                    "system_current_a": to_float(row.get("system_current_a")),
                    "thermal_warning": row.get("thermal_warning") or "",
                }
            )
    return rows


def app_power_stats(path: Path) -> dict[str, object]:
    rows = load_power_rows(path)
    apps = sorted({str(row["app"]) for row in rows if row.get("app")})
    stats: dict[str, object] = {}
    for app in apps:
        group = [row for row in rows if row.get("app") == app]
        watts = [row["system_power_w"] for row in group if isinstance(row.get("system_power_w"), float)]
        if not watts:
            continue
        stats[app] = {
            "count": len(watts),
            "power_mean": statistics.mean(watts),
            "power_stdev": statistics.pstdev(watts) if len(watts) > 1 else 0.0,
            "power_min": min(watts),
            "power_max": max(watts),
        }
    return stats


def power_stats(path: Path) -> dict[str, object]:
    rows = load_power_rows(path)
    labels = sorted({str(row["label"]) for row in rows if row.get("label")})
    stats: dict[str, object] = {}
    for label in labels:
        group = [row for row in rows if row["label"] == label]
        watts = [row["system_power_w"] for row in group if isinstance(row.get("system_power_w"), float)]
        loads = [row["system_load_w"] for row in group if isinstance(row.get("system_load_w"), float)]
        if not watts:
            continue
        stats[label] = {
            "count": len(watts),
            "power_mean": statistics.mean(watts),
            "power_stdev": statistics.pstdev(watts) if len(watts) > 1 else 0.0,
            "power_min": min(watts),
            "power_max": max(watts),
            "load_mean": statistics.mean(loads) if loads else None,
        }
    return stats


def classify_power(sample: dict[str, float | str | None], stats: dict[str, object]) -> dict[str, object]:
    power = sample.get("system_power_w")
    if not isinstance(power, float) or len(stats) < 2:
        return {"label": None, "confidence": 0.0}
    scored = []
    for label, raw in stats.items():
        if not isinstance(raw, dict):
            continue
        mean = raw.get("power_mean")
        stdev = max(float(raw.get("power_stdev") or 1.0), 0.5)
        if isinstance(mean, (float, int)):
            scored.append((abs(power - float(mean)) / stdev, label))
    if not scored:
        return {"label": None, "confidence": 0.0}
    scored.sort()
    confidence = 1.0
    if len(scored) > 1:
        confidence = min(1.0, max(0.0, (scored[1][0] - scored[0][0]) / 2))
    return {"label": scored[0][1], "confidence": confidence}


def to_float(value: str | None) -> float | None:
    if value in (None, "", "None"):
        return None
    try:
        return float(value)
    except ValueError:
        return None
