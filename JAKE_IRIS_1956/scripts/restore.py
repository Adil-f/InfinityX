#!/usr/bin/env python3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app
from core.backup import restore_from_bytes


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python scripts/restore.py backup.zip")
    data = Path(sys.argv[1]).read_bytes()
    app = create_app()
    with app.app_context():
        err = restore_from_bytes(data)
    if err:
        raise SystemExit(err)
    print("Restore complete. Restart the app and sign in.")


if __name__ == "__main__":
    main()
