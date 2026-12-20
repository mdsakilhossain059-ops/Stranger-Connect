# Stranger Connect — MVP

A first prototype of an 18+ random text chat website built with Flask and Flask-SocketIO.

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:10000

## Render
Push this project to a GitHub repository, then create a Blueprint in Render using the repository. `render.yaml` defines the web service.

## Important MVP limitations
- Matching is held in process memory; deploy only one instance.
- Reports are temporary and are not persisted or reviewed by an admin yet.
- This prototype does not include accounts, durable moderation, rate limiting, or a production-grade age-verification system.
- Before public launch, add persistent report/block records, abuse controls, privacy/terms pages, admin moderation, rate limits, and load/security testing.
