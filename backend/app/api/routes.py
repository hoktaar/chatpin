import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import *
from app.services.notes import ensure_mock_channel, current_stream, create_note_from_redemption, note_to_dict, moderate_note, PUBLIC_STATUSES
from app.services.ws import hub
from app.twitch.signatures import verified_body
from app.core.config import settings
from app.core.crypto import new_token, token_hash
from app.services.oauth import build_auth_url, channel_access_token, connect_channel_from_code, consume_oauth_state, create_oauth_state
from app.services.auth import clear_session_cookie, create_login_session, current_user, require_channel_access, revoke_current_session, set_session_cookie, user_channels
from app.twitch.client import twitch

router=APIRouter()

@router.get('/api/auth/twitch/login')
def twitch_login(redirect_after:str='/', db:Session=Depends(get_db)):
    if not settings.twitch_client_id:
        raise HTTPException(500,'TWITCH_CLIENT_ID missing')
    state=new_token(32)
    create_oauth_state(db,state,redirect_after)
    return RedirectResponse(build_auth_url(state, settings.twitch_client_id, settings.twitch_redirect_uri), status_code=302)

@router.get('/api/auth/twitch/callback')
async def twitch_callback(code:str='', state:str='', error:str='', db:Session=Depends(get_db)):
    if error:
        raise HTTPException(400,error)
    state_row = consume_oauth_state(db,state) if code and state else None
    if not code or not state or not state_row:
        raise HTTPException(400,'invalid oauth state')
    ch=await connect_channel_from_code(db,code)
    current_stream(db,ch,await twitch.get_stream(ch.broadcaster_twitch_user_id, channel_access_token(db,ch.id)))
    user=db.get(User,ch.broadcaster_user_id)
    if not user:
        raise HTTPException(500,'oauth user missing')
    response=RedirectResponse(state_row.redirect_after or '/', status_code=302)
    set_session_cookie(response, create_login_session(db,user))
    return response

@router.post('/api/auth/logout')
def logout(request:Request, db:Session=Depends(get_db)):
    response=Response(content='{"ok":true}', media_type='application/json')
    revoke_current_session(db, request)
    clear_session_cookie(response)
    return response

class NoteAction(BaseModel):
    action: str
    reason: str|None=None
    display_text: str|None=None
    category: str|None=None
    streamer_response: str|None=None
    carry_to_next_stream: bool|None=None

class SettingsUpdate(BaseModel):
    reward_title: str|None=None
    reward_cost: int|None=None
    max_note_length: int|None=None
    allow_links: bool|None=None
    auto_publish: bool|None=None
    max_redemptions_per_stream: int|None=None
    max_redemptions_per_user_per_stream: int|None=None
    global_cooldown_seconds: int|None=None
    chat_command_enabled: bool|None=None
    mod_free_pins_enabled: bool|None=None
    overlay_theme: dict|None=None
    overlay_display_seconds: int|None=None

class MockRedemption(BaseModel):
    text: str
    viewer_id: str='viewer1'
    viewer_name: str='TestViewer'
    reward_id: str='reward-chatpin-mock'

class ModAdd(BaseModel):
    login: str

@router.post('/api/dev/connect')
def dev_connect(db: Session=Depends(get_db)):
    if not settings.dev_mock_twitch:
        raise HTTPException(404,'dev endpoint disabled')
    ch=ensure_mock_channel(db)
    current_stream(db,ch)
    return {'ok':True,'channel':channel_dict(ch)}

@router.get('/api/me')
def me(request:Request, db:Session=Depends(get_db)):
    if settings.dev_mock_twitch:
        ch=ensure_mock_channel(db)
        return {'authenticated': True, 'user': {'id':'dev','login':'dev','displayName':'Dev'}, 'channels':[channel_dict(ch)]}
    user=current_user(db, request)
    if not user:
        return {'authenticated': False, 'user': None, 'channels': []}
    return {'authenticated': True, 'user': {'id':user.id,'twitchUserId':user.twitch_user_id,'login':user.login,'displayName':user.display_name,'profileImageUrl':user.profile_image_url}, 'channels':[channel_dict(ch) for ch in user_channels(db,user)]}

