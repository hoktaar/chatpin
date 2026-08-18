import React,{useEffect,useMemo,useState}from'react';
import{createRoot}from'react-dom/client';
import'./styles/app.css';
import{api,Dashboard,Note,Channel,Me,Moderator}from'./api/client';

const tabs=[
  {id:'Eingang',icon:'inbox',hint:'Neue Notizen prüfen'},
  {id:'Pinnwand',icon:'board',hint:'Freigegeben'},
  {id:'Angepinnt',icon:'pin',hint:'Overlay-Fokus'},
  {id:'Erledigt',icon:'done',hint:'Abgeschlossen'},
  {id:'Nächster Stream',icon:'next',hint:'Mitnehmen'},
  {id:'Archiv',icon:'archive',hint:'Abgelehnt & archiviert'},
  {id:'Einstellungen',icon:'tune',hint:'Regeln & Twitch'},
  {id:'Systemstatus',icon:'pulse',hint:'Verbindungen'}
];
const rejectionReasons=['Spam oder Wiederholung','Unpassender Inhalt','Off-topic','Link nicht freigegeben','Zu viele Spoiler','Nicht verständlich','Schon erledigt','Sonstiges'];
const categories=['Hinweis','Erinnerung','Spieltipp','Fehler oder Bug','Frage','Running Gag','Link oder Quelle','Vorschlag','Sonstiges'];

function Glyph({name}:{name:string}){return <span className={`glyph glyph-${name}`} aria-hidden="true"/>}
function Count({label,value}:{label:string;value:number|string}){return <div className="counter"><small>{label}</small><b>{value}</b></div>}

function NoteCard({n,cid,onChanged}:{n:Note;cid:string;onChanged:(n:Note)=>void}){
  const[rejectOpen,setRejectOpen]=useState(false),[editOpen,setEditOpen]=useState(false),[replyOpen,setReplyOpen]=useState(false);
  const[reason,setReason]=useState(rejectionReasons[0]),[customReason,setCustomReason]=useState(''),[editText,setEditText]=useState(n.displayText),[editCategory,setEditCategory]=useState(n.category),[reply,setReply]=useState(n.streamerResponse||'');
  const act=async(action:string,extra:any={})=>onChanged(await api.action(cid,n.id,{action,...extra}));
  const rejectReason=reason==='Sonstiges'?customReason.trim():reason;
  return <article className={`ticket ${n.pinned?'isPinned':''} status-${n.status}`}>
    <header className="ticketHead"><div><span className="viewer">{n.viewerDisplayName}</span><p>{n.streamTimestampLabel||'ohne Stream-Zeit'}</p></div><div className="badges"><span>{n.status}</span><span>{n.category}</span>{n.pinned&&<span>pinned</span>}</div></header>
    <p className="ticketText">{n.displayText}</p>
    {n.rejectionReason&&<p className="ticketInfo"><b>Ablehnung:</b> {n.rejectionReason}</p>}
    {n.streamerResponse&&<p className="ticketInfo"><b>Antwort:</b> {n.streamerResponse}</p>}
    <div className="ticketActions">
      {n.status==='waiting'&&<><button className="good" onClick={()=>act('accept')}>Freigeben</button><button className="danger" onClick={()=>setRejectOpen(v=>!v)}>Ablehnen</button></>}
      {!n.pinned&&<button className="warn" onClick={()=>act('pin')}>Anpinnen</button>}
      {n.pinned&&<button className="secondary" onClick={()=>act('unpin')}>Lösen</button>}
      <button className="secondary" onClick={()=>act('done')}>Erledigt</button>
      <button className="secondary" onClick={()=>setEditOpen(v=>!v)}>Bearbeiten</button>
      <button className="secondary" onClick={()=>setReplyOpen(v=>!v)}>Antwort</button>
      <button className="secondary" onClick={()=>act('update',{carry_to_next_stream:!n.carryToNextStream})}>{n.carryToNextStream?'Nicht mitnehmen':'Nächster Stream'}</button>
    </div>
    {rejectOpen&&<div className="inlinePanel"><label>Ablehnungsgrund<select value={reason} onChange={e=>setReason(e.target.value)}>{rejectionReasons.map(r=><option key={r}>{r}</option>)}</select></label>{reason==='Sonstiges'&&<label>Individueller Grund<textarea value={customReason} onChange={e=>setCustomReason(e.target.value)}/></label>}<div className="formActions"><button className="danger" disabled={!rejectReason} onClick={()=>act('reject',{reason:rejectReason}).then(()=>setRejectOpen(false))}>Ablehnen</button><button className="secondary" onClick={()=>setRejectOpen(false)}>Abbrechen</button></div></div>}
    {editOpen&&<div className="inlinePanel"><label>Kategorie<select value={editCategory} onChange={e=>setEditCategory(e.target.value)}>{categories.map(c=><option key={c}>{c}</option>)}</select></label><label>Anzeigetext<textarea value={editText} onChange={e=>setEditText(e.target.value)}/></label><div className="formActions"><button onClick={()=>act('update',{display_text:editText,category:editCategory}).then(()=>setEditOpen(false))}>Speichern</button><button className="secondary" onClick={()=>setEditOpen(false)}>Abbrechen</button></div></div>}
    {replyOpen&&<div className="inlinePanel"><label>Streamer-Antwort<textarea value={reply} onChange={e=>setReply(e.target.value)} placeholder="Antwort sichtbar auf der Pinnwand"/></label><div className="formActions"><button onClick={()=>act('update',{streamer_response:reply}).then(()=>setReplyOpen(false))}>Antwort speichern</button><button className="secondary" onClick={()=>setReplyOpen(false)}>Abbrechen</button></div></div>}
  </article>
}

