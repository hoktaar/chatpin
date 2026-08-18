from datetime import datetime, timezone
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.security import has_link
from app.db.models import *
from app.twitch.client import twitch

CATEGORIES=[c.value for c in NoteCategory]
PUBLIC_STATUSES={NoteStatus.accepted, NoteStatus.pinned, NoteStatus.done}

def parse_twitch_time(value: str|None) -> datetime:
    if not value:
        return datetime.utcnow()
    try:
        return datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(timezone.utc).replace(tzinfo=None)
    except Exception:
        return datetime.utcnow()

def fmt_offset(seconds: int|None) -> str|None:
    if seconds is None:
        return None
    seconds=max(0,int(seconds))
    h=seconds//3600; m=(seconds%3600)//60; s=seconds%60
    return f'{h:02d}:{m:02d}:{s:02d}'

def ensure_mock_channel(db: Session) -> Channel:
    user=db.scalar(select(User).where(User.twitch_user_id=='1001'))
    if not user:
        user=User(twitch_user_id='1001', login='hoktaar', display_name='Hoktaar', profile_image_url='')
        db.add(user); db.flush()
    ch=db.scalar(select(Channel).where(Channel.broadcaster_twitch_user_id=='1001'))
    if not ch:
        ch=Channel(broadcaster_twitch_user_id='1001', broadcaster_user_id=user.id, login='hoktaar', display_name='Hoktaar')
        db.add(ch); db.flush()
        db.add(ChannelSettings(channel_id=ch.id))
        db.add(ChannelModerator(channel_id=ch.id, user_id=user.id, role=Role.owner))
        db.add(TwitchReward(channel_id=ch.id, twitch_reward_id='reward-chatpin-mock', title='Notiz an ChatPin', cost=500))
        db.flush()
    db.commit(); return ch

def current_stream(db: Session, channel: Channel, twitch_stream: dict|None=None) -> StreamSession:
    live=db.scalar(select(StreamSession).where(StreamSession.channel_id==channel.id, StreamSession.status==StreamStatus.live).order_by(StreamSession.started_at.desc()))
    if live: return live
    twitch_stream=twitch_stream or {'id':'manual-'+channel.id[:8], 'title':'Aktueller Stream', 'game_id':'', 'game_name':'', 'started_at':datetime.utcnow().isoformat()+'Z'}
    s=StreamSession(channel_id=channel.id, twitch_stream_id=twitch_stream.get('id'), title=twitch_stream.get('title') or '', category_id=twitch_stream.get('game_id') or '', category_name=twitch_stream.get('game_name') or '', started_at=parse_twitch_time(twitch_stream.get('started_at')), status=StreamStatus.live)
    db.add(s); db.commit(); db.refresh(s); return s

def note_to_dict(n: Note) -> dict:
    return {
        'id':n.id,'channelId':n.channel_id,'streamSessionId':n.stream_session_id,'viewerDisplayName':n.viewer_display_name,
        'originalText':n.original_text,'displayText':n.display_text or n.original_text,'category':n.category.value,
        'status':n.status.value,'pinned':n.pinned,'carryToNextStream':n.carry_to_next_stream,
        'streamerResponse':n.streamer_response,'rejectionReason':n.rejection_reason,'createdAt':n.created_at.isoformat(),
        'streamOffsetSeconds':n.stream_offset_seconds,'streamTimestampLabel':n.stream_timestamp_label,'vodUrl':n.vod_url,
        'moderatedAt':n.moderated_at.isoformat() if n.moderated_at else None
    }