def channel_dict(ch:Channel):
    return {'id':ch.id,'login':ch.login,'displayName':ch.display_name,'profileImageUrl':ch.profile_image_url,'publicBoardVisibility':ch.public_board_visibility,'autoPublish':ch.auto_publish}

def get_channel(db:Session, channel_id:str)->Channel:
    ch=db.get(Channel, channel_id)
    if not ch: raise HTTPException(404,'channel not found')
    return ch

@router.get('/api/channels/{channel_id}/dashboard')
def dashboard(channel_id:str, request:Request, db:Session=Depends(get_db)):
    _, ch=require_channel_access(db, request, channel_id)
    stream=db.scalar(select(StreamSession).where(StreamSession.channel_id==ch.id, StreamSession.status==StreamStatus.live).order_by(StreamSession.started_at.desc()))
    notes=db.scalars(select(Note).where(Note.channel_id==ch.id).order_by(Note.created_at.desc()).limit(300)).all()
    settings_row=db.get(ChannelSettings,ch.id)
    reward=db.scalar(select(TwitchReward).where(TwitchReward.channel_id==ch.id))
    return {'channel':channel_dict(ch),'currentStream':stream_dict(stream) if stream else None,'settings':settings_dict(settings_row),'reward':reward_dict(reward),'notes':[note_to_dict(n) for n in notes]}

@router.get('/api/channels/{channel_id}/settings')
def read_settings(channel_id:str, request:Request, db:Session=Depends(get_db)):
    require_channel_access(db, request, channel_id); return settings_dict(db.get(ChannelSettings, channel_id))

@router.put('/api/channels/{channel_id}/settings')
def update_settings(channel_id:str, body:SettingsUpdate, request:Request, db:Session=Depends(get_db)):
    require_channel_access(db, request, channel_id, owner_only=True)
    s=db.get(ChannelSettings,channel_id) or ChannelSettings(channel_id=channel_id); db.add(s)
    for k,v in body.model_dump(exclude_unset=True).items():
        if v is not None and hasattr(s,k): setattr(s,k,v)
    db.commit(); return settings_dict(s)

@router.post('/api/channels/{channel_id}/reward')
async def create_reward(channel_id:str, request:Request, db:Session=Depends(get_db)):
    _, ch=require_channel_access(db, request, channel_id, owner_only=True); s=db.get(ChannelSettings,ch.id) or ChannelSettings(channel_id=ch.id)
    payload={'title':s.reward_title,'cost':s.reward_cost,'is_user_input_required':True,'is_enabled':True,'prompt':'Hinterlasse eine Notiz für die ChatPin-Pinnwand.'}
    token='mock-token' if settings.dev_mock_twitch else channel_access_token(db,ch.id)
    data=await twitch.create_reward(ch.broadcaster_twitch_user_id,token,payload)
    reward=db.scalar(select(TwitchReward).where(TwitchReward.channel_id==ch.id))
    if not reward:
        reward=TwitchReward(channel_id=ch.id,twitch_reward_id=data['id'],title=data['title'],cost=data['cost'],is_enabled=data.get('is_enabled',True)); db.add(reward)
    else:
        reward.twitch_reward_id=data['id']; reward.title=data['title']; reward.cost=data['cost']; reward.is_enabled=data.get('is_enabled',True)
    db.commit(); return reward_dict(reward)

