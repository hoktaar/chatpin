# ARCHITECTURE

ChatPin ist bewusst ein Monolith:

- FastAPI liefert API, WebSockets und das gebaute React-Frontend.
- PostgreSQL speichert Mandanten, Twitch-Token, Streams, Notes, Audit-Logs und Overlay-Token.
- WebSockets sind raumbasiert pro Channel isoliert.
- Twitch-Integration liegt hinter `backend/app/twitch/client.py`, damit Tests ohne echte Twitch-Kanalpunkte laufen.

## Mandantentrennung

Jeder relevante Datensatz besitzt `channel_id`. Dashboard-, Board-, Overlay- und WebSocket-Zugriffe werden kanalbezogen aufgelöst.
