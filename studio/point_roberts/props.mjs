// Objects in the story, not interface elements. Coordinates are local to each prop.
import {C,clamp,ramp,mix,f,group,place,rect,circle,shape,stroke,type,image} from './layout.mjs';
const outline=(col=C.ink,w=3)=>`stroke="${col}" stroke-width="${w}" stroke-linejoin="round"`;

export function pencil(x,y,rot=-37,k=1){
  const s=shape('M0 0L39 -14 297 -14 314 -9 315 10 299 15 39 15Z','#d7b283',outline('#69482d',2.6))
    +shape('M34 -13 41 -8 48 -13 298 -13v26H46l-5 -5-7 5 3 -12Z','#aa382e')
    +stroke('M48 -8h239','#de7856',3.4)+stroke('M47 9h240','#82362f',4)
    +rect(278,-14,27,29,'#bca989',2)+stroke('M285 -12v24m6 -23v23','#80765f',2)
    +rect(305,-12,29,25,'#cb8879',6)+shape('M0 0l12 -4 1 8Z','#302d2c');
  return place(s,x,y,k,rot);
}
export function ruler(x,y,angle){
  let s=shape('M-788 -116L784 -113l7 113-1578 1Z','#c29353',outline('#72573b',3))
    +shape('M-788 -23L790 -22l1 22-1578 1Z','#d8b377')+stroke('M-783 -109Q-174 -114 779 -105','#edcb94',4)
    +stroke('M-670 -69q206 -9 381 -3t343 -4m50 2q186 -7 367 0m-1246 25q133 -7 252 -4','#a7804e',2.5);
  for(let i=0;i<125;i++){const xx=-745+i*12;s+=stroke(`M${xx} -2v-${i%5?12:26}`,'#534732',i%5?1.4:2.3);
    if(i%10===0)s+=type(xx-4,-39,String(i/10+1),24,{font:'Space Grotesk',fill:'#554832'});}
  s+=circle(741,-78,11,'#82613c')+circle(741,-78,6,'#dbb477');
  return place(s,x,y,1,angle);
}
const torn='M-377 -265l30 4 14 -6 20 3 19 -4 32 5 23 -4 17 5 23 -6 31 3 22 -3 18 5 27 -6 37 3 29 -1 32 3 23 -4 29 3 42 -1 31 5 27 -4 24 3 26 -1 25 2 29 -3 29 2 42 -1 11 4 29 -2 29 1 1 480 -42 50 -709 0Z';
export function lateSlip({circleU=0,query=false,mark=0,excused=false}={}){
  // Unofficial notebook paper with torn binder holes and a folded corner.
  let s=group(shape(torn,'#443021'),'transform="translate(11 20)" opacity=".22"')+shape(torn,'#fff4d6',outline('#ac9370',2));
  s+=stroke('M-295 -252l2 493','#cf8c81',2.7);
  for(let y=-174;y<=199;y+=53)s+=stroke(`M-363 ${y}q345 3 712 0`,'#adc5c5',1.7);
  for(const yy of [-153,10,172])s+=circle(-338,yy,13,'#bca788')+circle(-337,yy+2,10,'#95744e');
  s+=shape('M333 224l2 -44 39 -4Z','#dbceb0')+stroke('M334 223l2 -43 36 -3','#af9b7b',2.4)
    +type(-248,-151,'Algebra  /  late slip',62,{weight:400,fill:'#494a45'})
    +type(-244,-43,'Reason:',49,{weight:400,fill:'#494a45'})+group(type(-201,87,'Canada.',129,{fill:'#224975'}),'transform="rotate(-3)"')
    +stroke('M-201 107q128 7 295 -12','#486c8b',3.5);
  if(circleU>0)s+=stroke('M-233 69c-38 -81 83 -128 218 -124 163 3 257 51 207 108-60 65-250 86-370 53-54-16-62-35-52-57',C.red,5.8,
    `stroke-dasharray="1110 1110" stroke-dashoffset="${f(1110*(1-circleU))}"`);
  if(query)s+=type(201,35,'?',71,{fill:C.red});
  if(mark>0)s+=group(type(-198,195,'Show your work.',58,{fill:C.red})+stroke('M-196 207q164 8 320 -5',C.red,4),`clip-path="url(#markReveal)"`);
  if(mark>0)s=`<defs><clipPath id="markReveal"><rect x="-205" y="112" width="${f(510*mark)}" height="114"/></clipPath></defs>`+s;
  if(excused)s+=group(type(94,190,'Excused.',52,{fill:C.red})+stroke('M81 155l12 15 26 -39',C.red,6),'transform="rotate(-8 210 175)"');
  return s;
}
export function house(x,y,k){
  let s=shape('M-97 2q72 -29 155 -2l-49 17 -104 -1Z','#676648','opacity=".35"')
    +shape('M-61 -52l56 -39 39 31 -1 61 -94 2Z','#eee0b0',outline('#384f44',3))
    +shape('M-69 -54l60 -47 53 39 -10 11 -42 -29 -49 37Z','#8f4c34',outline('#473e34',3.5))
    +shape('M-41 -85v-24h13l1 16Z','#8a5c43',outline('#514739',2))+rect(-17,-31,22,34,'#436d6c',1)
    +rect(-46,-32,20,16,'#acc7b0',1)+stroke('M-36 -32v16m-11-8h21','#5c6d5e',2.3)
    +rect(14,-34,15,16,'#8fb5ac',1)+stroke('M-64 3h110','#5e644f',4)
    +shape('M57 -9l9 -21-6 1 13 -23-6 1 13 -31 13 30-5 0 12 23-5 -1 8 23Z','#3f6956')+rect(75,-11,6,17,'#725a43');
  return place(s,x,y,k);
}
export function school(x,y,k){
  let s=shape('M-138 2q129 -24 235 -3l-22 14 -150 2Z','#646349','opacity=".35"')
    +shape('M-115 -66l224 -1 2 67-226 2Z','#b77858',outline('#524b41',3))
    +shape('M-124 -69l7 -11 230 -1 7 13Z','#455c60',outline('#46514d',3));
  for(let i=0;i<8;i++)if(i!==3&&i!==4){const xx=-103+i*26;s+=rect(xx,-51,16,20,'#acc6c3')+stroke(`M${xx+8} -51v20m-8 -9h16`,'#576664',2);}
  s+=shape('M-32 -73l29 -24 36 24v74l-65 0Z','#e6cb98',outline('#6a5b46',3))
    +shape('M-43 -72l39 -34 48 32 -6 6 -40 -25 -34 27Z','#5e6a5e')+circle(0,-65,10,'#fff4ce')+stroke('M0 -72v7l5 3','#565d51',2.5)
    +rect(-12,-29,25,30,'#48706e')+stroke('M0 -28v27','#d0c59b',2)+stroke('M-119 3h232','#6f6a53',4)
    +stroke('M84 -81v-66','#534e41',3)+shape('M85 -145q15 -6 31 2l-2 15q-14 -7 -29 -1Z','#ad6550');
  return place(s,x,y,k);
}
export function sideBus(x,y,w,tilt=0){
  const h=w*326/840;
  return place(image('bus_cutout.png',-w/2,-h,w,h,'xMidYMid meet'),x,y,1,tilt);
}
export function pondDuck(t,x,y,w){
  const h=w*307/610;let water='';
  // A travelling wake and two feet with alternating paddle strokes, not a stationary bob.
  for(let j=0;j<5;j++){const len=w*(.58+j*.115),py=y+8+j*11;
    water+=stroke(`M${f(x-w*.13)} ${f(py)}q-${f(len*.43)} ${f(19+j)} -${f(len)} ${f(j*4-4)}`,'#c0d3b7',j%2?3:2,'opacity=".72"');}
  for(let j=0;j<2;j++){const a=Math.sin(t*11+j*Math.PI),xx=x+(j-.5)*w*.10;
    water+=stroke(`M${f(xx)} ${f(y-14)}l${f(-17+a*19)} 28l-18 3`,'#bc7e44',7,'opacity=".57"');}
  return water+place(image('duck_cutout.png',-w/2,-h,w,h,'xMidYMid meet'),x,y,1,-1.8*Math.sin(t*7))
    +stroke(`M${f(x-w*.47)} ${f(y-5)}q${f(w*.28)} 15 ${f(w*.77)} 1`,'#b8d1be',5,'opacity=".77"');
}

