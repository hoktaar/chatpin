# ChatPin

Interaktive Pinnwand für Twitch-Livestreams. Zuschauer lösen eine ChatPin Custom Reward ein; daraus entstehen moderierbare Notizen, die nach Freigabe auf der Pinnwand und optional im OBS-Overlay erscheinen.

## Quick Start lokal

```bash
cd /opt/data/chatpin
cp .env.example .env
# .env Werte anpassen
# Für lokalen MVP-Test kann DEV_MOCK_TWITCH=true bleiben.
docker compose up -d --build
curl -fsS http://127.0.0.1:5180/health
```

Dann öffnen:

- Dashboard: http://192.168.1.144:5180
- Öffentliche Pinnwand: http://192.168.1.144:5180/board/hoktaar

## MVP-Status

Implementiert:

- FastAPI Backend
- React/TypeScript Frontend
- PostgreSQL via Docker Compose
- Alembic-Migrationen beim Containerstart
- ChatPin CI/Branding-Paket integriert: Logos, Favicons, PWA-Manifest, Design-Tokens
- Mandantenfähiges Datenmodell
- Dev-Mock Twitch-Verbindung
- Twitch OAuth Authorization Code Flow mit one-time OAuth-State
- Custom-Reward-Verwaltung als Twitch-HTTP-Integration mit Mock-Fallback
- EventSub Subscription-Erstellung für Reward Redemptions und Stream Online/Offline
- EventSub Signaturprüfung und Webhook-Verifikation
- Redemption → Note Verarbeitung mit Deduplizierung
- Moderation: annehmen, ablehnen/refund call, pinnen, erledigen, bearbeiten, Antwort, Carryover-Flag
- Public Board
- OBS Overlay mit widerrufbarem Token
- WebSocket Updates
- Docker/Unraid-Basis

Noch anzuschließen für Produktion:

- echte Twitch-Credentials in `.env` setzen und `DEV_MOCK_TWITCH=false`
- Nginx Proxy Manager mit HTTPS/WebSockets auf `chatpin.hoktaar.de` konfigurieren
- echten Twitch-Test mit einer ChatPin-erstellten Custom Reward durchführen

Siehe `PROJECT_PLAN.md`, `TWITCH_SETUP.md`, `DEPLOYMENT_UNRAID.md`.