@router.post('/api/channels/{channel_id}/eventsub/subscribe')
async def subscribe_eventsub(channel_id:str, request:Request, db:Session=Depends(get_db)):
    _, ch=require_channel_access(db, request, channel_id, owner_only=True)
    token='mock-token' if settings.dev_mock_twitch else channel_access_token(db,ch.id)
    created=[]
    for sub_type in ['channel.channel_points_custom_reward_redemption.add','stream.online','stream.offline']:
        data=await twitch.create_eventsub_subscription(token, sub_type, ch.broadcaster_twitch_user_id)
        row=db.scalar(select(EventSubSubscription).where(EventSubSubscription.channel_id==ch.id, EventSubSubscription.subscription_type==sub_type))
        callback=(data.get('transport') or {}).get('callback') or f'{settings.public_base_url}/webhooks/twitch/eventsub'
        if not row:
            row=EventSubSubscription(channel_id=ch.id, twitch_subscription_id=data.get('id'), subscription_type=sub_type, status=data.get('status','pending'), callback_url=callback)
            db.add(row)
        else:
            row.twitch_subscription_id=data.get('id'); row.status=data.get('status','pending'); row.callback_url=callback
        created.append({'type':sub_type,'id':data.get('id'),'status':data.get('status','pending')})
    db.commit()
    return {'ok':True,'subscriptions':created}

@router.get('/api/channels/{channel_id}/eventsub/subscriptions')
def list_eventsub_subscriptions(channel_id:str, request:Request, db:Session=Depends(get_db)):
    require_channel_access(db, request, channel_id)
    rows=db.scalars(select(EventSubSubscription).where(EventSubSubscription.channel_id==channel_id).order_by(EventSubSubscription.subscription_type)).all()
    return [{'id':r.id,'twitchSubscriptionId':r.twitch_subscription_id,'type':r.subscription_type,'status':r.status,'callbackUrl':r.callback_url} for r in rows]

@router.get('/api/channels/{channel_id}/notes')
def list_notes(channel_id:str, request:Request, status:str='', db:Session=Depends(get_db)):
    require_channel_access(db, request, channel_id)
    q=select(Note).where(Note.channel_id==channel_id).order_by(Note.created_at.desc())
    if status: q=q.where(Note.status==NoteStatus(status))
    return [note_to_dict(n) for n in db.scalars(q).all()]

@router.post('/api/channels/{channel_id}/notes/{note_id}/action')
async def note_action(channel_id:str, note_id:str, body:NoteAction, request:Request, db:Session=Depends(get_db)):
    user,ch=require_channel_access(db, request, channel_id)
    note=db.get(Note,note_id)
    if not note or note.channel_id != channel_id:
        raise HTTPException(404,'note not found')
    try: n=moderate_note(db,note_id,body.action,actor_user_id=user.id,**body.model_dump(exclude={'action'}, exclude_unset=True))
    except ValueError as e: raise HTTPException(400,str(e))
    reward=db.scalar(select(TwitchReward).where(TwitchReward.channel_id==channel_id))
    if body.action=='reject' and reward and n.twitch_redemption_id:
        token='mock-token' if settings.dev_mock_twitch else channel_access_token(db,ch.id)
        await twitch.update_redemption_status(ch.broadcaster_twitch_user_id, reward.twitch_reward_id, n.twitch_redemption_id, 'CANCELED', token)
    if body.action in ('accept','pin') and reward and n.twitch_redemption_id:
        token='mock-token' if settings.dev_mock_twitch else channel_access_token(db,ch.id)
        await twitch.update_redemption_status(ch.broadcaster_twitch_user_id, reward.twitch_reward_id, n.twitch_redemption_id, 'FULFILLED', token)
    payload={'type':'note.updated','note':note_to_dict(n)}
    await hub.broadcast(f'dashboard:{channel_id}',payload); await hub.broadcast(f'board:{channel_id}',payload); await hub.broadcast(f'overlay:{channel_id}',payload)
    return note_to_dict(n)

def _mod_dict(db:Session, row:ChannelModerator):
    u=db.get(User,row.user_id)
    return {'id':row.id,'role':row.role.value if hasattr(row.role,'value') else row.role,'user':{'id':u.id,'login':u.login,'displayName':u.display_name,'profileImageUrl':u.profile_image_url} if u else None,'createdAt':row.created_at.isoformat()}

