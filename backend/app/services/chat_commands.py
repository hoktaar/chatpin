import asyncio
from datetime import datetime

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.crypto import decrypt_text
from app.core.security import has_link
from app.db.models import BlockedViewer, Channel, ChannelSettings, Note, NoteCategory, NoteStatus, OAuthToken
from app.db.session import SessionLocal
from app.services.notes import current_stream, fmt_offset, note_to_dict
from app.services.ws import hub

IRC_HOST = "irc.chat.twitch.tv"
IRC_PORT = 6667

CATEGORY_ALIASES = {
    "hinweis": NoteCategory.hint,
    "info": NoteCategory.hint,
    "erinnerung": NoteCategory.reminder,
    "reminder": NoteCategory.reminder,
    "tipp": NoteCategory.tip,
    "tip": NoteCategory.tip,
    "spieltipp": NoteCategory.tip,
    "bug": NoteCategory.bug,
    "fehler": NoteCategory.bug,
    "frage": NoteCategory.question,
    "question": NoteCategory.question,
    "gag": NoteCategory.gag,
    "meme": NoteCategory.gag,
    "link": NoteCategory.link,
    "quelle": NoteCategory.link,
    "vorschlag": NoteCategory.suggestion,
    "idee": NoteCategory.suggestion,
    "suggestion": NoteCategory.suggestion,
}


def extract_category(text: str) -> tuple[NoteCategory | None, str]:
    parts = text.strip().split(maxsplit=1)
    if not parts:
        return None, text
    raw = parts[0].lower().strip("[]():#")
    category = CATEGORY_ALIASES.get(raw)
    if not category:
        return None, text
    return category, parts[1].strip() if len(parts) > 1 else ""


def create_note_from_chat_command(db: Session, channel: Channel, viewer_id: str, viewer_name: str, text: str, message_id: str | None = None, is_mod: bool = False) -> Note | None:
    text = (text or "").strip()
    if not text:
        return None
    settings_row = db.get(ChannelSettings, channel.id) or ChannelSettings(channel_id=channel.id)
    if not settings_row.chat_command_enabled and not (is_mod and settings_row.mod_free_pins_enabled):
        return None
    requested_category, text = extract_category(text)
    if not text:
        return None
    text = text[: settings_row.max_note_length]
    if db.scalar(select(BlockedViewer).where(BlockedViewer.channel_id == channel.id, BlockedViewer.twitch_viewer_user_id == str(viewer_id), BlockedViewer.revoked_at.is_(None))):
        return None
    stream = current_stream(db, channel)
    if settings_row.max_redemptions_per_user_per_stream:
        count = db.scalar(select(func.count(Note.id)).where(Note.channel_id == channel.id, Note.stream_session_id == stream.id, Note.twitch_viewer_user_id == str(viewer_id))) or 0
        if count >= settings_row.max_redemptions_per_user_per_stream:
            return None
    category = NoteCategory.link if (not settings_row.allow_links and has_link(text)) else (requested_category or NoteCategory.other)
    status = NoteStatus.accepted if settings_row.auto_publish else NoteStatus.waiting
    submitted_at = datetime.utcnow()
    offset = max(0, int((submitted_at - stream.started_at).total_seconds())) if stream.started_at else None
    event_id = f"chat:{message_id}" if message_id else None
    if event_id:
        existing = db.scalar(select(Note).where(Note.channel_id == channel.id, Note.twitch_event_id == event_id))
        if existing:
            return existing
    note = Note(channel_id=channel.id, stream_session_id=stream.id, twitch_redemption_id=None, twitch_event_id=event_id, twitch_viewer_user_id=str(viewer_id), viewer_display_name=viewer_name or "Chat", original_text=text, category=category, status=status, created_at=submitted_at, stream_offset_seconds=offset, stream_timestamp_label=fmt_offset(offset))
    db.add(note); db.commit(); db.refresh(note)
    return note


def _parse_tags(raw_tags: str) -> dict[str, str]:
    tags: dict[str, str] = {}
    if not raw_tags.startswith("@"): return tags
    for part in raw_tags[1:].split(";"):
        if "=" in part:
            k, v = part.split("=", 1); tags[k] = v
    return tags


