// The edit is driven by the aligned VO cues. No browser, screenshotting, or static map plates.
import fs from 'node:fs';
import {C,D,S,W,H,dir,timeline,cues as q,f,clamp,mix,ramp,ease,smooth,rect,text,micro,stroke,circ,group,pill,bracket} from './layout.mjs';
import {camera,basemap,boundary,route,routeFraction,routeLabels,pin,northScale,pointOutline,HOME,SCHOOL,gate1,gate2,busIcon} from './map.mjs';

const jpeg=name=>'data:image/jpeg;base64,'+fs.readFileSync(dir+'assets/'+name+'.jpg').toString('base64');
const photos={treaty:jpeg('doc_treaty_1846'),ditch:jpeg('doc_border_ditch'),booth:jpeg('doc_border_booth')};
const defs=`<defs>
  <linearGradient id="nightTop" x2="0" y2="1"><stop stop-color="#09171c"/><stop offset=".6" stop-color="#0a1b20" stop-opacity=".94"/><stop offset="1" stop-color="#0a1b20" stop-opacity="0"/></linearGradient>
  <linearGradient id="nightFoot" x2="0" y2="1"><stop stop-color="#0a191e" stop-opacity="0"/><stop offset=".30" stop-color="#0a191e" stop-opacity=".96"/><stop offset="1" stop-color="#09171c"/></linearGradient>
  <linearGradient id="dayTop" x2="0" y2="1"><stop stop-color="#f2e9d4"/><stop offset=".64" stop-color="#f2e9d4" stop-opacity=".95"/><stop offset="1" stop-color="#f2e9d4" stop-opacity="0"/></linearGradient>
  <linearGradient id="dayFoot" x2="0" y2="1"><stop stop-color="#f0e7cf" stop-opacity="0"/><stop offset=".30" stop-color="#f0e7cf" stop-opacity=".97"/><stop offset="1" stop-color="#eee4ce"/></linearGradient>
  <pattern id="screen" width="11" height="11" patternUnits="userSpaceOnUse"><circle cx="2" cy="3" r=".9" fill="#081715" opacity=".26"/><circle cx="8" cy="9" r=".7" fill="#d9e7cb" opacity=".17"/></pattern>
  <pattern id="ruling" width="45" height="45" patternUnits="userSpaceOnUse"><path d="M0 45V0h45" fill="none" stroke="#697976" stroke-width="1" opacity=".17"/></pattern>
  <pattern id="ticketLines" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M0 0l7 7" stroke="#8e8158" opacity=".2"/></pattern>
</defs>`;
const chapters={hook:'01   /   THE SCHOOL RUN',point:'02   /   THE LOCATION',line:'03   /   THE PAPER TRAIL',bus:'04   /   THE MORNING BUS',return:'05   /   THE RETURN TRIP',ditch:'06   /   AT GROUND LEVEL',booth:'07   /   THOUGHT EXPERIMENT',loop:'08   /   TOMORROW MORNING'};
const lines={homeWA:['These kids live','in Washington.'],area:['Five square miles','of America'],tip:['hanging off a','Canadian peninsula,'],vancouver:['just south of Vancouver.'],parallel:['picked the 49th parallel.'],north:['North into','British Columbia.'],period:['and that’s just to','get to first period.'],total:['that’s about','1,400 crossings.'],boundary:['parts of that','international border'],ditch:['look like a drainage ditch.'],imagine:['Imagine being the','getaway driver here.'],tomorrow:['And who’s back in','that line tomorrow?']};