@router.get('/api/channels/{channel_id}/moderators')
def list_channel_moderators(channel_id:str, request:Request, db:Session=Depends(get_db)):
    require_channel_access(db, request, channel_id, owner_only=True)
    rows=db.scalars(select(ChannelModerator).where(ChannelModerator.channel_id==channel_id, ChannelModerator.revoked_at.is_(None)).order_by(ChannelModerator.created_at)).all()
    return [_mod_dict(db,r) for r in rows]

@router.post('/api/channels/{channel_id}/moderators')
async def add_channel_moderator(channel_id:str, body:ModAdd, request:Request, db:Session=Depends(get_db)):
    _, ch=require_channel_access(db, request, channel_id, owner_only=True)
    token=channel_access_token(db,ch.id)
    users=await twitch.get_users_by_login(token,[body.login])
    if not users: raise HTTPException(404,'Twitch user not found')
    data=users[0]
    u=db.scalar(select(User).where(User.twitch_user_id==data['id']))
    if not u:
        u=User(twitch_user_id=data['id'],login=data['login'],display_name=data.get('display_name') or data['login'],profile_image_url=data.get('profile_image_url') or None); db.add(u); db.flush()
    else:
        u.login=data['login']; u.display_name=data.get('display_name') or data['login']; u.profile_image_url=data.get('profile_image_url') or None
    row=db.scalar(select(ChannelModerator).where(ChannelModerator.channel_id==ch.id, ChannelModerator.user_id==u.id))
    if not row:
        row=ChannelModerator(channel_id=ch.id,user_id=u.id,role=Role.moderator); db.add(row)
    else:
        row.role=Role.moderator if row.role!=Role.owner else Role.owner; row.revoked_at=None
    db.commit(); db.refresh(row); return _mod_dict(db,row)

@router.post('/api/channels/{channel_id}/moderators/import-twitch')
async def import_twitch_moderators(channel_id:str, request:Request, db:Session=Depends(get_db)):
    _, ch=require_channel_access(db, request, channel_id, owner_only=True)
    tok=db.scalar(select(OAuthToken).where(OAuthToken.channel_id==ch.id).order_by(OAuthToken.updated_at.desc()))
    if not tok or 'moderation:read' not in (tok.scope or []):
        raise HTTPException(400,'moderation:read scope missing; reconnect Twitch first')
    token=channel_access_token(db,ch.id)
    mods=await twitch.get_moderators(ch.broadcaster_twitch_user_id, token)
    imported=[]
    for m in mods:
        tid=m.get('user_id'); login=m.get('user_login'); name=m.get('user_name') or login
        if not tid or not login: continue
        u=db.scalar(select(User).where(User.twitch_user_id==tid))
        if not u:
            u=User(twitch_user_id=tid,login=login,display_name=name,profile_image_url=None); db.add(u); db.flush()
        else:
            u.login=login; u.display_name=name
        row=db.scalar(select(ChannelModerator).where(ChannelModerator.channel_id==ch.id, ChannelModerator.user_id==u.id))
        if not row:
            row=ChannelModerator(channel_id=ch.id,user_id=u.id,role=Role.moderator); db.add(row)
        elif row.role!=Role.owner:
            row.role=Role.moderator; row.revoked_at=None
        imported.append(login)
    db.commit()
    return {'ok':True,'count':len(imported),'logins':imported}

@router.delete('/api/channels/{channel_id}/moderators/{moderator_id}')
def revoke_channel_moderator(channel_id:str, moderator_id:str, request:Request, db:Session=Depends(get_db)):
    require_channel_access(db, request, channel_id, owner_only=True)
    row=db.get(ChannelModerator, moderator_id)
    if not row or row.channel_id!=channel_id: raise HTTPException(404,'moderator not found')
    if row.role==Role.owner: raise HTTPException(400,'cannot remove owner')
    row.revoked_at=datetime.utcnow(); db.commit(); return {'ok':True}