def _is_mod_or_broadcaster(tags: dict[str, str]) -> bool:
    badges = tags.get("badges", "") or ""
    return "moderator/" in badges or "broadcaster/" in badges or tags.get("mod") == "1"


def _channel_tokens(db: Session) -> list[tuple[str, str, str]]:
    rows = db.scalars(select(Channel).where(Channel.deleted_at.is_(None)).order_by(Channel.created_at)).all()
    out: list[tuple[str, str, str]] = []
    for channel in rows:
        token_row = db.scalar(select(OAuthToken).where(OAuthToken.channel_id == channel.id).order_by(OAuthToken.updated_at.desc()))
        if not token_row or "chat:read" not in (token_row.scope or []):
            continue
        out.append((channel.id, channel.login.lower(), decrypt_text(token_row.access_token_encrypted)))
    return out


async def _listen_channel(channel_id: str, login: str, access_token: str) -> None:
    print(f"ChatPin IRC connecting to #{login}", flush=True)
    reader, writer = await asyncio.open_connection(IRC_HOST, IRC_PORT)
    writer.write(b"CAP REQ :twitch.tv/tags twitch.tv/commands\r\n")
    writer.write(f"PASS oauth:{access_token}\r\n".encode())
    writer.write(f"NICK {login}\r\n".encode())
    writer.write(f"JOIN #{login}\r\n".encode())
    await writer.drain()
    print(f"ChatPin IRC joined #{login}; waiting for enabled !pin messages", flush=True)
    try:
        while True:
            raw = await reader.readline()
            if not raw:
                raise ConnectionError("IRC disconnected")
            line = raw.decode(errors="ignore").strip()
            if line.startswith("PING"):
                writer.write(line.replace("PING", "PONG", 1).encode() + b"\r\n")
                await writer.drain(); continue
            if " PRIVMSG " not in line:
                continue
            tags = {}; rest = line
            if line.startswith("@"):
                raw_tags, rest = line.split(" ", 1); tags = _parse_tags(raw_tags)
            marker = f"PRIVMSG #{login} :"
            if marker not in rest:
                continue
            message = rest.split(marker, 1)[1].strip()
            if not message.lower().startswith("!pin"):
                continue
            text = message[4:].strip()
            if not text:
                continue
            viewer_id = tags.get("user-id") or tags.get("login") or "chat"
            viewer_name = tags.get("display-name") or tags.get("login") or "Chat"
            msg_id = tags.get("id")
            is_mod = _is_mod_or_broadcaster(tags)
            with SessionLocal() as db:
                channel = db.get(Channel, channel_id)
                if not channel:
                    continue
                note = create_note_from_chat_command(db, channel, viewer_id, viewer_name, text, msg_id, is_mod=is_mod)
                if note:
                    payload = {"type": "note.created", "note": note_to_dict(note)}
                    await hub.broadcast(f"dashboard:{channel.id}", payload)
                    await hub.broadcast(f"board:{channel.id}", payload)
                    await hub.broadcast(f"overlay:{channel.id}", payload)
                    print(f"ChatPin IRC #{login} !pin from {viewer_name}: note {note.id}", flush=True)
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass


async def run_twitch_chat_listener() -> None:
    if settings.dev_mock_twitch:
        return
    tasks: dict[str, asyncio.Task] = {}
    while True:
        try:
            with SessionLocal() as db:
                wanted = {cid: (login, token) for cid, login, token in _channel_tokens(db)}
            for cid in list(tasks):
                if cid not in wanted or tasks[cid].done():
                    tasks[cid].cancel()
                    tasks.pop(cid, None)
            for cid, (login, token) in wanted.items():
                if cid not in tasks:
                    tasks[cid] = asyncio.create_task(_listen_channel(cid, login, token))
            if not wanted:
                print("ChatPin IRC idle: no channels with chat:read tokens yet.", flush=True)
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            for task in tasks.values(): task.cancel()
            raise
        except Exception as exc:
            print(f"ChatPin IRC supervisor error: {exc}", flush=True)
            await asyncio.sleep(30)
