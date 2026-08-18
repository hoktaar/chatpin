from pathlib import Path
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.config import settings
from app.db.session import Base, engine
from app.db import models  # noqa
from app.api.routes import router
from app.services.chat_commands import run_twitch_chat_listener

Base.metadata.create_all(bind=engine)

app=FastAPI(title='ChatPin', version='0.1.0')
app.add_middleware(CORSMiddleware, allow_origins=['*'] if settings.cors_origins=='*' else [x.strip() for x in settings.cors_origins.split(',')], allow_credentials=True, allow_methods=['*'], allow_headers=['*'])
app.include_router(router)

@app.on_event('startup')
async def start_chat_commands():
    app.state.chatpin_irc_task = asyncio.create_task(run_twitch_chat_listener())

@app.on_event('shutdown')
async def stop_chat_commands():
    task = getattr(app.state, 'chatpin_irc_task', None)
    if task:
        task.cancel()

@app.get('/health')
def health():
    return {'ok':True,'app':'ChatPin'}

frontend=Path('/app/frontend/dist')
if frontend.exists():
    app.mount('/assets', StaticFiles(directory=str(frontend/'assets')), name='assets')
    if (frontend/'brand').exists():
        app.mount('/brand', StaticFiles(directory=str(frontend/'brand')), name='brand')

@app.get('/site.webmanifest')
def manifest():
    path=frontend/'site.webmanifest'
    if path.exists(): return FileResponse(path, media_type='application/manifest+json')
    return {'name':'ChatPin'}

@app.get('/{path:path}')
def spa(path:str):
    index=frontend/'index.html'
    if index.exists(): return FileResponse(index)
    return {'app':'ChatPin','frontend':'not built'}
