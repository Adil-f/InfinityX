# Installation

## Local

Follow README.md. First visit `/register`.

## Termux

`bash scripts/install_termux.sh` checks Python, creates a virtualenv, installs dependencies, initializes SQLite, and checks that port 5000 is free on 127.0.0.1.

## Production

1. Create a dedicated user and persistent directories for the database and uploads.
2. Copy `deployment/production.env.example` and set a random `SECRET_KEY` of at least 40 characters.
3. Terminate TLS on a reverse proxy. Forward `X-Forwarded-Proto` and `X-Forwarded-For` only from that proxy.
4. Start Gunicorn with `deployment/gunicorn.conf.py`. The sample bind is localhost; put the proxy in front.
5. Enforce authentication (already required for workspace pages).
6. Schedule `python scripts/backup.py` and copy archives off the host.
7. Watch Gunicorn access/error logs. Do not log passwords.

Do not run `python app.py` on a public interface.

## Netlify

Netlify is a static/JAMstack host. This project is a Flask application with SQLite, sessions, and file uploads. Publishing it on Netlify alone cannot run the backend. Host Flask on a Python-capable server with HTTPS and persistent storage.
