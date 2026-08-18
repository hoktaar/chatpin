from datetime import datetime, timedelta

from fastapi import HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.crypto import new_token, token_hash
from app.db.models import Channel, ChannelModerator, LoginSession, Role, User

SESSION_COOKIE = "chatpin_session"
SESSION_DAYS = 30


def create_login_session(db: Session, user: User) -> str:
    raw = new_token(32)
    row = LoginSession(
        user_id=user.id,
        session_hash=token_hash(raw),
        expires_at=datetime.utcnow() + timedelta(days=SESSION_DAYS),
    )
    db.add(row)
    db.commit()
    return raw


def set_session_cookie(response: Response, raw_token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        raw_token,
        max_age=SESSION_DAYS * 86400,
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")


def current_user(db: Session, request: Request) -> User | None:
    raw = request.cookies.get(SESSION_COOKIE)
    if not raw:
        return None
    row = db.scalar(
        select(LoginSession).where(
            LoginSession.session_hash == token_hash(raw),
            LoginSession.revoked_at.is_(None),
            LoginSession.expires_at > datetime.utcnow(),
        )
    )
    if not row:
        return None
    return db.get(User, row.user_id)


def require_user(db: Session, request: Request) -> User:
    user = current_user(db, request)
    if not user:
        raise HTTPException(401, "login required")
    return user


def user_channels(db: Session, user: User) -> list[Channel]:
    rows = db.scalars(
        select(Channel)
        .join(ChannelModerator, ChannelModerator.channel_id == Channel.id)
        .where(
            ChannelModerator.user_id == user.id,
            ChannelModerator.revoked_at.is_(None),
            Channel.deleted_at.is_(None),
        )
        .order_by(Channel.created_at.desc())
    ).all()
    return list(rows)


def require_channel_access(db: Session, request: Request, channel_id: str, owner_only: bool = False) -> tuple[User, Channel]:
    user = require_user(db, request)
    channel = db.get(Channel, channel_id)
    if not channel or channel.deleted_at is not None:
        raise HTTPException(404, "channel not found")
    q = select(ChannelModerator).where(
        ChannelModerator.channel_id == channel_id,
        ChannelModerator.user_id == user.id,
        ChannelModerator.revoked_at.is_(None),
    )
    if owner_only:
        q = q.where(ChannelModerator.role == Role.owner)
    if not db.scalar(q):
        raise HTTPException(403, "no access to channel")
    return user, channel


def revoke_current_session(db: Session, request: Request) -> None:
    raw = request.cookies.get(SESSION_COOKIE)
    if not raw:
        return
    row = db.scalar(select(LoginSession).where(LoginSession.session_hash == token_hash(raw), LoginSession.revoked_at.is_(None)))
    if row:
        row.revoked_at = datetime.utcnow()
        db.commit()
