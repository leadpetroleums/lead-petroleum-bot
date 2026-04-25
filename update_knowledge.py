"""update_knowledge.py — Re-run ingestion when a new catalogue.pdf is dropped in.

Two modes:

    python scripts/update_knowledge.py            # one-shot: re-ingest now
    python scripts/update_knowledge.py --watch    # watch data/ for changes

Watch mode uses a simple mtime poll (no external watchdog dependency).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
PDF_PATH = DATA_DIR / "catalogue.pdf"
INGEST_SCRIPT = PROJECT_ROOT / "scripts" / "ingest.py"


def run_ingest() -> int:
    print(f"[{time.strftime('%H:%M:%S')}] Running ingest...")
    result = subprocess.run(
        [sys.executable, str(INGEST_SCRIPT), "--rebuild"],
        cwd=PROJECT_ROOT,
    )
    return result.returncode


def watch() -> int:
    if not PDF_PATH.exists():
        print(f"Waiting for {PDF_PATH} to appear...")
    last_mtime = PDF_PATH.stat().st_mtime if PDF_PATH.exists() else 0

    while True:
        try:
            if PDF_PATH.exists():
                mtime = PDF_PATH.stat().st_mtime
                if mtime != last_mtime:
                    print(f"Detected change to {PDF_PATH.name}")
                    run_ingest()
                    last_mtime = mtime
            time.sleep(5)
        except KeyboardInterrupt:
            print("\nStopped.")
            return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch", action="store_true", help="Watch for PDF changes")
    args = parser.parse_args()

    if args.watch:
        return watch()
    return run_ingest()


if __name__ == "__main__":
    sys.exit(main())
