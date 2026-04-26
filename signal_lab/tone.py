from __future__ import annotations

import math
import wave
from pathlib import Path

def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def write_tone_wav(path: Path, frequency: float, volume: float, seconds: float, sweep_hz: float = 0.0) -> None:
    sample_rate = 48000
    total = max(1, int(sample_rate * seconds))
    volume = clamp(volume, 0.0, 0.2)
    frequency = clamp(frequency, 100.0, 20000.0)
    end_frequency = clamp(sweep_hz or frequency, 100.0, 20000.0)
    fade = min(int(sample_rate * 0.04), total // 2)

    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        frames = bytearray()
        phase = 0.0
        for i in range(total):
            t = i / max(total - 1, 1)
            current = frequency + (end_frequency - frequency) * t
            phase += 2 * math.pi * current / sample_rate
            envelope = 1.0
            if fade:
                envelope = min(1.0, i / fade, (total - i - 1) / fade)
            value = int(math.sin(phase) * volume * envelope * 32767)
            frames += int(value).to_bytes(2, byteorder="little", signed=True)
        wav.writeframes(frames)


def ffplay_tone_command(frequency: float, volume: float) -> list[str]:
    return [
        "ffplay",
        "-nodisp",
        "-autoexit",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency={frequency}:sample_rate=48000",
        "-af",
        f"volume={volume}",
    ]
