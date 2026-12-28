# Netlify

Live static site: https://insta-recovery-x.netlify.app

The Netlify project `insta-recovery-x` is on team `adilfayyaz2007`. It publishes the `public/` folder: landing page, official Meta support links, and local-workspace instructions.

This recovery platform is a Flask + SQLite application. Netlify cannot execute that backend, persist the database, or store evidence uploads. Login, diagnostics, appeal drafts, the evidence vault, and the phishing scan run from the local Flask app at `http://127.0.0.1:5000`.

Keep `.netlify/` out of git. Do not publish the repository root, `instance/`, or uploaded evidence.

To redeploy the static site from a linked folder:

```bash
netlify deploy --prod --dir public
```
