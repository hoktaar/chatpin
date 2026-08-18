# SECURITY

## Twitch Webhooks

- HMAC-SHA256 Signatur über `message_id + timestamp + raw_body`.
- Timestamp-Fenster gegen Replay.
- Deduplizierung über `message_id` und Redemption-ID.

## Tokens

- OAuth-Tokens werden verschlüsselt gespeichert.
- Overlay-Tokens werden nur gehasht gespeichert.
- Keine Secrets in Logs oder Beispieldateien.

## Inhalte

- Originaltext bleibt unverändert gespeichert.
- Frontend rendert React-escaped, keine rohe HTML-Ausgabe.
- Links können pro Kanal blockiert werden.

## Rollen

Dashboard-Moderatoren werden explizit vom Channel-Owner freigegeben. Twitch-Chat-Modstatus wird nicht automatisch als Dashboard-Recht akzeptiert.
