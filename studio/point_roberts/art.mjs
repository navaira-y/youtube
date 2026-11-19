// One late slip motivates the whole cut. No masthead, chapter slides, cards or progress strip.
import {timeline,phrases,cues as q,W,H,C,clamp,f,ramp,ease,mix,group,place,rect,circle,shape,stroke,type,image} from './layout.mjs';
import {camera,basemap,borderLine,tipEdge,HOME,SCHOOL,LAT,GATES,road,routeProgress,position,mapBus,guardArm} from './map.mjs';
import {pencil,ruler,lateSlip,house,school,sideBus,pondDuck,accordion} from './props.mjs';

const meanEnd=q.mean, noteX=507,noteY=870;
function shot(name,k=1,cx=W/2,cy=H/2){return group(image(name,0,0,W,H),`transform="translate(540 960) scale(${k.toFixed(4)}) translate(${-f(cx)} ${-f(cy)})"`);}
function teacher(t,{close=false,yes=false}={}){
  if(yes)return shot('teacher_concedes.jpg',1.075+ease(t,q.got,q.short)*.055,544,941);
  if(close){const k=1.53+.11*ease(t,q.bold,q.look);return shot('teacher_reaction.jpg',k,540,832);}
  return shot('teacher_reaction.jpg',1.075,539,926);
}
function opening(t){
  // A one-second flash of the actual WA/BC line proves the premise on the word “Canada.”
  if(t>=q.canada+.12 && t<meanEnd){
    const u=ease(t,q.canada+.12,meanEnd-.10), cam=camera(q.bus+.15+u*.59,'ride');
    const [x,y]=cam.p(...GATES[0]),v=routeProgress(q.enter+.06)*(.16+u*.47);
    return basemap(cam,t)+borderLine(cam)+type(x-102,y-90,'Canada',79,{fill:'#34563c',edge:'#d2d6b0',thick:4})
      +type(clamp(x-122,60,540),y+312,'Point Roberts, WA',54,{fill:'#493a28',edge:'#f3dda9',thick:3})
      +guardArm(cam,0,q.bus,false)+mapBus(cam,v,false,1.54);
  }
  if(t<meanEnd){
    const slap=ease(t,0,.21),circleU=ease(t,q.canada+.16,q.canada+.69);
    let s=shot('desk_overhead.jpg')+place(lateSlip({circleU}),noteX+(1-slap)*39,noteY-(1-slap)*42,1.09+(1-slap)*.03,-5-(1-slap)*5);
    if(t>q.canada-.18){const u=ease(t,q.canada-.18,q.canada+.08),a=(.45+circleU*1.88)*Math.PI;
      s+=pencil(536+222*Math.cos(a)+480*(1-u),873+95*Math.sin(a)-220*(1-u),-47+6*circleU,.98);}
    return s;
  }
  if(t<q.late){const u=ease(t,q.mean,q.mean+.46);return teacher(t)+place(lateSlip(),702,1787+350*u,.53,14-8*u);}
  if(t<q.bold){const u=ease(t,q.late,q.bold);return shot('desk_overhead.jpg',1.08,545,936)
    +place(lateSlip({circleU:1,query:u>.36}),481,916,1.20,-9+3*u)+pencil(722+u*58,861-u*62,-45+14*u,1.13);}
  // A cut IN to the skeptical expression on the punch word, not another headline about it.
  const drop=ease(t,q.bold,q.bold+.23);
  return teacher(t,{close:true})+place(lateSlip(),661,1845+233*drop,.47,12);
}
function inFrame(x,y){return x> -130&&x<W+130&&y>140&&y<1430;}
function labels(cam,{bc=true,bay=true,home=true,end=true,underline=0}={}){
  let s='';const [hx,hy]=cam.p(...HOME),[sx,sy]=cam.p(...SCHOOL);
  if(bc){const wide=cam.z<4.5, [x,y]=wide?cam.p(-122.913,49.147):cam.p(cam.lon,49.0327);
    if(inFrame(x,y))s+=type(clamp(x,239,822),y,'British Columbia',wide?49:56,{anchor:'middle',weight:400,fill:'#45634f',edge:'#b9c39c',thick:2.3});}
  if(bay&&cam.z<4.8){const [x,y]=cam.p(-122.933,49.032);if(inFrame(x,y))s+=group(type(x,y,'Boundary Bay',44,{anchor:'middle',weight:400,fill:'#345f66',edge:'#a3c4b6',thick:2}),`transform="rotate(-7 ${f(x)} ${f(y)})"`);}
  if(home&&inFrame(hx,hy)){
    const wide=cam.z<4,sz=wide?44:61,xx=clamp(hx-(wide?44:142),48,610);
    s+=house(hx,hy,wide?.67:1.12)+type(xx,hy+(wide?67:97),'Point Roberts, WA',sz,{fill:C.ink,edge:'#f7e5bc',thick:5});
    if(underline)s+=stroke(`M${f(xx+sz*5.13)} ${f(hy+(wide?76:105))}q${f(19*underline)} 3 ${f(47*underline)} -4`,'#ab4538',4);
  }
  if(end&&inFrame(sx,sy)){
    const wide=cam.z<4,sz=wide?46:61,xx=clamp(sx+(wide?-6:100),270,911);
    s+=school(sx,sy,wide?.66:1.23)+type(xx,sy+(wide?58:92),'Blaine, WA',sz,{anchor:'end',fill:C.ink,edge:'#f7e5bc',thick:5});
    if(underline)s+=stroke(`M${f(xx-sz*1.05)} ${f(sy+(wide?67:102))}q${f(19*underline)} 4 ${f(45*underline)} -3`,'#ab4538',4);
  }return s;
}
function location(t){
  const cam=camera(t,'here');let s=basemap(cam,t)+borderLine(cam)+tipEdge(cam,'#a44f34','none',3);
  s+=labels(cam,{underline:ease(t,q.wa,q.wa+.28)});
  if(t<q.point+.39){const [x,y]=cam.p(-123.120,49.28);if(inFrame(x,y))s+=circle(x,y,7,'#435942')+type(x+15,y-14,'Vancouver',44,{fill:'#344f43',edge:'#c1d1af',thick:3});}
  if(t>q.point+.39&&t<q.over-.1){const [x,y]=cam.p(-123.050,48.9761),u=ease(t,q.point+.53,q.point+.90);
    const xx=clamp(x-196,135,730);s+=group(stroke(`M${f(x)} ${f(y)}q-43 66 -98 65`,C.navy,3.2)+type(xx,y+117,'about 5 sq mi',37,{weight:400,fill:C.navy,edge:'#bdcdb5',thick:3}),`opacity="${f(u)}"`);}
  return s;
}
function shortcut(t){
  if(t>=q.duck-.10){
    const u=ramp(t,q.duck-.10,q.year),x=mix(198,801,u);let s=shot('bay_waterline.jpg',1.095,526+u*28,949-u*8);
    // The mallard actually takes the imagined shortcut; the bus stays ashore.
    s+=pondDuck(t,x,1060+Math.sin(u*Math.PI)*35,500+u*58);return s;
  }
  const cam=camera(t,'shortcut'),a=cam.p(...HOME),b=cam.p(...SCHOOL),u=ease(t,q.across,q.great-.06),
    xx=mix(a[0],b[0],u),yy=mix(a[1],b[1],u);
  let s=basemap(cam,t)+borderLine(cam)+labels(cam,{bc:false,bay:true});
  s+=stroke(`M${f(a[0])} ${f(a[1])}L${f(xx)} ${f(yy)}`,'#f5e8bd',9)+stroke(`M${f(a[0])} ${f(a[1])}L${f(xx)} ${f(yy)}`,C.navy,5,'stroke-dasharray="12 12"');
  if(u<1)s+=pencil(xx,yy,-56,.76);
  if(t>q.water+.16){
    const arrive=ease(t,q.water+.16,q.great+.45), shore=.118*arrive;
    const bx=mix(a[0],b[0],shore),by=mix(a[1],b[1],shore),w=mix(125,306,ease(t,q.great-.14,q.great+.55));
    const bump=Math.sin(Math.PI*ramp(t,q.great+.34,q.great+.69));
    s+=sideBus(bx-w*.34,by+1,w,5*bump);
    if(t>q.great+.62){const look=ease(t,q.great+.62,q.great+1.18);s+=group(type(bx+25,by-59,'…',75,{fill:C.navy,edge:'#c2d3bd',thick:4}),`opacity="${f(look)}"`);}
  }return s;
}
function history(t){
  if(t>=q.american-.13){
    // Match the neat line on paper to the messy little line on the ground.
    const u=ease(t,q.american-.13,q.american+.90),v=ease(t,q.american+.08,q.american+.46);
    let s=shot('roosevelt_ditch.jpg',1.13+.037*u,529,987+14*u);
    s+=type(155,729,'B.C.',54,{fill:'#334633',edge:'#fff2cf',thick:7});
    s+=group(type(351,935,'Border ditch',66,{fill:C.navy,edge:'#fff1d0',thick:4.4})
      +stroke('M644 945q45 34 24 104m-14 -21 14 21 17 -16','#f8e9c3',10)+stroke('M644 945q45 34 24 104m-14 -21 14 21 17 -16',C.navy,4),`opacity="${f(v)}"`);
    return s+group(type(839,1308,'Roosevelt Way, WA',54,{anchor:'end',fill:C.ink,edge:'#fff3d8',thick:8}), 'transform="rotate(-10 680 1300)"');
  }
  const cam=camera(t,'history'),u=ease(t,q.drew-.12,q.parallel+.66),left=Math.max(-15,cam.p(-123.319,LAT)[0]);
  const [,y]=cam.p(0,LAT);let s=basemap(cam,t,{paper:true,cut:u})+borderLine(cam,u,{ink:'#9b493b'});
  // Date written on the map margin; one physical school ruler draws the actual boundary.
  const dateOpacity=1-ease(t,q.see-.20,q.see+.24);
  if(dateOpacity>0)s+=group(type(112,377,'1846',137,{fill:'#5b4c39',weight:400})+type(128,427,'Oregon Treaty',45,{weight:400,fill:'#66573e'}),`transform="rotate(-5 132 392)" opacity="${f(dateOpacity)}"`);
  const slap=ease(t,q.year,q.year+.30),leave=ease(t,q.see-.08,q.see+.72);
  if(leave<1){
    s+=ruler(488-420*(1-slap)+725*leave,y-7-240*(1-slap)-450*leave,13*(1-slap)-19*leave);
    if(t>=q.drew-.30)s+=pencil(mix(W+3,left,u)+360*leave,y-3-310*leave,-49,1.21);
  }
  if(t>=q.parallel-.17)s+=type(68,y+50,'49° N',44,{fill:'#914633',edge:'#e6d9bc',thick:3});
  if(t>=q.see-.03){
    const p=ease(t,q.see-.03,q.see+.41),[x,yy]=cam.p(-123.055,48.9835);
    s+=tipEdge(cam,'#984731','none',3+2*p)+group(type(x,yy,'Point Roberts',62,{anchor:'middle',fill:'#533c2d'})
      +type(x,yy+54,'Washington',41,{anchor:'middle',weight:400,fill:'#533c2d'}),`opacity="${f(p)}"`);
  }return s;
}
function classroomClock(t){
  const ring=t>=q.bell&&t<q.reverse+.02,spin=ease(t,q.bell-.16,q.bell+.37),cx=786,cy=453;
  let s=rect(0,0,W,H,'#cbbe9a')+shape('M0 650L1080 608v1014L0 1687Z','#815e40')
    +shape('M0 682L1080 637v953L0 1648Z','#365854')+stroke('M0 663l1080 -45m-1080 1049 1080-65','#ac8b5e',9);
  s+=`<defs><pattern id="chalkGrain" width="409" height="409" patternUnits="userSpaceOnUse">${image('pigment.png',0,0,409,409)}</pattern></defs>`+rect(0,0,W,H,'url(#chalkGrain)',0,.35);
  s+=group(type(80,880,'Algebra',130,{weight:400,fill:'#e1e0c5'})+stroke('M82 906q174 -4 332 0','#bcc9b5',3.4)
    +type(127,1097,'2x + 3 = 11',87,{weight:400,fill:'#d3d7bf'})+type(480,1264,'x = ?',76,{weight:400,fill:'#e1ce85'}),'transform="rotate(-2 490 923)"');
  const z=1.06,x=332+((ring?Math.sin((t-q.bell)*96)*4:0)),y=476;
  const dome=`<defs><radialGradient id="dome" cx=".35" cy=".25" r=".82"><stop stop-color="#de8960"/><stop offset=".35" stop-color="#be5139"/><stop offset=".76" stop-color="#913a2c"/><stop offset="1" stop-color="#592f28"/></radialGradient></defs>`;
  s+=place(dome+rect(-120,-94,165,243,'#525248',16)+circle(0,0,133,'#5f5747')+circle(-3,-5,129,'url(#dome)')
    +stroke('M-98 -47q19 -48 68 -61','#e6a384',5,'opacity=".76"')+circle(-4,-4,14,'#a09378')+stroke('M-10 1l12 -10','#615849',3)
    +group(stroke('M-116 104l38 49 43 -36','#55534c',11)+circle(-32,112,16,'#928a76'),`transform="rotate(${ring?f(15*Math.sin((t-q.bell)*94)):0} -116 104)"`)
    +(ring?stroke('M-155 -78q-22 44 -11 79m327 -92q19 42 13 78','#796b54',4):''),x,y,z);
  s+=circle(cx,cy,119,'#726d5e')+circle(cx-2,cy-3,109,'#e6dec2')+circle(cx,cy,101,'#f1e9cf');
  for(let i=0;i<12;i++)s+=group(stroke(`M${cx} ${cy-90}v${i%3?8:15}`,'#52554c',i%3?3:5),`transform="rotate(${i*30} ${cx} ${cy})"`);
  for(const [len,deg,ww] of [[52,mix(239,450,spin),8],[77,mix(348,720,spin),5.4]])s+=group(stroke(`M${cx} ${cy+6}v-${len+6}`,'#49514a',ww),`transform="rotate(${f(deg)} ${cx} ${cy})"`);
  s+=circle(cx,cy,8,'#7d715a');
  return group(s,`transform="translate(540 860) scale(${1.012+.042*ease(t,q.first,q.reverse)}) translate(-540 -860)"`);
}
function commute(t,pm){
  if((!pm&&t>=q.first)||(pm&&t<q.reverse-.07))return classroomClock(t);
  if(!pm && t>=q.back+.67){
    const closer=ease(t,q.two-.08,q.two+.24),arrive=ease(t,q.back+.67,q.two-.08);
    let s=shot('getaway_at_customs.jpg',1.105+.025*arrive+.093*closer,549+24*closer,934-29*closer);
    if(t>=q.two+.14){const u=ease(t,q.two+.14,q.two+.31);
      // His great escape has come to a complete stop. One beat, then the clerk speaks.
      const bubble=shape('M-222 -62Q-65 -108 141 -74q127 13 95 96-8 28-56 41l32 67-81-56Q-6 96-158 77q-100-16-104-64-4-45 40-75Z','#fffae2','stroke="#36423a" stroke-width="4"')
        +type(-12,-5,'Anything to',60,{anchor:'middle',fill:'#2f3f38'})+type(10,53,'declare?',60,{anchor:'middle',fill:'#2f3f38'});
      s+=place(bubble,539,439,.9+.1*u,-3+3*u);
    }return s;
  }
  const cam=camera(t,pm?'bell':'ride'),v=routeProgress(t);
  let s=basemap(cam,t)+borderLine(cam)+road(cam,v,pm)+labels(cam,{bay:true,bc:!pm||t<q.day-.16});
  if(!pm&&t>=q.enter+.53){const [x,y]=cam.p(-122.936,49.094),u=ease(t,q.enter+.53,q.around+.10);
    if(inFrame(x,y))s+=group(type(x,y-29,'≈25 mi to class',49,{anchor:'middle',fill:'#39493b',edge:'#e1d9b0',thick:4}),`transform="rotate(-3 ${f(x)} ${f(y)})" opacity="${f(u)}"`);
  }
  for(let j=0;j<2;j++){
    s+=guardArm(cam,j,t,pm);const hit=pm?[q.four-.14,q.reverse+.13][j]:[q.enter+.06,q.back+.35][j],n=pm?(j?3:4):j+1;
    if(t>=hit){const [xx,y]=cam.p(...GATES[j]),x=xx+(j?-48:-40);if(inFrame(x,y)){
      const u=ease(t,hit,hit+.15);s+=place(circle(0,0,25,'#fcf1cb',`stroke="${C.red}" stroke-width="3"`)+type(0,15,String(n),42,{anchor:'middle',fill:C.red}),x,y-54,1+.32*(1-u),-7);}}
  }
  s+=mapBus(cam,v,pm);
  if(pm&&t>=q.day-.12){const u=ease(t,q.day-.12,q.day+.27);
    s+=group(type(251,573,'2 there + 2 back',57,{fill:'#3e5043',edge:'#cbd0a7',thick:3})+stroke('M243 583q154 9 369 -1','#697757',3.1),`transform="rotate(-4 490 540)" opacity="${f(u)}"`);}
  return s;
}
function receiptDesk(t,collapse=0){
  const open=ease(t,q.sure,q.desk+.38)*(1-collapse),k=mix(1.06,.90,open),xx=mix(noteX,468,open),yy=mix(noteY,435,open);
  const accordionStart=q.sure+.10;
  let props=place(accordion(t,accordionStart,collapse),18,221,1.03,0)+lateSlip({circleU:1,mark:1});
  let s=shot('desk_overhead.jpg')+place(props,xx,yy,k,-5+4*open);
  if(t<q.short){
    // The paper physically sweeps the red pencil and two bent clips off the desk.
    const shove=ease(t,q.sure+.52,q.desk+.58);
    s+=pencil(707+570*shove,1189+223*shove*shove,68+147*shove,.83);
    for(let i=0;i<2;i++){const v=ramp(t,q.sure+.32+i*.20,q.desk+.48+i*.11);
      s+=place(stroke('M0 12v-34q0-11 9-11t9 11v40q0 7-6 7t-6-7v-28','#6d7772',4),716+i*45+245*v,965+i*158-134*Math.sin(Math.PI*v)+143*v,.88,-40+v*212);}
  }return s;
}
function work(t){
  if(t<q.show-.07){const u=ease(t,q.teacher,q.show);return teacher(t)+place(lateSlip({circleU:1}),535,1731-u*152,.74,-6-6*u);}
  if(t<q.sure){const u=ease(t,q.show-.07,q.show+.60);
    return shot('desk_overhead.jpg',1.09,551,928)+place(lateSlip({circleU:1,mark:u}),500,907,1.12,-7)
      +pencil(mix(281,764,u),1124-58*u,-40,1.07);}
  if(t<q.got+.10)return receiptDesk(t);
  const u=ease(t,q.got+.10,q.got+.44);
  return teacher(t,{yes:true})+place(accordion(t,q.sure,0,5),273,1375-264*u,.92,8)+place(lateSlip({excused:true}),660,1643-168*u,.72,10);
}
function loop(t){
  const u=ease(t,q.short,q.short+.79),shrink=1-u;
  if(u<1)return receiptDesk(t,u);
  // The same desk, prop and lens as the first frame. Cut on the next spoken sentence.
  const a=ease(t,q.short+.79,timeline.frames/timeline.fps-1/30);
  return shot('desk_overhead.jpg')+place(lateSlip(),noteX+a*39,noteY-a*42,1.09+a*.03,-5-a*5+shrink);
}
const breaks={great:['and you’ve got','a great bus route.'],over:['The high school’s','over here'],teacher:['Now the teacher','wants him']};
function caption(t,scene){
  let g=scene.groups[0];for(const a of scene.groups)if(t>=a.start)g=a;
  if(t>g.end+.19)return ''; // real negative space; the duck and the fold get their own beats
  const rows=breaks[g.key]??[g.text],hi=['canada','duck','bold','four','sure','short'].includes(g.key);
  const baseline=t>=q.sure&&t<q.short+.55?205:1452;
  return rows.map((r,i)=>type(505,(rows.length===1?baseline:baseline-37+i*70),r,r.length>24?55:61,
    {font:'Montserrat',weight:700,anchor:'middle',space:-1.6,fill:hi?'#ffe49a':'#fffaf0',edge:'#26322f',thick:8})).join('');
}
export function frameSvg(frame){
  const t=frame/timeline.fps,scene=timeline.scenes.find(s=>t<s.end)??timeline.scenes.at(-1);
  let s;switch(scene.id){
    case 'excuse':s=opening(t);break;case 'here':s=location(t);break;case 'shortcut':s=shortcut(t);break;
    case 'history':s=history(t);break;case 'ride':s=commute(t,false);break;case 'bell':s=commute(t,true);break;
    case 'work':s=work(t);break;case 'loop':s=loop(t);break;default:throw new Error('Unknown scene: '+scene.id);
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1080" height="1920" viewBox="0 0 1080 1920">${s}${caption(t,scene)}</svg>`;
}