function Landing(){return <main className="landing"><section className="landingHero"><div className="loaderMark">CP</div><p className="eyebrow">Twitch Pinnwand für Streams</p><h1>Notizen aus deinem Chat. Moderiert wie ein Regiepult.</h1><p>Zuschauer schicken Pins per <code>!pin text</code> oder Channel-Points. Du entscheidest, was auf Pinnwand und OBS-Overlay landet.</p><div className="landingActions"><a className="button twitch" href="/api/auth/twitch/login">Mit Twitch verbinden</a><a className="button secondary" href="/board/hoktaar" target="_blank">Beispiel-Pinnwand ansehen</a></div></section><section className="landingSteps"><div><b>1</b><h2>Twitch verbinden</h2><p>Jeder Streamer loggt sich mit seinem eigenen Twitch-Account ein.</p></div><div><b>2</b><h2>Eingang wählen</h2><p>Aktiviere <code>!pin</code> oder Channel-Points, Links und Auto-Freigabe pro Kanal.</p></div><div><b>3</b><h2>OBS einbinden</h2><p>Overlay-Link kopieren, Browser Source anlegen, live moderieren.</p></div></section></main>}
function ChannelPicker({me,onPick,onLogout}:{me:Me;onPick:(c:Channel)=>void;onLogout:()=>void}){return <main className="landing"><section className="landingHero"><p className="eyebrow">Willkommen {me.user?.displayName||me.user?.login}</p><h1>Welchen Kanal möchtest du verwalten?</h1><p>Du siehst hier nur Twitch-Kanäle, für die dein Account in ChatPin berechtigt ist.</p><div className="channelGrid">{me.channels.map(c=><button key={c.id} onClick={()=>onPick(c)}><span>{c.displayName}</span><small>@{c.login}</small></button>)}</div><button className="secondary" onClick={onLogout}>Abmelden</button></section></main>}

