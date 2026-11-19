#!/usr/bin/env node
// Local screening room. Only the two named episode masters can be streamed.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const ROOT=fileURLToPath(new URL('../videos/',import.meta.url));
const EP={
  '02':{slug:'02-point-roberts',title:'My bus got stuck in Canada.',place:'Point Roberts, Washington',short:'Point Roberts',names:['The late slip','Where’s school?','Duck shortcut','The ruler','Morning bus','Last bell','Show your work','The short version']},
  '01':{slug:'01-michigan-wisconsin-roof',title:'Why Michigan owns Wisconsin’s roof',place:'The Upper Peninsula',short:'Michigan',names:[]}
};
const css=`
:root{color-scheme:dark;--bg:#101111;--text:#f7f5ee;--muted:#b6b8b1;--focus:#efcb77}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.45 system-ui,sans-serif}
a,button,summary{color:inherit}a:focus-visible,button:focus-visible,summary:focus-visible{outline:2px solid var(--focus);outline-offset:4px}header{display:flex;align-items:center;justify-content:space-between;gap:12px;max-width:880px;margin:auto;padding:12px 18px;color:var(--muted)}header strong{font-size:.9rem;color:var(--text)}nav{display:flex;gap:14px}nav a{font-size:.83rem;text-underline-offset:4px;text-decoration:none}nav a[aria-current]{color:var(--text);text-decoration:underline}
main{width:min(100%,max(240px,calc((100svh - 126px)*.5625)),458px);margin:0 auto 20px}.screen{position:relative;width:100%;aspect-ratio:9/16;overflow:hidden;background:#080909}video{display:block;width:100%;height:100%}.waiting{padding:24px;text-align:center;color:var(--muted)}.info{padding:9px 4px}h1{font-size:1rem;margin:0}.meta{margin:2px 0;color:var(--muted);font-size:.8rem}details{margin-top:7px;color:var(--muted)}summary{cursor:pointer;font-size:.82rem}.actions,.cues{display:flex;flex-wrap:wrap;gap:7px;align-items:center;margin:9px 0}.actions a,button{background:#202222;border:1px solid #454846;border-radius:5px;padding:5px 9px;text-decoration:none;cursor:pointer;font:inherit;font-size:.8rem;color:var(--text)}.cues small{color:var(--muted)}
.overlay{pointer-events:none;position:absolute;inset:0;color:white;text-shadow:0 1px 4px #000}.overlay[hidden]{display:none}.rail{position:absolute;right:5%;bottom:22%;display:grid;gap:16px;text-align:center;font-size:1.25rem}.handle{position:absolute;left:5%;bottom:12%;font-size:.79rem;font-weight:700}
@media(max-width:520px){header{padding:9px 13px}main{width:min(100%,max(240px,calc((100svh - 85px)*.5625)))}.info{padding:8px}}
`;
const clock=t=>`${Math.floor(t/60)}:${String(Math.floor(t%60)).padStart(2,'0')}`;
function page(id,ep){
  const base=path.join(ROOT,ep.slug),ready=fs.existsSync(path.join(base,'final_short.mp4'));
  const timelineFile=path.join(base,'timeline.json');
  const tl=fs.existsSync(timelineFile)?JSON.parse(fs.readFileSync(timelineFile,'utf8')):null;
  const seconds=tl?.frames?tl.frames/tl.fps:tl?.duration;
  const nav=Object.keys(EP).sort().reverse().map(n=>`<a href="/?ep=${n}" ${n===id?'aria-current="page"':''}>${EP[n].short}</a>`).join('');
  const video=`/video.mp4?ep=${id}`;
  const cues=(tl?.scenes||[]).map((s,i)=>`<button type="button" data-time="${s.start}"><small>${clock(s.start)}</small> ${ep.names[i]}</button>`).join('');
  const poster=id==='02'&&fs.existsSync(path.join(base,'poster.jpg'))?` poster="/poster.jpg?ep=${id}"`:'';
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">${ready?'':'<meta http-equiv="refresh" content="12">'}<title>${ep.short} · Odd State Out</title><style>${css}</style></head><body>
<header><strong>@oddstateout</strong><nav aria-label="Episodes">${nav}</nav></header><main><div class="screen">${ready?`<video id="vid" src="${video}" aria-label="${ep.short} Short" controls loop playsinline preload="metadata"${poster}></video><div class="overlay" id="overlay" hidden aria-hidden="true"><div class="rail"><span>♡</span><span>▢</span><span>↗</span></div><div class="handle">@oddstateout<br>${ep.title}</div></div>`:'<div class="waiting">Waiting for the verified master…</div>'}</div>
<section class="info"><h1>${ep.title}</h1><p class="meta">${ep.place}${Number.isFinite(seconds)?' · '+seconds.toFixed(1)+' s':''} · loops with sound</p>
${ready?`<details><summary>Download &amp; review</summary><div class="actions"><a href="${video}&amp;download=1" download="${ep.slug}.mp4">Download MP4</a><a href="/audio.mp3?ep=${id}&amp;download=1" download="${ep.slug}-audio.mp3">Master audio</a><button id="toggle" aria-pressed="false" type="button">Show Shorts overlay</button></div><div class="cues">${cues}</div></details>`:''}</section></main>
<script>const v=document.querySelector('video'),o=document.querySelector('#overlay'),b=document.querySelector('#toggle');if(b)b.onclick=()=>{o.hidden=!o.hidden;b.setAttribute('aria-pressed',String(!o.hidden));b.textContent=(o.hidden?'Show':'Hide')+' Shorts overlay'};document.querySelectorAll('[data-time]').forEach(k=>k.onclick=()=>{v.currentTime=Number(k.dataset.time);v.play().catch(()=>{})})</script></body></html>`;
}
function stream(req,res,file,mime,filename){
  let stat;try{stat=fs.statSync(file);}catch{return res.writeHead(404).end('Master or poster not available');}
  const size=stat.size,headers={'Content-Type':mime,'Accept-Ranges':'bytes','Cache-Control':'no-cache'};
  if(filename)headers['Content-Disposition']=`attachment; filename="${filename}"`;
  let start=0,end=size-1,status=200;
  if(req.headers.range){
    const m=/^bytes=(\d*)-(\d*)$/.exec(req.headers.range);
    if(!m||(!m[1]&&!m[2]))return res.writeHead(416,{'Content-Range':`bytes */${size}`}).end();
    start=m[1]?Number(m[1]):Math.max(0,size-Number(m[2]));
    if(m[1]&&m[2])end=Math.min(Number(m[2]),size-1);
    if(!Number.isSafeInteger(start)||start>=size||start>end)return res.writeHead(416,{'Content-Range':`bytes */${size}`}).end();
    status=206;headers['Content-Range']=`bytes ${start}-${end}/${size}`;
  }
  res.writeHead(status,{...headers,'Content-Length':end-start+1});
  if(req.method==='HEAD')return res.end();
  const source=fs.createReadStream(file,{start,end});source.on('error',()=>res.destroy());res.on('close',()=>source.destroy());source.pipe(res);
}
const server=http.createServer((req,res)=>{
  if(req.method!=='GET'&&req.method!=='HEAD')return res.writeHead(405,{Allow:'GET, HEAD'}).end();
  const url=new URL(req.url||'/','http://preview.invalid'),id=url.searchParams.get('ep')||'02',ep=Object.hasOwn(EP,id)?EP[id]:null;
  if(!ep)return res.writeHead(404).end('Unknown episode');
  if(url.pathname==='/video.mp4')return stream(req,res,path.join(ROOT,ep.slug,'final_short.mp4'),'video/mp4',url.searchParams.get('download')==='1'?ep.slug+'.mp4':null);
  if(url.pathname==='/audio.mp3')return stream(req,res,path.join(ROOT,ep.slug,'audio_final.mp3'),'audio/mpeg',url.searchParams.get('download')==='1'?ep.slug+'-audio.mp3':null);
  if(url.pathname==='/poster.jpg'&&id==='02')return stream(req,res,path.join(ROOT,ep.slug,'poster.jpg'),'image/jpeg');
  if(url.pathname!=='/')return res.writeHead(404).end('Not found');
  res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'});res.end(req.method==='HEAD'?undefined:page(id,ep));
});
server.listen(Number(process.env.PORT??3000),'0.0.0.0',()=>console.log(`Odd State Out screening room on 0.0.0.0:${server.address().port}`));
