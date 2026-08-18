# ChatPin

[![CI](https://github.com/hoktaar/chatpin/actions/workflows/ci.yml/badge.svg)](https://github.com/hoktaar/chatpin/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Node 20+](https://img.shields.io/badge/node-20+-green.svg)](https://nodejs.org/)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](https://hub.docker.com/)
[![Contributor Covenant](https://img.shields.io/badge/Contributor%20Covenant-2.1-4baaaa.svg)](CODE_OF_CONDUCT.md)

<p align="center">
  <img src="docs/screenshots/chatpin-logo.png" alt="ChatPin Logo" width="320">
</p>

**Interaktive Pinnwand für Twitch-Livestreams.** Zuschauer lösen eine ChatPin Custom Reward ein; daraus entstehen moderierbare Notizen, die nach Freigabe auf der Pinnwand und optional im OBS-Overlay erscheinen.

---

## Screenshots

| Landing Page | Public Board | Board Detail |
|--------------|--------------|--------------|
| ![Landing](docs/screenshots/landing.png) | ![Board](docs/screenshots/board.png) | ![Board Detail](docs/screenshots/board-detail.png) |

> 📸 *Screenshots aus der Live-Demo: Landing Page, öffentliche Pinnwand und Detailansicht einer moderierten Notiz.*

---

## Features

- **Multi-Tenant** — Jeder Twitch-Kanal ist ein separater Mandant
- **EventSub Integration** — Echtzeit-Events via Twitch Webhooks (Reward Redemptions, Stream Online/Offline)
- **Moderation Dashboard** — Annehmen, Ablehnen/Refund, Pinnen, Erledigen, Bearbeiten, Antworten, Carryover-Flag
- **Public Board** — Öffentliche Pinnwand für Zuschauer
- **OBS Overlay** — Widerrufbare Token für Browser Source Integration
- **WebSocket Updates** — Echtzeit-Sync zwischen Dashboard, Board und Overlay
- **Dev Mock Mode** — Offline-Entwicklung ohne Twitch-Credentials
- **Docker/Unraid Ready** — Production-Deployment mit einem Befehl

---

## Quick Start (lokal)

```bash
# 1. Repository klonen
git clone https://github.com/hoktaar/chatpin.git
cd chatpin

# 2. Environment konfigurieren
cp .env.example .env
# .env Werte anpassen (für lokalen Test: DEV_MOCK_TWITCH=true lassen)

# 3. Stack starten
docker compose up -d --build

# 4. Health Check
curl -fsS http://127.0.0.1:5180/health
```

Dann öffnen:
- **Dashboard**: http://localhost:5180
- **Öffentliche Pinnwand**: http://localhost:5180/board/<channel-name>
- **OBS Overlay**: http://localhost:5180/overlay/<token>

---

## Production Deployment (Unraid)

Siehe [`DEPLOYMENT_UNRAID.md`](DEPLOYMENT_UNRAID.md) für detaillierte Anleitung.

Kurzfassung:
```bash
# 1. .env.production aus Template erstellen und ausfüllen
cp .env.production.template .env.production

# 2. Deploy Script ausführen
./deploy-production.sh
```

Voraussetzungen:
- Nginx Proxy Manager mit HTTPS/WebSocket-Support auf `chatpin.hoktaar.de`
- Echte Twitch App Credentials (Client ID, Secret)
- PostgreSQL (läuft im Docker Stack mit)

---

## Architecture

```
chatpin/
├── backend/                 # FastAPI + SQLAlchemy + Alembic
│   ├── app/
│   │   ├── api/            # REST + WebSocket Routes
│   │   ├── core/           # Config, Security, Crypto
│   │   ├── db/             # Models, Session, Migrations
│   │   ├── services/       # Business Logic (Twitch, Moderation, etc.)
│   │   └── main.py
│   ├── alembic/
│   └── requirements.txt
├── frontend/                # React 18 + TypeScript + Vite
│   ├── src/
│   │   ├── components/     # Reusable UI Components
│   │   ├── pages/          # Page Components
│   │   ├── hooks/          # Custom React Hooks
│   │   ├── services/       # API Client, WebSocket
│   │   └── types/          # Shared Types
│   └── package.json
├── docker-compose.yml       # Local Dev Stack
├── Dockerfile               # Multi-stage Production Image
├── deploy-production.sh     # Unraid Deployment
└── .github/
    ├── workflows/ci.yml     # CI Pipeline
    └── dependabot.yml       # Auto Dependency Updates
```

### Tech Stack

| Layer | Technology |
|-------|------------|
| **API** | FastAPI, Pydantic, SQLAlchemy 2.0, Alembic |
| **Auth** | Twitch OAuth 2.0 (Authorization Code Flow), JWT |
| **Realtime** | WebSocket (native), EventSub Webhooks |
| **DB** | PostgreSQL 16 (asyncpg) |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS |
| **Build** | Docker Multi-stage, GitHub Actions CI |
| **Deploy** | Unraid Docker, Nginx Proxy Manager |

---

## Development

### Prerequisites

- Python 3.12+
- Node.js 20+
- Docker & Docker Compose

### Backend

```bash
cd backend
pip install -r requirements.txt
ruff check .          # Lint
ruff format .         # Format
pytest -v             # Tests
```

### Frontend

```bash
cd frontend
npm ci
npm run lint          # Lint
npm run format        # Format (Prettier)
npm run build         # Production Build
```

### Full Stack (Docker)

```bash
docker compose up -d --build
docker compose logs -f
```

---

## Configuration

Alle Settings über Environment Variables (`.env`):

| Variable | Beschreibung | Default |
|----------|--------------|---------|
| `DEV_MOCK_TWITCH` | Mock Twitch für Offline-Dev | `true` |
| `TWITCH_CLIENT_ID` | Twitch App Client ID | — |
| `TWITCH_CLIENT_SECRET` | Twitch App Secret | — |
| `DATABASE_URL` | PostgreSQL Connection String | `postgresql+asyncpg://...` |
| `JWT_SECRET` | Secret für Overlay-Tokens | Auto-generiert |
| `ENCRYPTION_KEY` | Fernet Key für OAuth Token Encryption | Auto-generiert |

Siehe [`.env.example`](.env.example) für vollständige Liste.

---

## Documentation

- [`PROJECT_PLAN.md`](PROJECT_PLAN.md) — MVP Scope & Phasen
- [`TWITCH_SETUP.md`](TWITCH_SETUP.md) — Twitch App & EventSub Setup
- [`DEPLOYMENT_UNRAID.md`](DEPLOYMENT_UNRAID.md) — Production Deployment
- [`API.md`](API.md) — REST API Reference
- [`ARCHITECTURE.md`](ARCHITECTURE.md) — System Architecture
- [`SECURITY.md`](SECURITY.md) — Security Model
- [`PRIVACY.md`](PRIVACY.md) — Privacy Policy

---

## Contributing

Beiträge sind willkommen! Siehe [`CONTRIBUTING.md`](CONTRIBUTING.md) für Guidelines.

Kurzfassung:
1. Fork & Feature Branch erstellen
2. Changes + Tests + Linting
3. Pull Request gegen `main`

Wir folgen [Conventional Commits](https://www.conventionalcommits.org/) und dem [Contributor Covenant](CODE_OF_CONDUCT.md).

---

## License

MIT License — siehe [`LICENSE`](LICENSE).

---

## Links

- **Live Demo**: https://chatpin.hoktaar.de (wenn deployed)
- **Issues**: https://github.com/hoktaar/chatpin/issues
- **Discussions**: https://github.com/hoktaar/chatpin/discussions