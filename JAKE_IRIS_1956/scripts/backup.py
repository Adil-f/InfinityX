#!/usr/bin/env python3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app
from core.backup import backup_bytes


def main():
    app = create_app()
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "storage" / "backups" / "manual_backup.zip"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with app.app_context():
        dest.write_bytes(backup_bytes())
    print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
