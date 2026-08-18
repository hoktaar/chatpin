# PROJECT_PLAN

Siehe Phase-A-Plan unter `/opt/data/.hermes/plans/2026-08-17_135231-chatpin-phase-a-plan.md`.

## MVP-Abgrenzung

Dieses Repository implementiert ein lauffähiges MVP mit Mock-fähiger Twitch-Schicht. Produktiv müssen Twitch-App-Credentials gesetzt und die echten Twitch-HTTP-Aufrufe in `backend/app/twitch/client.py` aktiviert/erweitert werden.

## Phasen

1. Backend/DB/API
2. Twitch OAuth/EventSub
3. Moderation/Realtime
4. Frontend Dashboard/Board/Overlay
5. Docker/Unraid
6. Tests und Härtung