// A sheet is hinged to the previous one. Its increasing projected height and skew
// expose the ink a fold at a time. The last folds fall past the edge of the desk.
export function accordion(t,start,collapse=0,firstPanel=0){
  let s='',ox=0,oy=0;
  const marks=['home','1. Canada','2. Washington','3. Canada','4. back home','Say, 180 days/yr…','4 × 180 = 720','× 2 years','1,440 crossings','(see other side)'];
  for(let i=firstPanel;i<marks.length;i++){
    const u=(1-collapse)*Math.sin(Math.PI*.5*ramp(t,start+i*.148,start+i*.148+.31));if(u<.003)continue;
    const w=595+i*10,h=(i%2?148:177)*u,shift=(i%2?-80:94)*u,xa=ox,ya=oy;
    const d=`M${f(xa-w/2)} ${f(ya)}l${w} 0 ${f(shift)} ${f(h)} -${w} 0Z`;
    s+=group(shape(d,'#563c29'),'transform="translate(9 13)" opacity=".22"')+shape(d,i%2?'#e8d4aa':'#fff2d1',outline('#a88e68',2));
    const panel=stroke('M-284 35h560m-560 50h560m-560 50h560','#afbfba',1.8)+stroke('M-234 0v160','#c68979',2)
      +stroke(i%2?'M-189 0q44 34 4 61t9 98':'M-175 0q-43 35 0 68t-14 91','#446f91',5)
      +circle(-177,80,8,'#b6503c')+type(-119,102,marks[i],i===0?49:i>=5?42:47,{weight:400,fill:'#254d75'});
    s+=group(panel,`transform="matrix(1 0 ${f(shift/160)} ${f(h/160)} ${f(xa)} ${f(ya)})"`);
    ox+=shift;oy+=h;
  }return s;
}
