#!/usr/bin/env node
// Local screening room. Only the two named episode masters can be streamed.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const ROOT=fileURLToPath(new URL('../videos/',import.meta.url));
const EP={
  '02':{slug:'02-point-roberts',title:'Four crossings. One school day.',place:'Point Roberts, Washington',deck:'Home in Washington. High school in Washington. Watch where the bus has to go in between.',short:'Point Roberts',names:['School run','The location','1846','Morning bus','Return trip','The ditch','Getaway','The loop']},
  '01':{slug:'01-michigan-wisconsin-roof',title:'Why Michigan owns Wisconsin’s roof',place:'The Upper Peninsula',deck:'The Toledo War and the border settlement that redrew Michigan. The original channel benchmark.',short:'Michigan',names:[]}
};
const css=`
:root{color-scheme:dark;--bg:#0a171c;--card:#12282d;--paper:#faf2dc;--gold:#ffcb4c;--quiet:#a9c2bd;--line:#335052}*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--paper);font:16px/1.45 system-ui,sans-serif}a{color:inherit}header,main{max-width:1080px;margin:auto}
header{padding:19px clamp(20px,5vw,56px);display:flex;align-items:center;justify-content:space-between;gap:14px;border-bottom:1px solid var(--line)}.brand{font-weight:850;letter-spacing:.055em}.mark{color:var(--gold);margin-right:.5em}nav{display:flex;gap:6px;font-size:.84rem}nav a{padding:6px 11px;text-decoration:none;border:1px solid var(--line);border-radius:30px}nav a[aria-current]{color:var(--ink);background:var(--paper);color:var(--bg);border-color:transparent}
main{padding:clamp(24px,5vh,56px) clamp(20px,5vw,56px);display:grid;grid-template-columns:minmax(0,1fr) auto;gap:clamp(20px,6vw,84px);align-items:center}.kicker{font:700 .79rem/1.5 ui-monospace,monospace;letter-spacing:.13em;text-transform:uppercase;color:var(--gold)}h1{font-size:clamp(2.25rem,4.5vw,4.2rem);line-height:1;letter-spacing:-.055em;margin:.3em 0}h2{font-size:1rem;margin:1.3em 0 .6em}.deck{max-width:34em;color:var(--quiet);margin:.8em 0 1.2em}.spec{font: .86rem/1.5 ui-monospace,monospace;color:var(--quiet)}.actions,.cues{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}button,.btn{border:1px solid var(--line);border-radius:7px;background:var(--card);color:var(--paper);padding:9px 13px;cursor:pointer;font:inherit;text-decoration:none}button:focus-visible,a:focus-visible{outline:3px solid var(--gold);outline-offset:3px}.btn.primary{background:var(--gold);border-color:transparent;color:var(--bg);font-weight:750}.cues{max-width:440px}.cues button{font-size:.83rem;padding:6px 9px}.cues small{color:var(--quiet);font: .74rem ui-monospace,monospace}.screen{position:relative;width:min(345px,calc((100svh - 130px)*.5625));min-width:230px;aspect-ratio:9/16;border-radius:14px;overflow:hidden;box-shadow:0 0 0 1px var(--line),0 18px 50px #0008;background:#050c0e}video{width:100%;height:100%;display:block}.waiting{padding:32px;display:grid;align-content:center;height:100%;color:var(--quiet)}.waiting strong{color:var(--paper)}
.overlay{pointer-events:none;position:absolute;inset:0;color:white;text-shadow:0 1px 4px #000}.overlay[hidden]{display:none}.rail{position:absolute;right:5%;bottom:22%;display:grid;gap:16px;text-align:center;font-size:1.25rem}.handle{position:absolute;left:5%;bottom:12%;font-size:.79rem;font-weight:700}.help{color:var(--quiet);font-size:.82rem}
@media(max-width:680px){header{padding:12px 16px}.brand{font-size:.86rem}nav a{padding:4px 8px}main{display:flex;flex-direction:column-reverse;align-items:center;gap:24px;padding:18px 18px 32px}.screen{width:min(82vw,calc((100svh - 112px)*.5625),345px)}article{width:min(100%,440px)}h1{font-size:2.25rem}.deck{margin-bottom:.6em}}
`;
const clock=t=>`${Math.floor(t/60)}:${String(Math.floor(t%60)).padStart(2,'0')}`;
function page(id,ep){
  const base=path.join(ROOT,ep.slug),ready=fs.existsSync(path.join(base,'final_short.mp4'));
  const tl=id==='02'&&fs.existsSync(path.join(base,'timeline.json'))?JSON.parse(fs.readFileSync(path.join(base,'timeline.json'),'utf8')):null;
  const nav=Object.keys(EP).sort().reverse().map(n=>`<a href="/?ep=${n}" ${n===id?'aria-current="page"':''}>#${n} ${EP[n].short}</a>`).join('');
  const video=`/video.mp4?ep=${id}`;
  const cues=ready&&tl?`<h2>Jump to a beat</h2><div class="cues">${tl.scenes.map((s,i)=>`<button type="button" data-time="${s.start}"><small>${clock(s.start)}</small> ${ep.names[i]}</button>`).join('')}</div>`:'';
  const poster=id==='02'&&fs.existsSync(path.join(base,'poster.jpg'))?` poster="/poster.jpg?ep=${id}"`:'';
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">${ready?'':'<meta http-equiv="refresh" content="12">'}<title>${ep.short} · Odd State Out screening room</title><style>${css}</style></head>
<body><header><span class="brand"><span class="mark">◩</span>ODD STATE OUT</span><nav aria-label="Episodes">${nav}</nav></header><main><article>
<div class="kicker">Screening room &nbsp; / &nbsp; Border file ${id}</div><h1>${ep.title}</h1><strong>${ep.place}</strong><p class="deck">${ep.deck}</p>
<div class="spec">1080 × 1920 &nbsp;·&nbsp; ${tl?(tl.frames/tl.fps).toFixed(1):'54.6'} s &nbsp;·&nbsp; loop playback</div>
${ready?`<div class="actions"><a class="btn primary" href="${video}&amp;download=1" download="${ep.slug}.mp4">Download MP4</a><button id="toggle" aria-pressed="false" type="button">Show Shorts overlay</button></div><p class="help">Play with sound. The overlay is a guide only; it is not in the export.</p>`:'<p class="help">The master is not ready yet. This page checks for it automatically.</p>'}${cues}</article>
<div class="screen">${ready?`<video id="vid" src="${video}" aria-label="${ep.short} Short" controls loop playsinline preload="metadata"${poster}></video><div class="overlay" id="overlay" hidden aria-hidden="true"><div class="rail"><span>♡</span><span>▢</span><span>↗</span></div><div class="handle">@oddstateout<br>${ep.title}</div></div>`:'<div class="waiting"><strong>Awaiting the master</strong><br>Video appears here after verification.</div>'}</div></main>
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
  if(url.pathname==='/poster.jpg'&&id==='02')return stream(req,res,path.join(ROOT,ep.slug,'poster.jpg'),'image/jpeg');
  if(url.pathname!=='/')return res.writeHead(404).end('Not found');
  res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'});res.end(req.method==='HEAD'?undefined:page(id,ep));
});
server.listen(Number(process.env.PORT??3000),'0.0.0.0',()=>console.log(`Odd State Out screening room on 0.0.0.0:${server.address().port}`));
