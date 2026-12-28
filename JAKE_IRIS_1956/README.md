# JAKE_IRIS_1956 — INSTA RECOVERY X

Independent local workspace for legitimate Instagram account owners. It records notices, drafts appeals, stores evidence, scans suspicious links, and points to official Meta support.

It does **not** log into Instagram, read private enforcement records, store Instagram passwords, or submit appeals.

## Linux / macOS

```bash
cd JAKE_IRIS_1956
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000  
Stop with Ctrl+C.

## Windows PowerShell

```powershell
cd JAKE_IRIS_1956
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## Termux

```bash
bash scripts/install_termux.sh
. .venv/bin/activate
python app.py
```

The development server binds only to `127.0.0.1:5000`.

## Tests

```bash
python -m pytest -v
```

## Production

Use Gunicorn behind HTTPS. See `docs/INSTALLATION.md`. Never expose Flask's development server publicly.

The published static site is https://insta-recovery-x.netlify.app. Netlify hosts that visual page only. This Flask application needs a Python host with persistent disk. Login, SQLite, and uploads stay on the local workspace.

See `docs/SECURITY.md`, `docs/RECOVERY_GUIDE.md`, `docs/API_LIMITATIONS.md`, and `TEST_REPORT.txt`.
