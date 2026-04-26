from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from .constants import DATA_PATH, MODEL_PATH
from .model import append_sample, train
from .telemetry import ensure_wifi_power, format_sample, read_sample
from .web_app import cmd_web

def cmd_status(args: argparse.Namespace) -> None:
    if args.wifi_on:
        ensure_wifi_power(True)
        time.sleep(args.warmup)
    print(format_sample(read_sample("status")))


def cmd_collect(args: argparse.Namespace) -> None:
    if args.wifi_on:
        ensure_wifi_power(True)
        time.sleep(args.warmup)

    end_at = time.time() + args.seconds
    count = 0
    while time.time() < end_at:
        sample = read_sample(args.label)
        append_sample(sample, args.data)
        count += 1
        print(f"{count:03d} {args.label:>8} {format_sample(sample)}", flush=True)
        time.sleep(args.interval)
    print(f"saved {count} samples to {args.data}")


def cmd_train(args: argparse.Namespace) -> None:
    model = train(args.data, args.model)
    print(json.dumps(model, indent=2))


def cmd_monitor(args: argparse.Namespace) -> None:
    if not args.model.exists():
        raise SystemExit(f"Missing model: {args.model}. Run train first.")
    if args.wifi_on:
        ensure_wifi_power(True)
        time.sleep(args.warmup)

    model = json.loads(args.model.read_text(encoding="utf-8"))
    while True:
        sample = read_sample("unknown")
        label, confidence = classify(sample, model)
        print(f"{label:>8} conf={confidence:.2f} {format_sample(sample)}", flush=True)
        time.sleep(args.interval)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ambient signal lab for macOS.")
    parser.add_argument("--data", type=Path, default=DATA_PATH)
    parser.add_argument("--model", type=Path, default=MODEL_PATH)
    parser.add_argument("--wifi-on", action="store_true", help="turn Wi-Fi on before sampling")
    parser.add_argument("--wifi-off-after", action="store_true", help="turn Wi-Fi off before exiting")
    parser.add_argument("--warmup", type=float, default=4.0, help="seconds to wait after enabling Wi-Fi")

    subparsers = parser.add_subparsers(dest="command", required=True)

    status = subparsers.add_parser("status", help="print one Wi-Fi sample")
    status.set_defaults(func=cmd_status)

    collect = subparsers.add_parser("collect", help="collect labeled signal samples")
    collect.add_argument("--label", required=True, help="example: present or away")
    collect.add_argument("--seconds", type=float, default=60)
    collect.add_argument("--interval", type=float, default=2)
    collect.set_defaults(func=cmd_collect)

    fit = subparsers.add_parser("train", help="fit a simple nearest-baseline model")
    fit.set_defaults(func=cmd_train)

    monitor = subparsers.add_parser("monitor", help="classify live samples")
    monitor.add_argument("--interval", type=float, default=2)
    monitor.set_defaults(func=cmd_monitor)

    web = subparsers.add_parser("web", help="start a live browser dashboard")
    web.add_argument("--port", type=int, default=8765)
    web.add_argument("--interval", type=float, default=1.0, help="browser refresh interval in seconds")
    web.add_argument("--sample-interval", type=float, default=1.0, help="server sampling interval in seconds")
    web.add_argument("--ping-count", type=int, default=1, help="gateway pings per sample")
    web.add_argument("--audio-device", default="0", help="AVFoundation audio device index")
    web.add_argument("--audio-duration", type=float, default=0.75, help="audio window duration in seconds")
    web.add_argument("--history", type=int, default=120, help="live samples kept across refreshes")
    web.add_argument("--open", action="store_true", help="open the dashboard in the default browser")
    web.set_defaults(func=cmd_web)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\nstopped", file=sys.stderr)
    finally:
        if getattr(args, "wifi_off_after", False):
            ensure_wifi_power(False)


if __name__ == "__main__":
    main()
