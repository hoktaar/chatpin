from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.crypto import encrypt_text, decrypt_text, token_hash
from app.db.models import Channel, ChannelModerator, ChannelSettings, OAuthState, OAuthToken, Role, User
from app.twitch.client import twitch

SCOPES=['channel:manage:redemptions','channel:read:redemptions','chat:read','moderation:read']

def build_auth_url(state: str, client_id: str, redirect_uri: str) -> str:
    from urllib.parse import urlencode
    return 'https://id.twitch.tv/oauth2/authorize?' + urlencode({'client_id':client_id,'redirect_uri':redirect_uri,'response_type':'code','scope':' '.join(SCOPES),'state':state})

def create_oauth_state(db: Session, raw_state: str, redirect_after: str='/') -> OAuthState:
    row=OAuthState(state_hash=token_hash(raw_state), redirect_after=redirect_after)
    db.add(row); db.commit(); return row

def consume_oauth_state(db: Session, raw_state: str) -> OAuthState|None:
    row=db.scalar(select(OAuthState).where(OAuthState.state_hash==token_hash(raw_state), OAuthState.consumed_at.is_(None)))
    if not row: return None
    if (datetime.utcnow()-row.created_at).total_seconds()>900: return None
    row.consumed_at=datetime.utcnow(); db.commit(); return row

async def connect_channel_from_code(db: Session, code: str) -> Channel:
    token=await twitch.exchange_code(code)
    user_data=await twitch.get_user(token['access_token'])
    user=db.scalar(select(User).where(User.twitch_user_id==user_data['id']))
    if not user:
        user=User(twitch_user_id=user_data['id'],login=user_data['login'],display_name=user_data['display_name'],profile_image_url=user_data.get('profile_image_url') or None)
        db.add(user); db.flush()
    else:
        user.login=user_data['login']; user.display_name=user_data['display_name']; user.profile_image_url=user_data.get('profile_image_url') or None
    ch=db.scalar(select(Channel).where(Channel.broadcaster_twitch_user_id==user_data['id']))
    if not ch:
        ch=Channel(broadcaster_twitch_user_id=user_data['id'],broadcaster_user_id=user.id,login=user.login,display_name=user.display_name,profile_image_url=user.profile_image_url)
        db.add(ch); db.flush()
        db.add(ChannelSettings(channel_id=ch.id))
        db.add(ChannelModerator(channel_id=ch.id,user_id=user.id,role=Role.owner))
    else:
        ch.login=user.login; ch.display_name=user.display_name; ch.profile_image_url=user.profile_image_url
    existing=db.scalar(select(OAuthToken).where(OAuthToken.channel_id==ch.id,user_id==user.id)) if False else None
    old=db.scalar(select(OAuthToken).where(OAuthToken.channel_id==ch.id, OAuthToken.user_id==user.id))
    expires_at=datetime.utcnow()+timedelta(seconds=int(token.get('expires_in',3600)))
    if not old:
        old=OAuthToken(channel_id=ch.id,user_id=user.id,access_token_encrypted=encrypt_text(token['access_token']),refresh_token_encrypted=encrypt_text(token['refresh_token']),scope=token.get('scope') or SCOPES,expires_at=expires_at,last_validated_at=datetime.utcnow())
        db.add(old)
    else:
        old.access_token_encrypted=encrypt_text(token['access_token']); old.refresh_token_encrypted=encrypt_text(token.get('refresh_token') or decrypt_text(old.refresh_token_encrypted)); old.scope=token.get('scope') or SCOPES; old.expires_at=expires_at; old.last_validated_at=datetime.utcnow()
    db.commit(); return ch

def channel_access_token(db: Session, channel_id: str) -> str:
    row=db.scalar(select(OAuthToken).where(OAuthToken.channel_id==channel_id).order_by(OAuthToken.updated_at.desc()))
    if not row: raise RuntimeError('channel has no oauth token')
    return decrypt_text(row.access_token_encrypted)
