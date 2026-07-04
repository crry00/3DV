#!/usr/bin/env python3
"""Download registered ONNX depth models."""

from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "realsense_depth_realtime_ros" / "config" / "model_registry.json"


def load_registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))["models"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", action="append", help="Model key. Repeatable. Defaults to all.")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--retries", type=int, default=3)
    return parser.parse_args()


def content_length(url: str) -> int | None:
    request = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            value = response.headers.get("Content-Length")
    except Exception as exc:
        print(f"warning: HEAD request failed for {url}: {exc}")
        return None
    return int(value) if value else None


def download_once(url: str, tmp: Path) -> int:
    total = 0
    expected = None
    with urllib.request.urlopen(url, timeout=60) as response, tmp.open("wb") as handle:
        value = response.headers.get("Content-Length")
        expected = int(value) if value else None
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            handle.write(chunk)
            total += len(chunk)
            if total % (50 * 1024 * 1024) < len(chunk):
                print(f"  downloaded {total / 1024 / 1024:.1f} MiB", flush=True)
    if expected is not None and total != expected:
        raise IOError(f"truncated download: got {total} bytes, expected {expected} bytes")
    return total


def download(name: str, info: dict, overwrite: bool, retries: int) -> None:
    output = ROOT / info["path"]
    output.parent.mkdir(parents=True, exist_ok=True)
    expected = content_length(info["url"])
    if output.exists() and not overwrite:
        if expected is not None and output.stat().st_size != expected:
            print(
                f"{name}: existing file size mismatch "
                f"({output.stat().st_size} != {expected}), redownloading"
            )
        else:
            print(f"{name}: exists {output} ({output.stat().st_size / 1024 / 1024:.1f} MiB)")
            return
    elif output.exists() and overwrite:
        print(f"{name}: overwriting {output}")
    tmp = output.with_suffix(output.suffix + ".tmp")
    for attempt in range(1, max(1, retries) + 1):
        tmp.unlink(missing_ok=True)
        print(f"{name}: downloading {info['url']} (attempt {attempt}/{max(1, retries)})", flush=True)
        try:
            size = download_once(info["url"], tmp)
        except Exception as exc:
            tmp.unlink(missing_ok=True)
            if attempt >= max(1, retries):
                raise
            print(f"{name}: download failed: {exc}; retrying", flush=True)
            time.sleep(2.0)
            continue
        tmp.replace(output)
        print(f"{name}: saved {output} ({output.stat().st_size / 1024 / 1024:.1f} MiB)")
        return
    raise RuntimeError(f"{name}: failed to download after {retries} attempts")


def main() -> int:
    args = parse_args()
    registry = load_registry()
    selected = args.model or sorted(registry)
    for name in selected:
        if name not in registry:
            raise SystemExit(f"Unknown model {name}. Known: {', '.join(sorted(registry))}")
        download(name, registry[name], args.overwrite, args.retries)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
