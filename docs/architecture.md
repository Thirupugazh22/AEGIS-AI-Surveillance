# AEGIS Architecture

## Request and Processing Flow

1. The React frontend authenticates through `/auth/login`.
2. A video is uploaded to `/session/upload`.
3. FastAPI creates an analysis session and starts a daemon background thread.
4. The video processor updates progress and persists tracked people, weapon events, behaviour events, and alerts.
5. The frontend polls `/session/{session_id}/status` and fetches `/session/{session_id}/results`.
6. Static upload routes expose original and processed media.

## Backend Layers

- `app/api/v1/`: HTTP routes
- `app/services/`: pipeline, authentication, and model logic
- `app/models/`: SQLAlchemy entities
- `app/repositories/`: data-access abstractions
- `app/schemas/`: request and response validation
- `app/database/`: engine and session configuration
- `app/core/`: settings, security, exceptions, and logging

## Data Storage

Local development defaults to SQLite. SQLAlchemy configuration supports PostgreSQL when `DATABASE_URL` is supplied. The default SQLite database is intentionally not committed.
