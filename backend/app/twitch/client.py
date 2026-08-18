from datetime import datetime
import httpx
from app.core.config import settings

HELIX='https://api.twitch.tv/helix'
AUTH='https://id.twitch.tv/oauth2'

class TwitchClient:
    def __init__(self):
        self.mock = settings.dev_mock_twitch

    def _headers(self, token: str) -> dict:
        return {'Client-Id': settings.twitch_client_id, 'Authorization': f'Bearer {token}'}

    async def exchange_code(self, code: str) -> dict:
        if self.mock:
            return {'access_token':'mock-access','refresh_token':'mock-refresh','expires_in':3600,'scope':['channel:manage:redemptions','channel:read:redemptions']}
        async with httpx.AsyncClient(timeout=30) as c:
            r=await c.post(f'{AUTH}/token', data={'client_id':settings.twitch_client_id,'client_secret':settings.twitch_client_secret,'code':code,'grant_type':'authorization_code','redirect_uri':settings.twitch_redirect_uri})
            r.raise_for_status(); return r.json()

    async def refresh_token(self, refresh_token: str) -> dict:
        async with httpx.AsyncClient(timeout=30) as c:
            r=await c.post(f'{AUTH}/token', data={'client_id':settings.twitch_client_id,'client_secret':settings.twitch_client_secret,'grant_type':'refresh_token','refresh_token':refresh_token})
            r.raise_for_status(); return r.json()

    async def validate_token(self, access_token: str) -> dict:
        if self.mock:
            return {'client_id': settings.twitch_client_id or 'mock-client','login': settings.default_channel_login,'user_id':'1001','scopes':['channel:manage:redemptions','channel:read:redemptions'],'expires_in':3600}
        async with httpx.AsyncClient(timeout=20) as c:
            r=await c.get(f'{AUTH}/validate', headers={'Authorization':f'OAuth {access_token}'})
            r.raise_for_status(); return r.json()

    async def get_user(self, access_token: str) -> dict:
        if self.mock:
            return {'id':'1001','login':settings.default_channel_login,'display_name':'Hoktaar','profile_image_url':''}
        async with httpx.AsyncClient(timeout=20) as c:
            r=await c.get(f'{HELIX}/users', headers=self._headers(access_token))
            r.raise_for_status(); data=r.json().get('data') or []
            if not data: raise RuntimeError('Twitch user not found')
            return data[0]

    async def get_users_by_login(self, access_token: str, logins: list[str]) -> list[dict]:
        clean=[x.lower().lstrip('@') for x in logins if x]
        if self.mock:
            return [{'id':f'mock-{x}','login':x,'display_name':x,'profile_image_url':''} for x in clean]
        async with httpx.AsyncClient(timeout=20) as c:
            r=await c.get(f'{HELIX}/users', params=[('login',x) for x in clean], headers=self._headers(access_token))
            r.raise_for_status(); return r.json().get('data') or []

    async def get_moderators(self, broadcaster_id: str, access_token: str) -> list[dict]:
        if self.mock:
            return []
        out=[]; params={'broadcaster_id':broadcaster_id,'first':100}
        async with httpx.AsyncClient(timeout=30) as c:
            while True:
                r=await c.get(f'{HELIX}/moderation/moderators', params=params, headers=self._headers(access_token))
                r.raise_for_status(); js=r.json(); out.extend(js.get('data') or [])
                cursor=(js.get('pagination') or {}).get('cursor')
                if not cursor: break
                params['after']=cursor
        return out

    async def create_reward(self, broadcaster_id: str, token: str, payload: dict) -> dict:
        if self.mock:
            return {'id':'reward-chatpin-mock','title':payload['title'],'cost':payload['cost'],'is_enabled':payload.get('is_enabled',True)}
        body={
            'title': payload['title'], 'cost': payload['cost'],
            'prompt': payload.get('prompt','Hinterlasse eine Notiz für die ChatPin-Pinnwand.'),
            'is_enabled': payload.get('is_enabled', True),
            'is_user_input_required': True,
        }
        for src,dst in [('max_per_stream','max_per_stream_setting'),('max_per_user_per_stream','max_per_user_per_stream_setting'),('global_cooldown_seconds','global_cooldown_setting')]:
            if payload.get(src) is not None:
                if src=='global_cooldown_seconds': body[dst]={'is_enabled':True,'global_cooldown_seconds':payload[src]}
                elif src=='max_per_stream': body[dst]={'is_enabled':True,'max_per_stream':payload[src]}
                else: body[dst]={'is_enabled':True,'max_per_user_per_stream':payload[src]}
        async with httpx.AsyncClient(timeout=30) as c:
            r=await c.post(f'{HELIX}/channel_points/custom_rewards', params={'broadcaster_id':broadcaster_id}, headers=self._headers(token), json=body)
            r.raise_for_status(); return (r.json().get('data') or [])[0]

    async def update_redemption_status(self, broadcaster_id: str, reward_id: str, redemption_id: str, status: str, token: str) -> dict:
        if self.mock:
            return {'id': redemption_id, 'status': status}
        async with httpx.AsyncClient(timeout=30) as c:
            r=await c.patch(f'{HELIX}/channel_points/custom_rewards/redemptions', params={'broadcaster_id':broadcaster_id,'reward_id':reward_id,'id':redemption_id}, headers=self._headers(token), json={'status':status})
            r.raise_for_status(); data=r.json().get('data') or []
            return data[0] if data else {'id':redemption_id,'status':status}

    async def create_eventsub_subscription(self, access_token: str, subscription_type: str, broadcaster_id: str) -> dict:
        callback=f'{settings.public_base_url}/webhooks/twitch/eventsub'
        if self.mock:
            return {'id':f'mock-{subscription_type}-{broadcaster_id}','status':'enabled','type':subscription_type,'transport':{'callback':callback}}
        conditions={
            'channel.channel_points_custom_reward_redemption.add': {'broadcaster_user_id': broadcaster_id},
            'stream.online': {'broadcaster_user_id': broadcaster_id},
            'stream.offline': {'broadcaster_user_id': broadcaster_id},
        }
        body={'type':subscription_type,'version':'1','condition':conditions[subscription_type],'transport':{'method':'webhook','callback':callback,'secret':settings.eventsub_secret}}
        async with httpx.AsyncClient(timeout=30) as c:
            r=await c.post(f'{HELIX}/eventsub/subscriptions', headers=self._headers(access_token), json=body)
            r.raise_for_status(); return (r.json().get('data') or [])[0]

    async def get_stream(self, broadcaster_id: str, token: str | None = None) -> dict | None:
        if self.mock:
            return {'id':'mock-stream','title':'Mock Livestream','game_id':'0','game_name':'Just Chatting','started_at':datetime.utcnow().isoformat()+'Z'}
        headers={'Client-Id':settings.twitch_client_id}
        if token: headers['Authorization']=f'Bearer {token}'
        async with httpx.AsyncClient(timeout=20) as c:
            r=await c.get(f'{HELIX}/streams', params={'user_id':broadcaster_id}, headers=headers)
            r.raise_for_status(); data=r.json().get('data') or []
            return data[0] if data else None

twitch = TwitchClient()