function brand(light) {
  const fg=light?C.ink:C.white, fine=light?'#877960':'#607a78', accent=light?'#a8422c':C.gold;
  const logo=stroke('M70 125V91h30v14H84v20z',accent,4)+rect(91,111,17,14,accent);
  return logo+text(124,120,'ODD STATE OUT',29,fg,{font:D,weight:800,space:2})
    +micro(1007,118,'BORDER FILE  /  002',fine,22,'end')+stroke('M70 152h938',fine,1.5);
}
function title(t,id,light) {
  const hookMatch=id==='loop'&&t>=q.clocking+.18, tag=hookMatch?'hook':id;
  const fg=light?C.ink:C.white, ac=light?'#aa472d':C.gold;
  let s=rect(70,210,13,13,ac)+micro(98,224,chapters[tag],light?'#745841':C.mint,25);
  const h=(y,str,size,color)=>text(64,y,str,size,color,{font:D,weight:800,space:-4.8});
  const pair=(a,b,n=108,m=102)=>h(360,a,n,fg)+h(462,b,m,ac);
  switch(tag){
  case 'hook': s+=pair('4 crossings.','1 school day.',125,109);break;
  case 'point': s+=pair('America’s','loose end.',117,110);break;
  case 'line':
    if(t<q.parallel){s+=h(430,'1846.',195,fg)+stroke('M685 305v115',ac,3)
      +micro(710,346,'OREGON',ac,26)+micro(710,387,'TREATY',ac,26);}
    else s+=pair('Straight line.','Crooked coast.',101,98);
    break;
  case 'bus':s+=pair('Washington,','via Canada.',110,104);break;
  case 'return':s+=t<q.twoYears?pair('Last bell.','Reverse it.',114,107):pair('The attendance','record.',91,114);break;
  case 'ditch':s+=pair('The border,','at lawn level.',112,100);break;
  case 'booth':s+=pair('Some getaway','plan.',96,119);break;
  case 'loop':s+=pair('Same bus.','Tomorrow.',116,111);break;
  }
  return s;
}
function transcript(t,scene,light){
  let g=scene.groups[0];for(const c of scene.groups)if(t>=c.start)g=c;
  const a=light?C.ink:C.white,ac=light?'#a2432a':C.gold,muted=light?'#796c54':'#77948f';
  const ln=lines[g.key]??[g.text];
  const dy=(1-ease(t,g.start,g.start+.095))*6;
  let s=stroke('M70 1324h938',muted,1.4)+rect(70,1322,70,4,ac)+micro(70,1373,'POINT ROBERTS   /   WASHINGTON',muted,22);
  ln.forEach((str,i)=>{
    const size=str.length>22?60:65;
    s+=text(68,(ln.length===1?1474:1450+i*71)+dy,str,size,a,{font:D,weight:700,space:-1.9});
  });
  const idx=timeline.scenes.indexOf(scene);
  for(let i=0;i<8;i++){
    const x=70+i*51;
    s+=rect(x,1570,41,5,muted,1,.40);
    if(i<=idx)s+=rect(x,1570,41*(i<idx?1:ramp(t,scene.start,scene.end)),5,ac,1);
  }
  return s+micro(70,1630,'49° N    /    PACIFIC NORTHWEST',muted,20);
}
function flashRing(cam,ll,t,start,col){
  const p=ramp(t,start,start+.72),[x,y]=cam.p(...ll);
  return p>0&&p<1?circ(x,y,11+47*p,'none',`stroke="${col}" stroke-width="3" opacity="${f(.9*(1-p))}"`):'';
}
function country(cam) {
  const [x,y]=cam.p(-122.922,49.135);
  return micro(x,y,'BRITISH COLUMBIA','#b4cfc2',25,'middle');
}
function ledger(t,count,label='CROSSINGS',y=1204){
  // Four notches, not a prop passport. The US/CA sequence is the visual joke.
  let s=rect(276,y,529,67,C.ink,5,.96)+micro(295,y+42,label,C.mute,20);
  for(let i=0;i<4;i++){
    const x=458+i*82,on=i<count,col=i%2?C.mint:C.gold;
    s+=rect(x,y+12,72,43,on?col:'#274047',3)+text(x+36,y+42,i%2?'US':'CA',25,on?C.ink:'#96aeab',{anchor:'middle'});
  }return s;
}
function overviewArt(cam,t,loop=false){
  let s=boundary(cam)+country(cam);
  const pm=!loop&&t>=q.schoolDay;
  const v=loop?(1-ease(t,q.tomorrow,q.clocking)):(pm?1-ease(t,q.schoolDay,q.homeWA):ease(t,0,q.schoolDay-.12));
  // The cold open demonstrates one real round trip, never four checks on one leg.
  s+=route(cam,t,v,{icon:true,reverse:pm||(loop&&t<q.clocking)});
  s+=routeLabels(cam,{home:!loop&&t>=q.homeWA&&t<q.point?'HOME / WA':'POINT ROBERTS',school:!loop&&t>=q.highSchool?'SCHOOL / WA':'BLAINE'});
  if(!loop)s+=flashRing(cam,HOME,t,q.homeWA,C.gold)+flashRing(cam,SCHOOL,t,q.alsoWA,C.mint);
  const count=loop?(t>=q.clocking?0:(v<=gate1?4:v<=gate2?3:2)):(pm?(v<=gate1?4:v<=gate2?3:2):(v>=gate2?2:v>=gate1?1:0));
  return s+ledger(t,count)+northScale(cam);
}
function pointArt(cam,t,paper=false){
  const light=paper?'#84502c':C.gold;
  let s=boundary(cam,1,paper)+pointOutline(cam,paper);
  if(t<q.vancouver-.4||paper){
    const [x,y]=cam.p(-123.058,48.9877),a=ease(t,q.point+.18,q.point+.65);
    s+=group(text(x,y,'POINT ROBERTS',45,C.ink,{font:D,weight:800,anchor:'middle',space:-1})
      +text(x,y+41,'WASHINGTON',27,C.ink,{anchor:'middle',space:2}),'opacity="'+f(paper?1:a)+'"');
    if(!paper&&t>=q.area){
      const [bx,by]=cam.p(-123.035,48.996),dy=85*ease(t,q.area,q.area+.32);
      s+=stroke(`M${f(bx)} ${f(by)}l32 -${f(dy)}h82`,C.ink,5)+circ(bx,by,5,C.ink)
        +pill(bx-7,by-dy-62,'~5 SQ MI',C.ink,light,27,170);
      if(t>=q.tip){const [px,py]=cam.p(-123.058,49.012);s+=micro(px,py,'CANADIAN PENINSULA',C.mint,24,'middle');}
    }else if(!paper){const [xx,yy]=cam.p(-123.058,49.02);s+=micro(xx,yy,'TSAWWASSEN  /  BC',C.mint,25,'middle');}
  }else{
    const [ax,ay]=cam.p(-123.12,49.28),[bx,by]=cam.p(...HOME);
    const prog=ease(t,q.vancouver-.36,q.vancouver+.22);
    s+=stroke(`M${f(bx)} ${f(by)}L${f(mix(bx,ax,prog))} ${f(mix(by,ay,prog))}`,C.mint,2.6,'stroke-dasharray="4 10"')
      +pin(cam,-123.12,49.28,'VANCOUVER',{dy:-40,col:C.mint,wide:175})+pin(cam,...HOME,'POINT ROBERTS',{dy:28,wide:214});
  }
  return s+northScale(cam,paper);
}
function plate(key,t,start,light,label){
  const x=66,y=538,w=948,h=637,edge=light?'#8a775d':'#93b3aa',fg=light?C.ink:C.white;
  const prog=ease(t,start,start+.24),offset=(1-prog)*18;
  return group(rect(x-5,y-5,w+10,h+10,light?'#fff9e8':'#31454a')
    +`<image x="${x}" y="${y}" width="${w}" height="${h}" xlink:href="${photos[key]}" preserveAspectRatio="xMidYMid slice"/>`
    +bracket(x-10,y-10,w+20,h+20,edge)
    +pill(x+16,y+16,'ILLUSTRATION',C.ink,C.white,22,202)
    +stroke(`M${x} 1212h${w}`,edge,1.5)+micro(x,1255,label,fg,23)
    +micro(1006,1255,key==='treaty'?'PL. 01':key==='ditch'?'PL. 02':'PL. 03',edge,21,'end'),
    `transform="translate(0 ${f(offset)})"`);
}
function treatyArt(cam,t){
  if(t<q.parallel){
    let s=plate('treaty',t,q.year,true,'OREGON TREATY    /    15 JUNE 1846');
    if(t>=q.treaty){
      const p=ease(t,q.treaty,q.treaty+.46),x=mix(206,822,p),y=mix(716,1050,p);
      s+=stroke(`M206 716L${f(x)} ${f(y)}`,'#fff0bc',5)+circ(x,y,7,'#fff0bc')+pill(115,1068,'BRITAIN  /  UNITED STATES',C.ink,C.paper,24,410);
    }return s;
  }
  const p=ease(t,q.parallel,q.parallel+1.65),[,y]=cam.p(0,49.0021);
  let s=boundary(cam,p,true,false);
  // An actual drafting scale rides the line as it sweeps east to west.
  for(let i=0;i<32;i++)if(1080-i*36>1080*(1-p))s+=stroke(`M${1080-i*36} ${f(y)}v-${i%4?9:22}`,'#963e2a',2.5);
  s+=pill(80,y-81,'49th PARALLEL','#873a2c',C.white,25,240);
  if(t>=q.straight)s+=pointOutline(cam,true);
  const [x,yy]=cam.p(-123.056,48.9873);
  s+=text(x,yy,'POINT ROBERTS',42,C.ink,{font:D,weight:800,anchor:'middle',space:-1});
  if(t>=q.coast)s+=pill(x-118,yy+22,'STILL U.S. LAND',C.ink,C.paper,23,236)+flashRing(cam,[-123.045,48.976],t,q.coast,'#9b3c27');
  return s+northScale(cam,true);
}
function busArt(cam,t,returning=false){
  const v=routeFraction(t),n=returning?(v<=gate1?4:v<=gate2?3:2):(v>=gate2?2:v>=gate1?1:0);
  let s=boundary(cam)+country(cam)+route(cam,t,v,{reverse:returning})+routeLabels(cam)
    +flashRing(cam,[-123.0673,49.0021],t,returning?q.dayTotal-.04:q.north+.05,C.gold)
    +flashRing(cam,[-122.75495,49.0021],t,returning?q.reverse-.05:q.south+.76,C.mint);
  if(t>=q.miles&&!returning){
    const [x,y]=cam.p(-122.919,49.061);
    s+=pill(x-115,y-15,'~25 MI  /  AM',C.ink,C.gold,26,230);
  }
  if(t>=q.period&&!returning)s+=flashRing(cam,SCHOOL,t,q.period,C.mint);
  return s+ledger(t,n,returning?'PM / HOME':'AM / BUS')+northScale(cam);
}
function ticket(t){
  const y=554+(1-ease(t,q.twoYears,q.twoYears+.24))*40, x=82,w=892,h=685;
  let s=rect(x,y,w,h,C.paper,9)+rect(x,y,w,27,'url(#ticketLines)')+rect(x+28,y+50,14,14,'#b65a38')
    +micro(x+57,y+66,'SCHOOL ATTENDANCE  /  ESTIMATE',C.darkMute,23)
    +stroke(`M${x+35} ${f(y+99)}h${w-70}`,C.ink,2)+micro(x+38,y+158,'BORDER CROSSINGS',C.darkMute,27);
  const n=t<q.total?4:Math.round(mix(4,1440,ease(t,q.total,q.total+.77)));
  s+=text(x+29,y+364,n.toLocaleString('en-US'),199,C.ink,{font:D,weight:800,space:-9})
    +stroke(`M${x} ${f(y+411)}h${w}`,C.darkMute,2,'stroke-dasharray="9 10"')+circ(x,y+411,16,C.ink)+circ(x+w,y+411,16,C.ink);
  s+=text(x+38,y+474,'4 per day   ×   180 days   ×   2 years',39,C.ink,{space:-.4});
  const filled=Math.round(36*ramp(t,q.twoYears,q.total+.73));
  for(let i=0;i<36;i++)s+=rect(x+39+i*22,y+507,15,40,i<filled?'#648773':'#cabb99',2);
  s+=micro(x+38,y+611,'ESTIMATE  /  ACTUAL ATTENDANCE VARIES',C.darkMute,20);
  if(t>=q.attendance){
    const u=ease(t,q.attendance,q.attendance+.13),sc=mix(1.22,1,u);
    s+=group(`<rect x="-132" y="-39" width="264" height="76" rx="6" fill="#f0e7cf" stroke="#a9442e" stroke-width="6"/>`
      +text(0,17,'PRESENT',46,'#a9442e',{weight:700,anchor:'middle',space:3}),`transform="translate(752 ${f(y+278)}) rotate(-12) scale(${f(sc)})"`);
  }
  return s;
}
function ditchArt(cam,t){
  if(t<q.ditch){
    const [,y]=cam.p(0,49.0021),[x]=cam.p(-123.0673,49.0021);
    let s=boundary(cam)+stroke(`M${f(x)} ${f(y-290)}V${f(y+315)}`,C.ink,16)+stroke(`M${f(x)} ${f(y-290)}V${f(y+315)}`,C.gold,5)
      +stroke(`M54 ${f(y+16)}H${f(x)}`,'#e5c988',4)+pill(80,y+46,'ROOSEVELT WAY',C.ink,C.white,26,254)
      +pin(cam,-123.0673,49.0021,'56 ST / TYEE DR',{side:1,dy:-105,wide:248,col:C.gold});
    if(t>=q.boundary)s+=micro(99,y-114,'CANADA',C.mint,30)+pill(99,y+126,'UNITED STATES',C.ink,C.gold,26,240);
    return s+northScale(cam);
  }
  const s=plate('ditch',t,q.ditch,false,'ROOSEVELT WAY    /    BORDER DETAIL');
  const p=ease(t,q.ditch+.12,q.grass),dx=mix(565,392,p),dy=mix(828,1172,p);
  return s+stroke(`M566 828Q501 948 ${f(dx)} ${f(dy)}`,C.gold,4,'stroke-dasharray="9 9"')
    +(t>=q.grass?pill(170,944,'U.S.',C.ink,C.gold,27,94):'')+(t>=q.country?pill(676,866,'CANADA',C.ink,C.mint,27,142):'');
}
function boothArt(t){
  let s=plate('booth',t,q.imagine,false,'GETAWAY DRIVER    /    HYPOTHETICAL');
  if(t>=q.chase){
    const p=ease(t,q.chase,q.queue),x=mix(145,520,p);
    s+=stroke('M138 1112h740',C.ink,47)+stroke('M162 1112h682',C.mute,2,'stroke-dasharray="13 15"')
      +rect(x,1097,61,30,C.gold,10)+rect(606,1097,61,30,'#a4b3a4',10)+rect(694,1097,61,30,'#a4b3a4',10);
  }
  if(t>=q.queue){
    const u=ease(t,q.queue,q.queue+.17);
    s+=group(rect(0,0,378,101,C.ink,6)+circ(40,50,14,C.red)+text(72,68,'PLEASE WAIT',43,C.white),`transform="translate(${f(128-(1-u)*36)} 893)"`);
  }return s;
}
export function frameSvg(frame){
  const t=frame/timeline.fps, scene=timeline.scenes.find(s=>t<s.end)??timeline.scenes.at(-1), id=scene.id, cam=camera(t), light=id==='line';
  const photo=(id==='line'&&t<q.parallel)||(id==='ditch'&&t>=q.ditch)||id==='booth';
  const bill=id==='return'&&t>=q.twoYears;
  let s=photo||bill?rect(0,0,W,H,light?C.paper:C.ink)+rect(0,0,W,H,'url(#ruling)'):basemap(cam,light,light?ease(t,q.parallel,q.parallel+1.65):1);
  s+=rect(0,0,W,610,`url(#${light?'day':'night'}Top)`)+rect(0,1192,W,H-1192,`url(#${light?'day':'night'}Foot)`);
  let art='';
  switch(id){
  case 'hook':case 'loop':art=overviewArt(cam,t,id==='loop');break;
  case 'point':art=pointArt(cam,t);break;
  case 'line':art=treatyArt(cam,t);break;
  case 'bus':art=busArt(cam,t);break;
  case 'return':art=bill?ticket(t):busArt(cam,t,true);break;
  case 'ditch':art=ditchArt(cam,t);break;
  case 'booth':art=boothArt(t);break;
  }
  // Map labels may track offscreen during fast pulls, but never paint over the VO or title.
  s+=`<defs><clipPath id="stage"><rect x="0" y="510" width="1080" height="792"/></clipPath></defs>`+group(art,'clip-path="url(#stage)"');
  s+=brand(light)+title(t,id,light)+transcript(t,scene,light);
  return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1080" height="1920" viewBox="0 0 1080 1920">${defs}${s}</svg>`;
}
