#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "JAKE_IRIS_1956 Termux installer (no root required)"

if ! command -v python >/dev/null 2>&1; then
  echo "Installing Python..."
  pkg update -y
  pkg install -y python
fi

python - <<'PY'
import sys
if sys.version_info < (3, 10):
    raise SystemExit("Python 3.10+ is required")
print("Python", sys.version.split()[0])
PY

python -m venv .venv
# shellcheck disable=SC1091
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

mkdir -p instance storage/evidence storage/backups
python - <<'PY'
from app import create_app
create_app()
print("SQLite initialized")
PY

python - <<'PY'
import socket
s = socket.socket()
try:
    s.bind(("127.0.0.1", 5000))
    print("Port 5000 is available on 127.0.0.1")
except OSError as exc:
    raise SystemExit(f"Port 5000 is not available: {exc}")
finally:
    s.close()
PY

echo
echo "Start:  . .venv/bin/activate && python app.py"
echo "Open:   http://127.0.0.1:5000"
echo "Stop:   Ctrl+C"
