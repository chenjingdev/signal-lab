from __future__ import annotations

import math
import re
import statistics
import subprocess
import time
from dataclasses import dataclass

from .constants import WIFI_DEVICE

@dataclass
class Sample:
    timestamp: float
    label: str
    signal_dbm: float | None
    noise_dbm: float | None
    tx_rate_mbps: float | None
    mcs_index: float | None
    ping_ms: float | None


def run(cmd: list[str], timeout: float = 10.0) -> str:
    result = subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return result.stdout + result.stderr


def shell(cmd: str, timeout: float = 10.0) -> str:
    result = subprocess.run(
        cmd,
        shell=True,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return result.stdout + result.stderr


def ensure_wifi_power(on: bool) -> None:
    state = "on" if on else "off"
    run(["networksetup", "-setairportpower", WIFI_DEVICE, state], timeout=5)


def wifi_ip() -> str | None:
    out = run(["ifconfig", WIFI_DEVICE], timeout=5)
    match = re.search(r"\binet\s+(\d+\.\d+\.\d+\.\d+)", out)
    return match.group(1) if match else None


def gateway() -> str | None:
    out = run(["route", "-n", "get", "default"], timeout=5)
    match = re.search(r"\bgateway:\s+(\d+\.\d+\.\d+\.\d+)", out)
    return match.group(1) if match else None


def parse_float(pattern: str, text: str) -> float | None:
    match = re.search(pattern, text)
    if not match:
        return None
    try:
        return float(match.group(1))
    except ValueError:
        return None


def wifi_metrics() -> dict[str, float | None]:
    out = run(["system_profiler", "SPAirPortDataType"], timeout=12)
    return {
        "signal_dbm": parse_float(r"Signal / Noise:\s*(-?\d+)\s+dBm", out),
        "noise_dbm": parse_float(r"Signal / Noise:\s*-?\d+\s+dBm\s*/\s*(-?\d+)\s+dBm", out),
        "tx_rate_mbps": parse_float(r"Transmit Rate:\s*([0-9.]+)", out),
        "mcs_index": parse_float(r"MCS Index:\s*([0-9.]+)", out),
    }


def ping_gateway(count: int = 3) -> float | None:
    ip = wifi_ip()
    gw = gateway()
    if not ip or not gw:
        return None
    timeout = max(2, count + 1)
    out = shell(f"ping -c {count} -i 0.2 -S {ip} {gw}", timeout=timeout)
    match = re.search(r"round-trip min/avg/max/stddev = [0-9.]+/([0-9.]+)/", out)
    if match:
        return float(match.group(1))
    times = [float(x) for x in re.findall(r"time=([0-9.]+)\s*ms", out)]
    return statistics.mean(times) if times else None


def read_sample(label: str, ping_count: int = 3) -> Sample:
    ping_ms = ping_gateway(ping_count)
    metrics = wifi_metrics()
    metrics["ping_ms"] = ping_ms
    return Sample(timestamp=time.time(), label=label, **metrics)


def sample_to_dict(sample: Sample) -> dict[str, float | str | None]:
    return {
        "timestamp": sample.timestamp,
        "label": sample.label,
        "signal_dbm": sample.signal_dbm,
        "noise_dbm": sample.noise_dbm,
        "tx_rate_mbps": sample.tx_rate_mbps,
        "mcs_index": sample.mcs_index,
        "ping_ms": sample.ping_ms,
    }


def sample_from_dict(data: dict[str, object], label: str) -> Sample:
    return Sample(
        timestamp=float(data.get("timestamp") or time.time()),
        label=label,
        signal_dbm=coerce_float(data.get("signal_dbm")),
        noise_dbm=coerce_float(data.get("noise_dbm")),
        tx_rate_mbps=coerce_float(data.get("tx_rate_mbps")),
        mcs_index=coerce_float(data.get("mcs_index")),
        ping_ms=coerce_float(data.get("ping_ms")),
    )


def coerce_float(value: object) -> float | None:
    if value in (None, "", "None"):
        return None
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None

def format_sample(sample: Sample) -> str:
    return (
        f"signal={fmt(sample.signal_dbm)}dBm "
        f"noise={fmt(sample.noise_dbm)}dBm "
        f"rate={fmt(sample.tx_rate_mbps)}Mbps "
        f"mcs={fmt(sample.mcs_index)} "
        f"ping={fmt(sample.ping_ms)}ms"
    )


def fmt(value: float | None) -> str:
    if value is None:
        return "?"
    return f"{value:.1f}" if isinstance(value, float) and not value.is_integer() else str(int(value))


def read_power_telemetry() -> dict[str, float | str | None]:
    out = run(["ioreg", "-rn", "AppleSmartBattery"], timeout=5)

    def raw_number(name: str) -> float | None:
        match = re.search(rf'"{re.escape(name)}"\s*=\s*(-?\d+(?:\.\d+)?)', out)
        return float(match.group(1)) if match else None

    power_mw = raw_number("SystemPowerIn")
    load_mw = raw_number("SystemLoad")
    voltage_mv = raw_number("SystemVoltageIn")
    current_ma = raw_number("SystemCurrentIn")

    return {
        "timestamp": time.time(),
        "system_power_w": power_mw / 1000 if power_mw is not None else None,
        "system_load_w": load_mw / 1000 if load_mw is not None else None,
        "system_voltage_v": voltage_mv / 1000 if voltage_mv is not None else None,
        "system_current_a": current_ma / 1000 if current_ma is not None else None,
        "thermal_warning": thermal_warning(),
    }


def thermal_warning() -> str:
    out = run(["pmset", "-g", "therm"], timeout=5)
    if "No thermal warning level has been recorded" in out:
        return "OK"
    match = re.search(r"thermal warning level.*?:\s*(.+)", out, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return "unknown"


def frontmost_app() -> str:
    out = run(
        [
            "osascript",
            "-e",
            'tell application "System Events" to get name of first application process whose frontmost is true',
        ],
        timeout=3,
    )
    first = out.strip().splitlines()[0] if out.strip() else ""
    return first or "unknown"


def read_audio_telemetry(device: str = "0", duration: float = 0.75, sample_rate: int = 16000) -> dict[str, float | str | None]:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "avfoundation",
        "-i",
        f":{device}",
        "-t",
        str(duration),
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-f",
        "s16le",
        "-",
    ]
    try:
        result = subprocess.run(cmd, check=False, capture_output=True, timeout=duration + 4)
        if result.returncode != 0 or not result.stdout:
            error = result.stderr.decode("utf-8", errors="replace").strip() or "no audio samples"
            return audio_error(error)

        import numpy as np

        samples = np.frombuffer(result.stdout, dtype=np.int16).astype(np.float32) / 32768.0
        if samples.size == 0:
            return audio_error("no audio samples")

        rms = float(np.sqrt(np.mean(samples * samples)))
        window = np.hanning(samples.size)
        spectrum = np.abs(np.fft.rfft(samples * window))
        freqs = np.fft.rfftfreq(samples.size, 1 / sample_rate)

        def db(value: float) -> float:
            return 20 * math.log10(max(value, 0.000001))

        def band_db(low: float, high: float) -> float:
            mask = (freqs >= low) & (freqs < high)
            if not np.any(mask):
                return -120.0
            return db(float(np.mean(spectrum[mask])) / max(samples.size, 1))

        total = float(np.sum(spectrum))
        centroid = float(np.sum(freqs * spectrum) / total) if total else 0.0

        return {
            "timestamp": time.time(),
            "level_db": db(rms),
            "low_db": band_db(20, 250),
            "mid_db": band_db(250, 4000),
            "high_db": band_db(4000, 8000),
            "centroid_hz": centroid,
            "error": None,
        }
    except Exception as exc:
        return audio_error(str(exc))


def audio_telemetry_from_pcm(raw: bytes, sample_rate: int = 16000) -> dict[str, float | str | None]:
    try:
        import numpy as np

        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        if samples.size == 0:
            return audio_error("no audio samples")

        rms = float(np.sqrt(np.mean(samples * samples)))
        window = np.hanning(samples.size)
        spectrum = np.abs(np.fft.rfft(samples * window))
        freqs = np.fft.rfftfreq(samples.size, 1 / sample_rate)

        def db(value: float) -> float:
            return 20 * math.log10(max(value, 0.000001))

        def band_db(low: float, high: float) -> float:
            mask = (freqs >= low) & (freqs < high)
            if not np.any(mask):
                return -120.0
            return db(float(np.mean(spectrum[mask])) / max(samples.size, 1))

        total = float(np.sum(spectrum))
        centroid = float(np.sum(freqs * spectrum) / total) if total else 0.0

        return {
            "timestamp": time.time(),
            "level_db": db(rms),
            "low_db": band_db(20, 250),
            "mid_db": band_db(250, 4000),
            "high_db": band_db(4000, 8000),
            "centroid_hz": centroid,
            "error": None,
        }
    except Exception as exc:
        return audio_error(str(exc))


def audio_error(message: str) -> dict[str, float | str | None]:
    return {
        "timestamp": time.time(),
        "level_db": None,
        "low_db": None,
        "mid_db": None,
        "high_db": None,
        "centroid_hz": None,
        "error": message,
    }