def create_note_from_redemption(db: Session, payload: dict) -> Note|None:
    event=payload.get('event') or payload
    broadcaster_id=event.get('broadcaster_user_id') or event.get('broadcaster_user_id'.replace('_',''))
    channel=db.scalar(select(Channel).where(Channel.broadcaster_twitch_user_id==str(broadcaster_id)))
    if not channel: return None
    reward=db.scalar(select(TwitchReward).where(TwitchReward.channel_id==channel.id))
    reward_id=((event.get('reward') or {}).get('id') or event.get('reward_id'))
    if reward and reward_id and reward_id != reward.twitch_reward_id: return None
    redemption_id=event.get('id') or event.get('redemption_id')
    if redemption_id and db.scalar(select(Note).where(Note.channel_id==channel.id, Note.twitch_redemption_id==redemption_id)):
        return db.scalar(select(Note).where(Note.channel_id==channel.id, Note.twitch_redemption_id==redemption_id))
    settings=db.get(ChannelSettings, channel.id) or ChannelSettings(channel_id=channel.id)
    viewer_id=str(event.get('user_id') or event.get('viewer_user_id') or '')
    if db.scalar(select(BlockedViewer).where(BlockedViewer.channel_id==channel.id, BlockedViewer.twitch_viewer_user_id==viewer_id, BlockedViewer.revoked_at.is_(None))):
        return None
    stream=current_stream(db, channel)
    if settings.max_redemptions_per_user_per_stream:
        count=db.scalar(select(func.count(Note.id)).where(Note.channel_id==channel.id, Note.stream_session_id==stream.id, Note.twitch_viewer_user_id==viewer_id)) or 0
        if count >= settings.max_redemptions_per_user_per_stream: return None
    text=str(event.get('user_input') or event.get('input') or '')[:settings.max_note_length]
    if not settings.allow_links and has_link(text):
        status=NoteStatus.waiting
        category=NoteCategory.link
    else:
        status=NoteStatus.accepted if settings.auto_publish else NoteStatus.waiting
        category=NoteCategory.other
    submitted_at=datetime.utcnow()
    offset=max(0,int((submitted_at-stream.started_at).total_seconds())) if stream.started_at else None
    n=Note(channel_id=channel.id, stream_session_id=stream.id, twitch_redemption_id=redemption_id, twitch_event_id=payload.get('event_id') or event.get('id'), twitch_viewer_user_id=viewer_id, viewer_display_name=event.get('user_name') or event.get('viewer_display_name') or 'Zuschauer', original_text=text, category=category, status=status, created_at=submitted_at, stream_offset_seconds=offset, stream_timestamp_label=fmt_offset(offset))
    db.add(n)
    try: db.commit()
    except IntegrityError:
        db.rollback(); return db.scalar(select(Note).where(Note.channel_id==channel.id, Note.twitch_redemption_id==redemption_id))
    db.refresh(n); return n

def audit(db:Session, channel_id:str, note:Note|None, actor:str|None, action:str, old:str|None=None, new:str|None=None, meta:dict|None=None):
    db.add(AuditLog(channel_id=channel_id, note_id=note.id if note else None, actor_user_id=actor, action=action, old_status=old, new_status=new, metadata_json=meta or {}))

def moderate_note(db: Session, note_id: str, action: str, actor_user_id: str|None=None, **fields) -> Note:
    n=db.get(Note, note_id)
    if not n: raise ValueError('note not found')
    old=n.status.value
    if action=='accept': n.status=NoteStatus.accepted
    elif action=='reject': n.status=NoteStatus.rejected; n.rejection_reason=fields.get('reason')
    elif action=='pin': n.status=NoteStatus.pinned; n.pinned=True
    elif action=='unpin': n.pinned=False; n.status=NoteStatus.accepted
    elif action=='done': n.status=NoteStatus.done
    elif action=='archive': n.status=NoteStatus.archived
    elif action=='update': pass
    else: raise ValueError('unknown action')
    if 'display_text' in fields: n.display_text=fields['display_text']
    if 'category' in fields and fields['category']: n.category=NoteCategory(fields['category'])
    if 'streamer_response' in fields: n.streamer_response=fields['streamer_response']
    if 'carry_to_next_stream' in fields: n.carry_to_next_stream=bool(fields['carry_to_next_stream'])
    n.moderated_at=datetime.utcnow(); n.moderated_by_user_id=actor_user_id
    audit(db,n.channel_id,n,actor_user_id,action,old,n.status.value,fields)
    db.commit(); db.refresh(n); return n
