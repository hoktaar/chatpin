# DEPLOYMENT_UNRAID

1. Projekt nach `/opt/data/chatpin` legen.
2. `.env.example` nach `.env` kopieren.
3. Werte setzen, insbesondere `POSTGRES_PASSWORD`, Twitch Client ID/Secret, EventSub Secret, Session Secret.
4. Container starten:

```bash
cd /opt/data/chatpin
docker compose up -d --build
```

5. Nginx Proxy Manager:
   - Domain: `chatpin.hoktaar.de`
   - Forward Hostname/IP: Unraid IP
   - Forward Port: `5180`
   - WebSockets aktivieren
   - SSL via Let's Encrypt
   - Force SSL aktivieren

6. Healthcheck:

```bash
curl -fsS http://127.0.0.1:5180/health
```

## Backup

PostgreSQL-Daten liegen unter `/mnt/cache/appdata/chatpin/postgres`. Für Dumps:

```bash
docker exec chatpin-db pg_dump -U chatpin chatpin > /mnt/cache/appdata/chatpin/backups/chatpin-$(date +%F).sql
```
