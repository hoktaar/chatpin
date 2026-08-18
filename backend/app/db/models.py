import enum, uuid
from datetime import datetime
from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .session import Base

def uid() -> str:
    return str(uuid.uuid4())

def now() -> datetime:
    return datetime.utcnow()

class NoteStatus(str, enum.Enum):
    waiting="waiting"; accepted="accepted"; rejected="rejected"; pinned="pinned"; done="done"; archived="archived"
class NoteCategory(str, enum.Enum):
    hint="Hinweis"; reminder="Erinnerung"; tip="Spieltipp"; bug="Fehler oder Bug"; question="Frage"; gag="Running Gag"; link="Link oder Quelle"; suggestion="Vorschlag"; other="Sonstiges"
class StreamStatus(str, enum.Enum):
    live="live"; ended="ended"; archived="archived"; unknown="unknown"
class Role(str, enum.Enum):
    owner="owner"; moderator="moderator"

class User(Base):
    __tablename__="users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    twitch_user_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    login: Mapped[str] = mapped_column(String, index=True)
    display_name: Mapped[str] = mapped_column(String)
    profile_image_url: Mapped[str|None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

class Channel(Base):
    __tablename__="channels"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    broadcaster_twitch_user_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    broadcaster_user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"))
    login: Mapped[str] = mapped_column(String, unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String)
    profile_image_url: Mapped[str|None] = mapped_column(String, nullable=True)
    public_board_visibility: Mapped[str] = mapped_column(String, default="always")
    auto_publish: Mapped[bool] = mapped_column(Boolean, default=False)
    retention_days: Mapped[int] = mapped_column(Integer, default=180)
    deleted_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

class OAuthState(Base):
    __tablename__="oauth_states"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    state_hash: Mapped[str] = mapped_column(String, unique=True, index=True)
    redirect_after: Mapped[str] = mapped_column(String, default="/")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    consumed_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)

class LoginSession(Base):
    __tablename__="login_sessions"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    session_hash: Mapped[str] = mapped_column(String, unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    revoked_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)

class OAuthToken(Base):
    __tablename__="oauth_tokens"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    channel_id: Mapped[str] = mapped_column(String, ForeignKey("channels.id"), index=True)
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    access_token_encrypted: Mapped[str] = mapped_column(Text)
    refresh_token_encrypted: Mapped[str] = mapped_column(Text)
    scope: Mapped[dict] = mapped_column(JSON, default=list)
    expires_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    last_validated_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

class ChannelSettings(Base):
    __tablename__="channel_settings"
    channel_id: Mapped[str] = mapped_column(String, ForeignKey("channels.id"), primary_key=True)
    reward_title: Mapped[str] = mapped_column(String, default="Notiz an ChatPin")
    reward_cost: Mapped[int] = mapped_column(Integer, default=500)
    max_redemptions_per_stream: Mapped[int|None] = mapped_column(Integer, nullable=True)
    max_redemptions_per_user_per_stream: Mapped[int|None] = mapped_column(Integer, nullable=True)
    global_cooldown_seconds: Mapped[int|None] = mapped_column(Integer, nullable=True)
    max_note_length: Mapped[int] = mapped_column(Integer, default=300)
    allow_links: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_publish: Mapped[bool] = mapped_column(Boolean, default=False)
    chat_command_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    mod_free_pins_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    word_filter: Mapped[list] = mapped_column(JSON, default=list)
    overlay_theme: Mapped[dict] = mapped_column(JSON, default=dict)
    overlay_display_seconds: Mapped[int] = mapped_column(Integer, default=12)

class TwitchReward(Base):
    __tablename__="twitch_rewards"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    channel_id: Mapped[str] = mapped_column(String, ForeignKey("channels.id"), index=True)
    twitch_reward_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    title: Mapped[str] = mapped_column(String)
    cost: Mapped[int] = mapped_column(Integer)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    prompt: Mapped[str] = mapped_column(Text, default="Hinterlasse eine Notiz für die ChatPin-Pinnwand.")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