@router.post('/api/channels/{channel_id}/blocked-viewers')
def block_viewer(channel_id:str, request:Request, viewer_id:str, viewer_name:str='', reason:str='', db:Session=Depends(get_db)):
    require_channel_access(db, request, channel_id); b=BlockedViewer(channel_id=channel_id,twitch_viewer_user_id=viewer_id,viewer_display_name=viewer_name,reason=reason); db.add(b); db.commit(); return {'ok':True,'id':b.id}

@router.get('/api/public/board/{channel_name}')
def public_board(channel_name:str, db:Session=Depends(get_db)):
    ch=db.scalar(select(Channel).where(Channel.login==channel_name, Channel.deleted_at.is_(None)))
    if not ch or ch.public_board_visibility=='disabled': raise HTTPException(404,'board disabled')
    stream=db.scalar(select(StreamSession).where(StreamSession.channel_id==ch.id, StreamSession.status==StreamStatus.live).order_by(StreamSession.started_at.desc()))
    if ch.public_board_visibility=='live_only' and not stream: raise HTTPException(404,'board visible only while live')
    notes=db.scalars(select(Note).where(Note.channel_id==ch.id, Note.status.in_(list(PUBLIC_STATUSES))).order_by(Note.pinned.desc(), Note.created_at.desc()).limit(100)).all()
    return {'channel':channel_dict(ch),'currentStream':stream_dict(stream) if stream else None,'notes':[note_to_dict(n) for n in notes]}

@router.post('/api/channels/{channel_id}/overlay-token')
def new_overlay_token(channel_id:str, request:Request, db:Session=Depends(get_db)):
    require_channel_access(db, request, channel_id, owner_only=True); token=new_token(); row=OverlayToken(channel_id=channel_id, token_hash=token_hash(token)); db.add(row); db.commit(); return {'token':token,'url':f'{settings.public_base_url}/overlay/{db.get(Channel,channel_id).login}?token={token}'}

@router.get('/api/overlay/{channel_name}')
def overlay_data(channel_name:str, token:str, db:Session=Depends(get_db)):
    ch=db.scalar(select(Channel).where(Channel.login==channel_name))
    if not ch: raise HTTPException(404,'channel not found')
    tok=db.scalar(select(OverlayToken).where(OverlayToken.channel_id==ch.id, OverlayToken.token_hash==token_hash(token), OverlayToken.revoked_at.is_(None)))
    if not tok: raise HTTPException(403,'invalid overlay token')
    tok.last_used_at=datetime.utcnow(); db.commit()
    notes=db.scalars(select(Note).where(Note.channel_id==ch.id, Note.status.in_([NoteStatus.accepted,NoteStatus.pinned]), Note.pinned==True).order_by(Note.updated_at.desc()).limit(10)).all()
    settings_row=db.get(ChannelSettings,ch.id)
    return {'channel':channel_dict(ch),'notes':[note_to_dict(n) for n in notes],'settings':settings_dict(settings_row)}

@router.post('/api/dev/redemption/{channel_id}')
async def mock_redemption(channel_id:str, body:MockRedemption, request:Request, db:Session=Depends(get_db)):
    if settings.dev_mock_twitch:
        ch=get_channel(db,channel_id)
    else:
        _, ch=require_channel_access(db, request, channel_id)
    payload={'event_id':'mock-'+new_token(8),'event':{'id':'red-'+new_token(8),'broadcaster_user_id':ch.broadcaster_twitch_user_id,'reward':{'id':body.reward_id},'user_id':body.viewer_id,'user_name':body.viewer_name,'user_input':body.text}}
    n=create_note_from_redemption(db,payload)
    if not n: raise HTTPException(400,'redemption ignored')
    await hub.broadcast(f'dashboard:{channel_id}',{'type':'note.created','note':note_to_dict(n)})
    return note_to_dict(n)

