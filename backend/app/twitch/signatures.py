import hashlib, hmac
from datetime import datetime, timezone
from fastapi import HTTPException, Request
from app.core.config import settings

MAX_SKEW_SECONDS = 600

def _parse_ts(value: str) -> datetime:
    if value.endswith('Z'):
        value = value[:-1] + '+00:00'
    return datetime.fromisoformat(value)

def verify_eventsub_signature(message_id: str, timestamp: str, body: bytes, signature: str, secret: str | None = None) -> bool:
    if not message_id or not timestamp or not signature:
        return False
    try:
        ts = _parse_ts(timestamp)
        if abs((datetime.now(timezone.utc) - ts).total_seconds()) > MAX_SKEW_SECONDS:
            return False
    except Exception:
        return False
    secret = secret or settings.eventsub_secret
    digest = hmac.new(secret.encode(), message_id.encode() + timestamp.encode() + body, hashlib.sha256).hexdigest()
    expected = 'sha256=' + digest
    return hmac.compare_digest(expected, signature)

async def verified_body(request: Request) -> bytes:
    body = await request.body()
    ok = verify_eventsub_signature(
        request.headers.get('Twitch-Eventsub-Message-Id',''),
        request.headers.get('Twitch-Eventsub-Message-Timestamp',''),
        body,
        request.headers.get('Twitch-Eventsub-Message-Signature',''),
    )
    if not ok:
        raise HTTPException(403, 'invalid Twitch EventSub signature')
    return body
