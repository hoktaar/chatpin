export type Note={id:string;viewerDisplayName:string;originalText:string;displayText:string;category:string;status:string;pinned:boolean;carryToNextStream:boolean;streamerResponse?:string;rejectionReason?:string;streamOffsetSeconds?:number;streamTimestampLabel?:string;vodUrl?:string;createdAt:string};
export type Channel={id:string;login:string;displayName:string;profileImageUrl?:string};
export type Me={authenticated:boolean;user?:{id:string;login:string;displayName:string;profileImageUrl?:string}|null;channels:Channel[]};
export type Dashboard={channel:Channel;currentStream:any;settings:any;reward:any;notes:Note[]};
export type Moderator={id:string;role:string;user:{id:string;login:string;displayName:string;profileImageUrl?:string}|null;createdAt:string};
async function req<T>(url:string, init?:RequestInit):Promise<T>{const r=await fetch(url,{headers:{'Content-Type':'application/json',...(init?.headers||{})},...init}); if(!r.ok) throw new Error(await r.text()); return r.json()}
export const api={
  connect:()=>req<{channel:Channel}>('/api/dev/connect',{method:'POST'}),
  me:()=>req<Me>('/api/me'),
  dashboard:(id:string)=>req<Dashboard>(`/api/channels/${id}/dashboard`),
  action:(cid:string,nid:string,body:any)=>req<Note>(`/api/channels/${cid}/notes/${nid}/action`,{method:'POST',body:JSON.stringify(body)}),
  mockRedemption:(cid:string,text:string)=>req<Note>(`/api/dev/redemption/${cid}`,{method:'POST',body:JSON.stringify({text})}),
  createReward:(cid:string)=>req(`/api/channels/${cid}/reward`,{method:'POST'}),
  overlayToken:(cid:string)=>req<{token:string;url:string}>(`/api/channels/${cid}/overlay-token`,{method:'POST'}),
  board:(login:string)=>req<{channel:Channel;currentStream:any;notes:Note[]}>(`/api/public/board/${login}`),
  overlay:(login:string,token:string)=>req<{channel:Channel;notes:Note[]}>(`/api/overlay/${login}?token=${encodeURIComponent(token)}`),
  saveSettings:(cid:string,settings:any)=>req(`/api/channels/${cid}/settings`,{method:'PUT',body:JSON.stringify(settings)}),
  subscribeEventSub:(cid:string)=>req<{ok:boolean;subscriptions:any[]}>(`/api/channels/${cid}/eventsub/subscribe`,{method:'POST'}),
  moderators:(cid:string)=>req<Moderator[]>(`/api/channels/${cid}/moderators`),
  addModerator:(cid:string,login:string)=>req<Moderator>(`/api/channels/${cid}/moderators`,{method:'POST',body:JSON.stringify({login})}),
  importTwitchModerators:(cid:string)=>req<{ok:boolean;count:number;logins:string[]}>(`/api/channels/${cid}/moderators/import-twitch`,{method:'POST'}),
  removeModerator:(cid:string,id:string)=>req<{ok:boolean}>(`/api/channels/${cid}/moderators/${id}`,{method:'DELETE'}),
  logout:()=>req<{ok:boolean}>('/api/auth/logout',{method:'POST'})
};