function DashboardPage(){
  const[chan,setChan]=useState<Channel|null>(null),[data,setData]=useState<Dashboard|null>(null),[tab,setTab]=useState('Eingang'),[mock,setMock]=useState(''),[overlay,setOverlay]=useState(''),[notice,setNotice]=useState(''),[me,setMe]=useState<Me|null>(null),[loading,setLoading]=useState(true);
  const upsertNote=(note:Note)=>setData(d=>d?{...d,notes:[note,...d.notes.filter(n=>n.id!==note.id)]}:d);
  async function load(channelOverride?:Channel){setLoading(true);const m=await api.me();setMe(m);if(!m.authenticated){setChan(null);setData(null);setLoading(false);return}let c=channelOverride||chan||m.channels[0];if(!c){setLoading(false);return}setChan(c);setData(await api.dashboard(c.id));setLoading(false)}
  async function logout(){await api.logout();setMe(null);setChan(null);setData(null)}
  useEffect(()=>{load().catch(e=>{setNotice(String(e));setLoading(false)})},[]);
  useEffect(()=>{if(!chan)return;const ws=new WebSocket(`${location.protocol==='https:'?'wss':'ws'}://${location.host}/ws/dashboard/${chan.id}`);ws.onmessage=e=>{const msg=JSON.parse(e.data);if(msg.note)upsertNote(msg.note)};return()=>ws.close()},[chan?.id]);
  const notes=data?.notes||[];
  const filtered=useMemo(()=>notes.filter(n=>tab==='Eingang'?n.status==='waiting':tab==='Pinnwand'?['accepted','pinned'].includes(n.status):tab==='Angepinnt'?n.pinned:tab==='Erledigt'?n.status==='done':tab==='Nächster Stream'?n.carryToNextStream:tab==='Archiv'?['archived','rejected'].includes(n.status):true),[notes,tab]);
  function replaceNote(n:Note){setData(d=>d?{...d,notes:d.notes.map(x=>x.id===n.id?n:x)}:d)}
  if(loading)return <main className="loading"><div className="loaderMark">CP</div><h1>ChatPin fährt das Kontrollpult hoch…</h1></main>;
  if(!me?.authenticated)return <Landing/>;
  if(me.authenticated&&!chan&&!data)return <ChannelPicker me={me} onPick={(c)=>load(c)} onLogout={logout}/>;
  if(!data||!chan)return <ChannelPicker me={me} onPick={(c)=>load(c)} onLogout={logout}/>;
  return <div className="appFrame">
    <header className="mast"><div className="mark"><img src="/brand/chatpin-logo-primary.png?v=3" alt="ChatPin"/><div><span>ChatPin</span><strong>{data.channel.displayName}</strong></div></div><div className="mastStatus"><span className={data.settings?.chatCommandEnabled?'liveDot on':'liveDot'} />{data.settings?.chatCommandEnabled?'!pin aktiv':'!pin aus'}</div><div className="mastActions">{me.channels.length>1&&<button className="secondary" onClick={()=>{setChan(null);setData(null)}}>Kanal wechseln</button>}<a className="button twitch" href="/api/auth/twitch/login">Twitch verbinden</a><button className="secondary" onClick={()=>load()}>Aktualisieren</button><button className="secondary" onClick={logout}>Abmelden</button></div></header>
    <main className="desk"><aside className="rail"><div className="railTitle">Moderation</div>{tabs.map(t=><button key={t.id} className={tab===t.id?'active':''} onClick={()=>setTab(t.id)}><Glyph name={t.icon}/><span>{t.id}<small>{t.hint}</small></span></button>)}<a className="publicLink" href={`/board/${chan.login}`} target="_blank">Öffentliche Pinnwand ↗</a></aside>
      <section className="workspace"><div className="commandStrip"><div><p>Live Desk</p><h1>{tab}</h1></div><div className="counters"><Count label="Wartend" value={notes.filter(n=>n.status==='waiting').length}/><Count label="Freigegeben" value={notes.filter(n=>['accepted','pinned'].includes(n.status)).length}/><Count label="Pins" value={notes.filter(n=>n.pinned).length}/></div></div>{notice&&<div className="notice">{notice}</div>}
        {tab==='Einstellungen'?<Settings data={data} cid={chan.id} setData={setData} setOverlay={setOverlay} overlay={overlay} setNotice={setNotice}/>:tab==='Systemstatus'?<System data={data}/>:<><div className="testBar"><input value={mock} onChange={e=>setMock(e.target.value)} placeholder="Interner Test: Notiz simulieren"/><button onClick={async()=>{if(mock.trim()){const n=await api.mockRedemption(chan.id,mock);upsertNote(n);setMock('')}}}>Simulieren</button></div><div className="tickets">{filtered.length?filtered.map(n=><NoteCard key={n.id} n={n} cid={chan.id} onChanged={replaceNote}/>):<div className="emptyState"><b>Keine Karten in dieser Ansicht.</b><p>Alles ruhig — oder Filter wechseln.</p></div>}</div></>}
      </section></main>
  </div>
}

