# API

OpenAPI ist automatisch verfügbar unter:

```text
/openapi.json
/docs
```

Wichtige Endpunkte:

- `POST /api/dev/connect`
- `GET /api/me`
- `GET /api/channels/{channel_id}/dashboard`
- `POST /api/channels/{channel_id}/reward`
- `POST /api/dev/redemption/{channel_id}`
- `POST /api/channels/{channel_id}/notes/{note_id}/action`
- `GET /api/public/board/{channel_name}`
- `POST /api/channels/{channel_id}/overlay-token`
- `GET /api/overlay/{channel_name}?token=...`
- `POST /webhooks/twitch/eventsub`
