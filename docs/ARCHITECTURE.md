# Architecture

## Current MVP
Browser -> FastAPI interface/API -> SQLite metadata database + local file storage.

SQLite and local disk are development defaults, not a production architecture for a large community.

## Target
Website, Telegram, WhatsApp and Google Drive adapters connect through a shared Resource API to a canonical catalogue, metadata database, object storage, search, moderation and optional AI services.

## Principles
- One canonical resource record.
- Store metadata separately from file bytes.
- Keep credentials outside source control.
- Use official APIs and documented permissions.
- Preserve source URLs and provenance.
- Apply access controls before public deployment.

## Production work required
Authentication, role-based access, malware scanning, rate limits, backups, deletion workflows, cloud storage, monitoring, privacy review and deployment hardening.
