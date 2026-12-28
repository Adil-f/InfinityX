# Netlify

This repository's recovery platform is a Flask + SQLite application. Netlify cannot execute that backend, persist the database, or store evidence uploads.

If a static brochure is published later, keep the Flask origin on a separate HTTPS host and never put secrets in a static build.

No live Netlify deployment was performed for this Flask app because the runtime is incompatible. Netlify CLI can be installed, but publishing still needs a Netlify login, and even then this Python server cannot run on Netlify.
