# UniBuddies Community Tools

**Building practical, open tools for student communities.**

UniBuddies connects students with academic resources and opportunities through a website, Telegram, WhatsApp and Google Drive. This repository is the development home for shared tools supporting those channels.

## First product: Resource Engine (MVP)

A self-hostable catalogue for permitted academic resources.

- Upload common academic file types.
- Save title, subject, institution, course, semester and source channel.
- Search and filter the catalogue.
- Download uploaded resources.
- JSON API for future integrations.
- SQLite storage for local development.

## Run locally

Requires Python 3.11+.

```bash
cd apps/resource-engine
python -m venv .venv
```

Activate with `.venv\\Scripts\\Activate.ps1` on Windows PowerShell or `source .venv/bin/activate` on macOS/Linux.

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs.

Run tests with `pip install -r requirements-dev.txt && pytest -q`.

## Important limitations

This is an early development MVP, not production-ready. It has no authentication, moderator roles, malware scanning, backups, cloud storage or production rate limiting. Telegram, WhatsApp, website and Google Drive connectors are future work, not live integrations.

Do not upload sensitive student data or copyrighted material without distribution permission. Never commit API keys, tokens or private credentials.

See [docs/ROADMAP.md](docs/ROADMAP.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md).
