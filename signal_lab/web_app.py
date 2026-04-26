from __future__ import annotations

import subprocess
import tempfile
import threading
import time
import webbrowser
from pathlib import Path

from .constants import POWER_DATA_PATH
from .dashboard import HTML
from .model import append_sample
from .power_model import app_power_stats, append_power_sample, classify_power, power_stats
from .telemetry import (
    audio_telemetry_from_pcm,
    audio_error,
    ensure_wifi_power,
    frontmost_app,
    read_power_telemetry,
    read_sample,
    sample_from_dict,
    sample_to_dict,
)
from .tone import clamp, ffplay_tone_command, write_tone_wav

def cmd_web(args: argparse.Namespace) -> None:
    try:
        from flask import Flask, Response, jsonify, request
    except ImportError as exc:
        raise SystemExit("Flask is required for web mode. Install flask or use collect/status.") from exc

    if args.wifi_on:
        ensure_wifi_power(True)
        time.sleep(args.warmup)

    app = Flask(__name__)
    history: list[dict[str, float | str | None]] = []
    thermal_history: list[dict[str, float | str | None]] = []
    audio_history: list[dict[str, float | str | None]] = []
    history_lock = threading.Lock()
    label_lock = threading.Lock()
    power_label_lock = threading.Lock()
    tone_lock = threading.Lock()
    current_label: str | None = None
    current_power_label: str | None = None
    saved_count = 0
    power_saved_count = 0
    tone_process: subprocess.Popen[bytes] | None = None
    tone_path: Path | None = None
    latest_app = "unknown"

    @app.get("/favicon.ico")
    def favicon():
        return Response(status=204)

    def remember(sample: dict[str, float | str | None]) -> None:
        with history_lock:
            history.append(sample)
            while len(history) > args.history:
                history.pop(0)

    def remember_thermal(sample: dict[str, float | str | None]) -> None:
        with history_lock:
            thermal_history.append(sample)
            while len(thermal_history) > args.history:
                thermal_history.pop(0)

    def remember_audio(sample: dict[str, float | str | None]) -> None:
        with history_lock:
            audio_history.append(sample)
            while len(audio_history) > args.history:
                audio_history.pop(0)

    def snapshot() -> list[dict[str, float | str | None]]:
        with history_lock:
            return list(history)

    def thermal_snapshot() -> list[dict[str, float | str | None]]:
        with history_lock:
            return list(thermal_history)

    def audio_snapshot() -> list[dict[str, float | str | None]]:
        with history_lock:
            return list(audio_history)

    def get_label() -> str | None:
        with label_lock:
            return current_label

    def set_label(label: str | None) -> None:
        nonlocal current_label
        with label_lock:
            current_label = label

    def saved_total() -> int:
        with label_lock:
            return saved_count

    def increment_saved() -> None:
        nonlocal saved_count
        with label_lock:
            saved_count += 1

    def get_power_label() -> str | None:
        with power_label_lock:
            return current_power_label

    def set_power_label(label: str | None) -> None:
        nonlocal current_power_label
        with power_label_lock:
            current_power_label = label

    def power_saved_total() -> int:
        with power_label_lock:
            return power_saved_count

    def increment_power_saved() -> None:
        nonlocal power_saved_count
        with power_label_lock:
            power_saved_count += 1

    def set_latest_app(name: str) -> None:
        nonlocal latest_app
        with power_label_lock:
            latest_app = name

    def get_latest_app() -> str:
        with power_label_lock:
            return latest_app

    def stop_tone() -> bool:
        nonlocal tone_process, tone_path
        stopped = False
        with tone_lock:
            if tone_process and tone_process.poll() is None:
                tone_process.terminate()
                stopped = True
            tone_process = None
            if tone_path and tone_path.exists():
                try:
                    tone_path.unlink()
                except OSError:
                    pass
            tone_path = None
        return stopped

    def is_tone_active() -> bool:
        with tone_lock:
            return bool(tone_process and tone_process.poll() is None)

    def cleanup_tone(proc: subprocess.Popen[bytes], path: Path) -> None:
        proc.wait()
        with tone_lock:
            nonlocal tone_process, tone_path
            if tone_process is proc:
                tone_process = None
                tone_path = None
        try:
            path.unlink()
        except OSError:
            pass

    def sampler() -> None:
        next_at = 0.0
        while True:
            wait = next_at - time.time()
            if wait > 0:
                time.sleep(wait)
            start = time.time()
            try:
                sample = sample_to_dict(read_sample("live", ping_count=args.ping_count))
                remember(sample)
                power_sample = read_power_telemetry()
                remember_thermal(power_sample)
                app_name = frontmost_app()
                set_latest_app(app_name)
                power_label = get_power_label() or f"app:{app_name}"
                if power_label:
                    append_power_sample(power_sample, power_label, POWER_DATA_PATH, app=app_name)
                    increment_power_saved()
                label = get_label()
                if label:
                    append_sample(sample_from_dict(sample, label), args.data)
                    increment_saved()
            except Exception as exc:
                remember(
                    {
                        "timestamp": time.time(),
                        "label": "error",
                        "signal_dbm": None,
                        "noise_dbm": None,
                        "tx_rate_mbps": None,
                        "mcs_index": None,
                        "ping_ms": None,
                        "error": str(exc),
                    }
                )
                remember_thermal(
                    {
                        "timestamp": time.time(),
                        "system_power_w": None,
                        "system_load_w": None,
                        "system_voltage_v": None,
                        "system_current_a": None,
                        "thermal_warning": "error",
                    }
                )
            next_at = max(start + args.sample_interval, time.time())

    threading.Thread(target=sampler, daemon=True).start()

    def audio_sampler() -> None:
        sample_rate = 16000
        bytes_per_sample = 2
        chunk_size = max(1, int(sample_rate * args.audio_duration) * bytes_per_sample)
        while True:
            proc: subprocess.Popen[bytes] | None = None
            try:
                proc = subprocess.Popen(
                    [
                        "ffmpeg",
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-f",
                        "avfoundation",
                        "-i",
                        f":{args.audio_device}",
                        "-ac",
                        "1",
                        "-ar",
                        str(sample_rate),
                        "-f",
                        "s16le",
                        "-",
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
                assert proc.stdout is not None
                while True:
                    raw = proc.stdout.read(chunk_size)
                    if not raw:
                        raise RuntimeError("audio stream ended")
                    remember_audio(audio_telemetry_from_pcm(raw, sample_rate=sample_rate))
            except Exception as exc:
                remember_audio(audio_error(str(exc)))
                time.sleep(1)
            finally:
                if proc and proc.poll() is None:
                    proc.terminate()

    threading.Thread(target=audio_sampler, daemon=True).start()

    @app.get("/")
    def index() -> str:
        config = f"<script>window.WIFI_SHADOW_CONFIG = {{ intervalMs: {int(args.interval * 1000)} }};</script>"
        return HTML.replace("</head>", f"{config}</head>")

    @app.get("/api/sample")
    def api_sample():
        samples = snapshot()
        if not samples:
            return jsonify({"error": "no sample yet"}), 503
        return jsonify(samples[-1])

    @app.get("/api/history")
    def api_history():
        return jsonify(snapshot())

    @app.get("/api/state")
    def api_state():
        stats = power_stats(POWER_DATA_PATH)
        app_stats = app_power_stats(POWER_DATA_PATH)
        latest_power = thermal_snapshot()[-1] if thermal_snapshot() else {}
        return jsonify(
            {
                "history": snapshot(),
                "thermal_history": thermal_snapshot(),
                "audio_history": audio_snapshot(),
                "current_label": get_label(),
                "saved_count": saved_total(),
                "tone_active": is_tone_active(),
                "current_power_label": get_power_label(),
                "current_app": get_latest_app(),
                "power_saved_count": power_saved_total(),
                "power_stats": stats,
                "app_power_stats": app_stats,
                "power_prediction": classify_power(latest_power, stats),
            }
        )

    @app.delete("/api/history")
    def api_clear_history():
        with history_lock:
            history.clear()
            thermal_history.clear()
            audio_history.clear()
        return jsonify({"ok": True})

    @app.post("/api/label")
    def api_label():
        payload = request.get_json(silent=True) or {}
        label = str(payload.get("label") or "").strip()
        if label not in {"present", "away"}:
            return jsonify({"error": "label must be present or away"}), 400
        set_label(label)
        return jsonify({"ok": True, "current_label": get_label(), "saved_count": saved_total()})

    @app.post("/api/label-state")
    def api_label_state():
        payload = request.get_json(silent=True) or {}
        raw_label = payload.get("label")
        label = str(raw_label).strip() if raw_label else None
        if label not in {None, "present", "away"}:
            return jsonify({"error": "label must be present, away, or null"}), 400
        set_label(label)
        return jsonify({"ok": True, "current_label": get_label(), "saved_count": saved_total()})

    @app.post("/api/power-label-state")
    def api_power_label_state():
        payload = request.get_json(silent=True) or {}
        raw_label = payload.get("label")
        label = str(raw_label).strip() if raw_label else None
        allowed = {None, "idle", "web", "video", "build", "ai", "other"}
        if label not in allowed:
            return jsonify({"error": "invalid power label"}), 400
        set_power_label(label)
        return jsonify(
            {
                "ok": True,
                "current_power_label": get_power_label(),
                "power_saved_count": power_saved_total(),
            }
        )

    @app.post("/api/tone/start")
    def api_tone_start():
        nonlocal tone_process, tone_path
        payload = request.get_json(silent=True) or {}
        try:
            frequency = clamp(float(payload.get("frequency", 18000)), 100.0, 20000.0)
            volume = clamp(float(payload.get("volume", 0.04)), 0.0, 0.2)
            seconds = clamp(float(payload.get("seconds", 0)), 0.0, 30.0)
            sweep_hz = clamp(float(payload.get("sweep_hz", 0) or 0), 0.0, 20000.0)
        except (TypeError, ValueError):
            return jsonify({"error": "invalid tone parameters"}), 400

        stop_tone()
        loop = seconds <= 0
        path = None
        if loop and not sweep_hz:
            proc = subprocess.Popen(ffplay_tone_command(frequency, volume))
        else:
            seconds = seconds or 5.0
            fd, name = tempfile.mkstemp(prefix="wifi-tone-", suffix=".wav")
            try:
                import os

                os.close(fd)
            except OSError:
                pass
            path = Path(name)
            write_tone_wav(path, frequency, volume, seconds, sweep_hz=sweep_hz)
            proc = subprocess.Popen(["afplay", str(path)])
        with tone_lock:
            tone_process = proc
            tone_path = path
        if path is not None:
            threading.Thread(target=cleanup_tone, args=(proc, path), daemon=True).start()
        return jsonify(
            {
                "ok": True,
                "frequency": frequency,
                "sweep_hz": sweep_hz,
                "volume": volume,
                "seconds": seconds,
                "loop": loop and not sweep_hz,
            }
        )

    @app.post("/api/tone/stop")
    def api_tone_stop():
        return jsonify({"ok": True, "stopped": stop_tone()})

    url = f"http://127.0.0.1:{args.port}"
    print(f"Signal Lab running at {url}")
    if args.open:
        webbrowser.open(url)
    app.run(host="127.0.0.1", port=args.port, debug=False, threaded=True)