@router.post('/webhooks/twitch/eventsub')
async def eventsub(request:Request, db:Session=Depends(get_db)):
    body=await verified_body(request)
    message_id=request.headers.get('Twitch-Eventsub-Message-Id','')
    msg_type=request.headers.get('Twitch-Eventsub-Message-Type','')
    if db.scalar(select(EventSubEvent).where(EventSubEvent.message_id==message_id)):
        return {'ok':True,'duplicate':True}
    payload=json.loads(body.decode())
    row=EventSubEvent(message_id=message_id, subscription_type=(payload.get('subscription') or {}).get('type',''), payload_redacted=payload, status='received')
    db.add(row); db.commit()
    if msg_type=='webhook_callback_verification':
        return Response(content=payload.get('challenge',''), media_type='text/plain')
    if msg_type=='notification':
        sub_type=(payload.get('subscription') or {}).get('type','')
        if sub_type.endswith('custom_reward_redemption.add') or 'channel_points_custom_reward_redemption.add' in sub_type:
            n=create_note_from_redemption(db,payload)
            row.status='processed'; row.processed_at=datetime.utcnow(); db.commit()
            if n: await hub.broadcast(f'dashboard:{n.channel_id}',{'type':'note.created','note':note_to_dict(n)})
        elif sub_type=='stream.online':
            event=payload.get('event') or {}; ch=db.scalar(select(Channel).where(Channel.broadcaster_twitch_user_id==event.get('broadcaster_user_id')))
            if ch: current_stream(db,ch,{'id':event.get('id'),'title':'Live','game_id':'','game_name':'','started_at':event.get('started_at') or datetime.utcnow().isoformat()+'Z'})
        elif sub_type=='stream.offline':
            event=payload.get('event') or {}; ch=db.scalar(select(Channel).where(Channel.broadcaster_twitch_user_id==event.get('broadcaster_user_id')))
            if ch:
                s=db.scalar(select(StreamSession).where(StreamSession.channel_id==ch.id, StreamSession.status==StreamStatus.live))
                if s: s.status=StreamStatus.archived; s.ended_at=datetime.utcnow(); db.commit()
    return {'ok':True}

@router.websocket('/ws/{kind}/{channel_id}')
async def ws(kind:str, channel_id:str, websocket:WebSocket):
    room=f'{kind}:{channel_id}'
    await hub.connect(room, websocket)
    try:
        while True: await websocket.receive_text()
    except WebSocketDisconnect:
        hub.disconnect(room, websocket)

def stream_dict(s:StreamSession|None):
    if not s: return None
    return {'id':s.id,'twitchStreamId':s.twitch_stream_id,'title':s.title,'categoryName':s.category_name,'startedAt':s.started_at.isoformat(),'endedAt':s.ended_at.isoformat() if s.ended_at else None,'status':s.status.value}

def settings_dict(s:ChannelSettings|None):
    if not s: return {}
    return {'rewardTitle':s.reward_title,'rewardCost':s.reward_cost,'maxNoteLength':s.max_note_length,'allowLinks':s.allow_links,'autoPublish':s.auto_publish,'chatCommandEnabled':s.chat_command_enabled,'modFreePinsEnabled':s.mod_free_pins_enabled,'overlayTheme':s.overlay_theme or {},'overlayDisplaySeconds':s.overlay_display_seconds,'maxRedemptionsPerStream':s.max_redemptions_per_stream,'maxRedemptionsPerUserPerStream':s.max_redemptions_per_user_per_stream,'globalCooldownSeconds':s.global_cooldown_seconds}

def reward_dict(r:TwitchReward|None):
    if not r: return None
    return {'id':r.id,'twitchRewardId':r.twitch_reward_id,'title':r.title,'cost':r.cost,'isEnabled':r.is_enabled}