function Settings({data,cid,setData,setOverlay,overlay,setNotice}:{data:Dashboard;cid:string;setData:(d:Dashboard)=>void;setOverlay:(s:string)=>void;overlay:string;setNotice:(s:string)=>void}){
  const[s,setS]=useState(data.settings);
  const[mods,setMods]=useState<Moderator[]>([]),[modLogin,setModLogin]=useState('');
  const rewardReady=!!data.reward;
  const preset=s.overlayTheme?.preset||'pinboard';
  useEffect(()=>{api.moderators(cid).then(setMods).catch(()=>{})},[cid]);
  async function save(){const saved:any=await api.saveSettings(cid,{reward_title:s.rewardTitle,reward_cost:s.rewardCost,max_note_length:s.maxNoteLength,allow_links:s.allowLinks,auto_publish:s.autoPublish,chat_command_enabled:s.chatCommandEnabled,mod_free_pins_enabled:s.modFreePinsEnabled,overlay_theme:s.overlayTheme,overlay_display_seconds:s.overlayDisplaySeconds});setS(saved);setData({...data,settings:saved});setNotice('Einstellungen gespeichert.');}
  return <div className="settingsConsole">
    <header className="settingsHeader"><div><span className="eyebrow">Channel Control</span><h1>Einstellungen</h1><p>Alles, was Pins erzeugt, prüft und im Stream sichtbar macht — sauber nach Workflow sortiert.</p></div><button onClick={save}>Alles speichern</button></header>

    <section className="settingsLane laneInputs">
      <div className="laneHead"><span>01</span><div><h2>Eingänge</h2><p>Wer darf Pins einreichen?</p></div></div>
      <label className="controlSwitch"><input type="checkbox" checked={!!s.chatCommandEnabled} onChange={e=>setS({...s,chatCommandEnabled:e.target.checked})}/><span><b>Viewer-Command <code>!pin</code></b><small>Zuschauer dürfen Pins per Chat senden. Kategorien: <code>frage</code>, <code>bug</code>, <code>tipp</code>, <code>idee</code>, <code>gag</code>, <code>link</code>.</small></span></label>
      <label className="controlSwitch"><input type="checkbox" checked={s.modFreePinsEnabled!==false} onChange={e=>setS({...s,modFreePinsEnabled:e.target.checked})}/><span><b>Mods kostenlos erlauben</b><small>Mods und Broadcaster dürfen <code>!pin</code> nutzen, auch wenn Viewer-Command aus ist.</small></span></label>
      <label className="controlSwitch"><input type="checkbox" checked={!!s.autoPublish} onChange={e=>setS({...s,autoPublish:e.target.checked})}/><span><b>Auto-Veröffentlichung</b><small>Neue Pins sofort freigeben statt Eingang/Review.</small></span></label>
      <label className="controlSwitch"><input type="checkbox" checked={!!s.allowLinks} onChange={e=>setS({...s,allowLinks:e.target.checked})}/><span><b>Links erlauben</b><small>Link-Pins nicht gesondert blockieren/markieren.</small></span></label>
    </section>

    <section className="settingsLane laneReward">
      <div className="laneHead"><span>02</span><div><h2>Channel-Points Reward</h2><p>Twitch-Reward als bezahlter Pin-Eingang.</p></div><em className={rewardReady?'statusPill ok':'statusPill'}>{rewardReady?'Live':'Nicht erstellt'}</em></div>
      <div className="rewardPreview rewardPreviewWide"><div className="rewardIcon">★</div><div><small>Twitch Preview</small><b>{s.rewardTitle||'Notiz an ChatPin'}</b><p>{s.rewardCost||0} Punkte · max. {s.maxNoteLength||300} Zeichen</p></div></div>
      <div className="fieldGrid"><label><span>Reward Name</span><input value={s.rewardTitle||''} onChange={e=>setS({...s,rewardTitle:e.target.value})}/></label><label><span>Preis</span><input type="number" min="1" step="50" value={s.rewardCost||0} onChange={e=>setS({...s,rewardCost:+e.target.value})}/></label><label><span>Max. Zeichen</span><input type="number" min="40" max="1000" value={s.maxNoteLength||300} onChange={e=>setS({...s,maxNoteLength:+e.target.value})}/></label></div>
      <div className="inlineHint">Nicht-Affiliate? Kein Problem: <code>!pin</code> bleibt als kostenfreie Alternative.</div>
      <div className="buttonRow"><button onClick={save}>Reward-Daten speichern</button><button className="twitch" onClick={()=>api.createReward(cid).then(()=>setNotice('Twitch Reward wurde erstellt/aktualisiert.')).catch(()=>setNotice('Twitch Reward nicht möglich. Für Nicht-Affiliate-Kanäle nutze !pin.'))}>{rewardReady?'Bei Twitch aktualisieren':'Bei Twitch erstellen'}</button></div>
    </section>

    <section className="settingsLane laneOverlay">
      <div className="laneHead"><span>03</span><div><h2>OBS Overlay</h2><p>Look, Position und Timing deiner Stream-Pins.</p></div><em className="statusPill ok">Live Preview</em></div>
      <div className="overlayWorkbench"><div className={`designerStage stage-${preset}`}><div className="stageGrid"/><div className="stageSafe"><div className="stageCard" style={{background:s.overlayTheme?.background||'#ede3c8',color:s.overlayTheme?.text||'#1b1408',borderColor:s.overlayTheme?.accent||'#d9a441',fontSize:`${Math.max(16,Math.min(42,s.overlayTheme?.fontSize||28))}px`}}><h3 style={{color:s.overlayTheme?.accent||'#d9a441'}}><img className="pinMark" src="/brand/chatpin-mark.svg" alt=""/> Vorschlag · 00:34:02</h3><p>Dein Pin im Stream</p></div></div></div>
      <div className="overlayControls"><div className="presetGrid clean">{['pinboard','neon','minimal','terminal'].map(p=><button key={p} type="button" className={preset===p?'preset active':'preset'} onClick={()=>setS({...s,overlayTheme:{...(s.overlayTheme||{}),preset:p}})}><span className={`presetMini preset-${p}`}/><b>{p==='pinboard'?'Pinboard':p==='neon'?'Neon':p==='minimal'?'Minimal':'Terminal'}</b></button>)}</div><div className="swatchRow"><label><span>Akzent</span><input type="color" value={s.overlayTheme?.accent||'#d9a441'} onChange={e=>setS({...s,overlayTheme:{...(s.overlayTheme||{}),accent:e.target.value}})}/></label><label><span>Text</span><input type="color" value={s.overlayTheme?.text||'#1b1408'} onChange={e=>setS({...s,overlayTheme:{...(s.overlayTheme||{}),text:e.target.value}})}/></label><label><span>Fläche</span><input type="color" value={s.overlayTheme?.background||'#ede3c8'} onChange={e=>setS({...s,overlayTheme:{...(s.overlayTheme||{}),background:e.target.value}})}/></label></div><div className="fieldGrid two"><label><span>Schriftgröße</span><input type="range" min="18" max="72" value={s.overlayTheme?.fontSize||28} onChange={e=>setS({...s,overlayTheme:{...(s.overlayTheme||{}),fontSize:+e.target.value}})}/><small>{s.overlayTheme?.fontSize||28}px</small></label><label><span>Position</span><select value={s.overlayTheme?.position||'bottom-left'} onChange={e=>setS({...s,overlayTheme:{...(s.overlayTheme||{}),position:e.target.value}})}><option value="bottom-left">unten links</option><option value="bottom-right">unten rechts</option><option value="top-left">oben links</option><option value="top-right">oben rechts</option><option value="center">mittig</option></select></label><label><span>Anzeigezeit</span><input type="number" min="3" max="60" value={s.overlayDisplaySeconds||12} onChange={e=>setS({...s,overlayDisplaySeconds:+e.target.value})}/><small>Sekunden pro Pin</small></label></div></div></div>
    </section>

    <section className="settingsLane laneTeam">
      <div className="laneHead"><span>04</span><div><h2>Team & Moderation</h2><p>Wer darf Pins im Dashboard annehmen oder ablehnen?</p></div></div>
      <div className="modTools"><input value={modLogin} onChange={e=>setModLogin(e.target.value)} placeholder="Twitch-Login oder @name"/><button onClick={async()=>{if(!modLogin.trim())return;const m=await api.addModerator(cid,modLogin);setMods(xs=>[...xs.filter(x=>x.id!==m.id),m]);setModLogin('');setNotice('Moderator hinzugefügt.')}}>Mod hinzufügen</button><button className="secondary" onClick={async()=>{try{const r=await api.importTwitchModerators(cid);setMods(await api.moderators(cid));setNotice(`${r.count} Twitch-Mods importiert.`)}catch(e){setNotice('Twitch-Modliste braucht moderation:read. Bitte Twitch neu verbinden und erneut importieren.')}}}>Twitch-Modliste holen</button></div>
      <div className="modList">{mods.map(m=><div className="modRow" key={m.id}><div><b>{m.user?.displayName||m.user?.login||'Unbekannt'}</b><small>@{m.user?.login} · {m.role==='owner'?'Owner':'Moderator'}</small></div>{m.role!=='owner'&&<button className="secondary" onClick={async()=>{await api.removeModerator(cid,m.id);setMods(xs=>xs.filter(x=>x.id!==m.id));}}>Entfernen</button>}</div>)}</div>
      <div className="inlineHint">Mods müssen sich einmal mit Twitch einloggen. Danach erscheint dein Kanal automatisch in ihrer Channel-Auswahl.</div>
    </section>

    <aside className="settingsDock">
      <div className="dockCard"><span className="eyebrow">Status</span><h2>{data.channel.displayName}</h2><p>@{data.channel.login}</p><button onClick={save}>Alle Einstellungen speichern</button></div>
      <div className="dockCard"><h3>OBS & Verbindungen</h3><button className="secondary" onClick={async()=>{setOverlay((await api.overlayToken(cid)).url);setNotice('Overlay-Link wurde erzeugt.')}}>Overlay-Link erzeugen</button><button className="secondary" onClick={async()=>{const r=await api.subscribeEventSub(cid);setNotice(`EventSub verbunden: ${r.subscriptions.length} Subscriptions.`)}}>EventSub verbinden</button>{overlay&&<input className="copyField" readOnly value={overlay}/>}</div>
    </aside>
  </div>
}
function System({data}:{data:Dashboard}){return <div className="systemGrid"><div className="systemCard"><small>Reward</small><b>{data.reward?.title||'nicht erstellt'}</b><p>{data.reward?.cost||'-'} Punkte</p></div><div className="systemCard"><small>Stream</small><b>{data.currentStream?.status||'unbekannt'}</b><p>{data.currentStream?.title||'Kein Titel'}</p></div><div className="systemCard"><small>Chat Command</small><b>{data.settings?.chatCommandEnabled?'aktiv':'aus'}</b><p>!pin text</p></div></div>}
function BoardPage({login}:{login:string}){const[d,setD]=useState<any>();useEffect(()=>{api.board(login).then(setD)},[login]);useEffect(()=>{if(!d?.channel?.id)return;const ws=new WebSocket(`${location.protocol==='https:'?'wss':'ws'}://${location.host}/ws/board/${d.channel.id}`);ws.onmessage=()=>api.board(login).then(setD);return()=>ws.close()},[d?.channel?.id]);return <main className="board"><div className="boardHeader"><img src="/brand/chatpin-logo-dark.svg" alt="ChatPin"/><div><h1>{d?.channel?.displayName||login}</h1><p>{d?.currentStream?.title||'Aktuell offline oder keine öffentliche Pinnwand'}</p></div></div><div className="boardGrid">{(d?.notes||[]).map((n:Note)=><div className={'ticket '+(n.pinned?'isPinned':'')} key={n.id}><div className="badges"><span>{n.category}</span>{n.streamTimestampLabel&&<span>{n.streamTimestampLabel}</span>}</div><h2>{n.displayText}</h2>{n.streamerResponse&&<p>{n.streamerResponse}</p>}</div>)}</div></main>}
function OverlayPage({login,token}:{login:string;token:string}){const[d,setD]=useState<any>();useEffect(()=>{api.overlay(login,token).then(setD)},[login,token]);const n=d?.notes?.[0];const t=d?.settings?.overlayTheme||{};const pos=t.position||'bottom-left';const wrap:any={alignItems:pos.includes('top')?'flex-start':pos.includes('bottom')?'flex-end':'center',justifyContent:pos.includes('right')?'flex-end':pos.includes('left')?'flex-start':'center'};const card:any={background:t.background||'#ede3c8',color:t.text||'#1b1408',borderColor:t.accent||'#d9a441',fontSize:`${t.fontSize||28}px`};return <main className={`overlayBody overlay-${t.preset||'pinboard'}`} style={wrap}>{n&&<div className="overlayCard" style={card}><h2 style={{color:t.accent||'#d9a441'}}><img className="pinMark" src="/brand/chatpin-mark.svg" alt=""/> {n.category}{n.streamTimestampLabel?` · ${n.streamTimestampLabel}`:''}</h2><p>{n.displayText}</p></div>}</main>}
function App(){const path=location.pathname.split('/').filter(Boolean);if(path[0]==='board')return <BoardPage login={path[1]||'hoktaar'}/>;if(path[0]==='overlay')return <OverlayPage login={path[1]||'hoktaar'} token={new URLSearchParams(location.search).get('token')||''}/>;return <DashboardPage/>}
createRoot(document.getElementById('root')!).render(<App/>);
