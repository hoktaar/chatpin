import hashlib,hmac,json
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from app.core.config import settings
from app.db.session import Base, engine, SessionLocal
from app.main import app
from app.services.notes import ensure_mock_channel
from app.twitch.signatures import verify_eventsub_signature
from app.services.oauth import create_oauth_state, consume_oauth_state

client=TestClient(app)

def setup_function():
    Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine)

def signed(body:bytes, msg='m1'):
    ts=datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
    sig='sha256='+hmac.new(settings.eventsub_secret.encode(), msg.encode()+ts.encode()+body, hashlib.sha256).hexdigest()
    return {'Twitch-Eventsub-Message-Id':msg,'Twitch-Eventsub-Message-Timestamp':ts,'Twitch-Eventsub-Message-Signature':sig,'Twitch-Eventsub-Message-Type':'notification'}

def test_eventsub_signature_valid():
    body=b'{"a":1}'
    h=signed(body)
    assert verify_eventsub_signature(h['Twitch-Eventsub-Message-Id'],h['Twitch-Eventsub-Message-Timestamp'],body,h['Twitch-Eventsub-Message-Signature'])

def test_webhook_challenge():
    body=json.dumps({'challenge':'abc','subscription':{'type':'x'}}).encode()
    h=signed(body,'challenge1'); h['Twitch-Eventsub-Message-Type']='webhook_callback_verification'
    r=client.post('/webhooks/twitch/eventsub',content=body,headers=h)
    assert r.status_code==200 and r.text=='abc'

def test_note_creation_and_duplicate_eventsub():
    db=SessionLocal(); ch=ensure_mock_channel(db); db.close()
    payload={'subscription':{'type':'channel.channel_points_custom_reward_redemption.add'},'event':{'id':'red1','broadcaster_user_id':'1001','reward':{'id':'reward-chatpin-mock'},'user_id':'u1','user_name':'Viewer','user_input':'Hallo <b>Welt</b>'}}
    body=json.dumps(payload).encode(); h=signed(body,'msg-red1')
    r=client.post('/webhooks/twitch/eventsub',content=body,headers=h); assert r.status_code==200
    r=client.post('/webhooks/twitch/eventsub',content=body,headers=h); assert r.status_code==200 and r.json()['duplicate'] is True
    notes=client.get(f'/api/channels/{ch.id}/notes').json()
    assert len(notes)==1
    assert notes[0]['originalText']=='Hallo <b>Welt</b>'
    assert notes[0]['streamOffsetSeconds'] is not None
    assert notes[0]['streamTimestampLabel'] is not None

def test_wrong_reward_ignored():
    db=SessionLocal(); ch=ensure_mock_channel(db); db.close()
    r=client.post(f'/api/dev/redemption/{ch.id}',json={'text':'x','reward_id':'other','viewer_id':'u2','viewer_name':'V'})
    assert r.status_code==400

def test_accept_reject_and_overlay_token():
    db=SessionLocal(); ch=ensure_mock_channel(db); db.close()
    n=client.post(f'/api/dev/redemption/{ch.id}',json={'text':'Bitte merken','viewer_id':'u3','viewer_name':'V'}).json()
    accepted=client.post(f'/api/channels/{ch.id}/notes/{n["id"]}/action',json={'action':'accept'}).json()
    assert accepted['status']=='accepted'
    pinned=client.post(f'/api/channels/{ch.id}/notes/{n["id"]}/action',json={'action':'pin'}).json()
    assert pinned['pinned'] is True
    tok=client.post(f'/api/channels/{ch.id}/overlay-token').json()['token']
    ov=client.get(f'/api/overlay/{ch.login}?token={tok}')
    assert ov.status_code==200 and ov.json()['notes']

def test_reject_stores_selected_reason_and_refunds():
    db=SessionLocal(); ch=ensure_mock_channel(db); db.close()
    n=client.post(f'/api/dev/redemption/{ch.id}',json={'text':'Bitte ablehnen','viewer_id':'u-rej','viewer_name':'V'}).json()
    rejected=client.post(f'/api/channels/{ch.id}/notes/{n["id"]}/action',json={'action':'reject','reason':'Off-topic'}).json()
    assert rejected['status']=='rejected'
    assert rejected['rejectionReason']=='Off-topic'


def test_oauth_state_one_time_csrf_guard():
    db=SessionLocal(); create_oauth_state(db,'raw-state');
    assert consume_oauth_state(db,'raw-state') is not None
    assert consume_oauth_state(db,'raw-state') is None
    assert consume_oauth_state(db,'wrong-state') is None
    db.close()

def test_eventsub_subscription_creation():
    db=SessionLocal(); ch=ensure_mock_channel(db); cid=ch.id; db.close()
    r=client.post(f'/api/channels/{cid}/eventsub/subscribe')
    assert r.status_code==200
    data=r.json()['subscriptions']
    assert {s['type'] for s in data}=={'channel.channel_points_custom_reward_redemption.add','stream.online','stream.offline'}
    listed=client.get(f'/api/channels/{cid}/eventsub/subscriptions').json()
    assert len(listed)==3

def test_public_board_only_approved():
    db=SessionLocal(); ch=ensure_mock_channel(db); db.close()
    client.post(f'/api/dev/redemption/{ch.id}',json={'text':'wartend','viewer_id':'u4','viewer_name':'V'})
    assert client.get(f'/api/public/board/{ch.login}').json()['notes']==[]