class StreamSession(Base):
    __tablename__="stream_sessions"
    __table_args__=(UniqueConstraint("channel_id","twitch_stream_id", name="uq_stream_channel_twitch"),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    channel_id: Mapped[str] = mapped_column(String, ForeignKey("channels.id"), index=True)
    twitch_stream_id: Mapped[str|None] = mapped_column(String, nullable=True, index=True)
    title: Mapped[str] = mapped_column(String, default="")
    category_name: Mapped[str] = mapped_column(String, default="")
    category_id: Mapped[str] = mapped_column(String, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    ended_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    status: Mapped[StreamStatus] = mapped_column(Enum(StreamStatus), default=StreamStatus.live)

class Note(Base):
    __tablename__="notes"
    __table_args__=(UniqueConstraint("channel_id","twitch_redemption_id", name="uq_note_redemption"), UniqueConstraint("channel_id","twitch_event_id", name="uq_note_event"))
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    channel_id: Mapped[str] = mapped_column(String, ForeignKey("channels.id"), index=True)
    stream_session_id: Mapped[str] = mapped_column(String, ForeignKey("stream_sessions.id"), index=True)
    source_note_id: Mapped[str|None] = mapped_column(String, ForeignKey("notes.id"), nullable=True)
    twitch_redemption_id: Mapped[str|None] = mapped_column(String, nullable=True)
    twitch_event_id: Mapped[str|None] = mapped_column(String, nullable=True)
    twitch_viewer_user_id: Mapped[str] = mapped_column(String, index=True)
    viewer_display_name: Mapped[str] = mapped_column(String)
    original_text: Mapped[str] = mapped_column(Text)
    display_text: Mapped[str|None] = mapped_column(Text, nullable=True)
    category: Mapped[NoteCategory] = mapped_column(Enum(NoteCategory), default=NoteCategory.other)
    status: Mapped[NoteStatus] = mapped_column(Enum(NoteStatus), default=NoteStatus.waiting, index=True)
    pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    carry_to_next_stream: Mapped[bool] = mapped_column(Boolean, default=False)
    streamer_response: Mapped[str|None] = mapped_column(Text, nullable=True)
    rejection_reason: Mapped[str|None] = mapped_column(Text, nullable=True)
    stream_offset_seconds: Mapped[int|None] = mapped_column(Integer, nullable=True)
    stream_timestamp_label: Mapped[str|None] = mapped_column(String, nullable=True)
    vod_url: Mapped[str|None] = mapped_column(String, nullable=True)
    moderated_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    moderated_by_user_id: Mapped[str|None] = mapped_column(String, ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

class AuditLog(Base):
    __tablename__="audit_logs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    channel_id: Mapped[str] = mapped_column(String, ForeignKey("channels.id"), index=True)
    note_id: Mapped[str|None] = mapped_column(String, ForeignKey("notes.id"), nullable=True)
    actor_user_id: Mapped[str|None] = mapped_column(String, ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String)
    old_status: Mapped[str|None] = mapped_column(String, nullable=True)
    new_status: Mapped[str|None] = mapped_column(String, nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

class ChannelModerator(Base):
    __tablename__="channel_moderators"
    __table_args__=(UniqueConstraint("channel_id","user_id", name="uq_channel_user_role"),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    channel_id: Mapped[str] = mapped_column(String, ForeignKey("channels.id"), index=True)
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.moderator)
    revoked_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

class BlockedViewer(Base):
    __tablename__="blocked_viewers"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    channel_id: Mapped[str] = mapped_column(String, ForeignKey("channels.id"), index=True)
    twitch_viewer_user_id: Mapped[str] = mapped_column(String, index=True)
    viewer_display_name: Mapped[str] = mapped_column(String, default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    revoked_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

class EventSubSubscription(Base):
    __tablename__="eventsub_subscriptions"
    __table_args__=(UniqueConstraint("channel_id","subscription_type", name="uq_eventsub_channel_type"),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    channel_id: Mapped[str] = mapped_column(String, ForeignKey("channels.id"), index=True)
    twitch_subscription_id: Mapped[str|None] = mapped_column(String, nullable=True, index=True)
    subscription_type: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="pending")
    callback_url: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

class EventSubEvent(Base):
    __tablename__="eventsub_events"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    message_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    event_id: Mapped[str|None] = mapped_column(String, nullable=True)
    subscription_type: Mapped[str] = mapped_column(String, default="")
    channel_id: Mapped[str|None] = mapped_column(String, ForeignKey("channels.id"), nullable=True)
    status: Mapped[str] = mapped_column(String, default="received")
    error: Mapped[str|None] = mapped_column(Text, nullable=True)
    payload_redacted: Mapped[dict] = mapped_column(JSON, default=dict)
    received_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    processed_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)

class OverlayToken(Base):
    __tablename__="overlay_tokens"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    channel_id: Mapped[str] = mapped_column(String, ForeignKey("channels.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String, unique=True, index=True)
    name: Mapped[str] = mapped_column(String, default="OBS Overlay")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    last_used_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
