// North-up WGS84 vector map. The shortcut is separately drawn: the bus never drives across the bay.
import fs from 'node:fs';
import {geoPath,geoTransform,geoClipRectangle} from 'd3-geo';
import {dir,cues as q,W,H,C,clamp,f,mix,ease,rect,image,group,place,shape,stroke,circle,type,poly,keys} from './layout.mjs';

const CY=1/Math.cos(49*Math.PI/180);
export const LAT=49.0021;
const base=([lon,lat])=>[(lon+123)*1000,(49-lat)*1000*CY];
const local=geoTransform({point(lon,lat){this.stream.point(...base([lon,lat]));}});
const features=JSON.parse(fs.readFileSync(dir+'assets/map.geojson')).features;
function layers(bbox){
  const project=bbox?{stream:s=>local.stream(geoClipRectangle(...bbox)(s))}:local;
  const path=geoPath(project).digits(2),out={land:'',washington:'',point:'',road:''};
  for(const a of features)out[a.properties.layer]+=path(a)||'';
  return out;
}
const wide=layers(),detail=layers([-220,-256,120,260]);
export const HOME=[-123.0626,48.9861], SCHOOL=[-122.7415,48.9929];
export const GATES=[[-123.0673,LAT],[-122.75495,LAT]];
const overview=[-122.915,49.05,2.53,875],town=[-123.056,48.996,9.45,898],
      school=[-122.758,49.003,6.45,913],canal=[-123.034,48.993,5.1,935];
const cameras={
  here:[[q.look,[-123.045,49.133,1.65,887]],[q.point+.56,town],[q.over-.26,[-123.057,48.996,9.92,897]],
        [q.over+.74,school],[q.blaine+.35,school],[q.wa+.55,overview]],
  shortcut:[[q.across,overview],[q.great-.18,[-122.917,49.029,2.52,900]],[q.great+.8,canal],[q.duck,[-123.026,48.992,6.65,899]]],
  history:[[q.year,[-123.031,49.01,5.82,922]],[q.drew,[-123.046,49.005,7.09,912]],
           [q.see,[-123.056,48.995,8.85,915]],[q.american+.48,[-123.058,48.991,10.2,885]]],
  ride:[[q.bus,town],[q.enter+.06,[-123.047,49.012,6.68,930]],[q.around+.3,overview],
        [q.back+.32,[-122.92,49.049,2.53,863]],[q.two,school],[q.first,[-122.747,48.997,8.4,907]]],
  bell:[[q.bell,school],[q.reverse+.48,overview],[q.four,[-122.932,49.045,2.44,887]],[q.day+.48,overview]]
};
export function camera(t,scene){
  const ks=cameras[scene];let i=0;while(i+1<ks.length&&t>=ks[i+1][0])i++;
  const [a,k]=ks[i],[b,l]=ks[Math.min(i+1,ks.length-1)],u=a===b?0:ease(t,a,b);
  const lon=mix(k[0],l[0],u),lat=mix(k[1],l[1],u),z=Math.exp(mix(Math.log(k[2]),Math.log(l[2]),u));
  const [bx,by]=base([lon,lat]),tx=495-bx*z,ty=mix(k[3],l[3],u)-by*z;
  const screen=([x,y])=>[tx+x*z,ty+y*z];
  return {lon,lat,z,tx,ty,screen,p:(...ll)=>screen(base(ll)),tr:`translate(${f(tx)} ${f(ty)}) scale(${z.toFixed(6)})`};
}
function waves(t,cam,paper){
  let d='';
  // A few tide strokes in the watercolour. Land is painted over them.
  const delta=cam.z>4?.026:.067;
  for(let i=Math.floor((cam.lon-.34)/delta);i<Math.ceil((cam.lon+.34)/delta);i++)for(let j=Math.floor((cam.lat-.42)/delta);j<Math.ceil((cam.lat+.42)/delta);j++){
    const seed=Math.sin(i*12.98+j*43.17)*43758,off=seed-Math.floor(seed);
    const [x,y]=cam.p((i+off*.7)*delta,(j+(i%2)*.21)*delta);
    if(x < -65||x>W+10||y< -20||y>H+20)continue;
    const a=f(x+4*Math.sin(.8*t+off*11)),b=f(y),w=12+off*16;
    d+=`M${a} ${b}q${f(w*.5)} 5 ${f(w)} 0q11 5 21 1`;
  }
  return stroke(d,paper?'#638887':'#c1dcd2',1.8,`opacity="${paper?.4:.57}"`);
}
export function basemap(cam,t,{paper=false,cut=1}={}){
  const {z}=cam,g=z>6&&cam.lon< -123.0?detail:wide;
  const land=paper?'#dfd3a8':'#a6b787',us=paper?'#efca84':'#d9bb78',tip=paper?'#ec9c58':'#f8c64c';
  const shore=paper?'#465b57':'#365951',end=mix(W+10,Math.max(-15,cam.p(-123.319,LAT)[0]),cut);
  let s=`<defs><path id="land" d="${g.land}"/><path id="us" d="${g.washington}"/><path id="tip" d="${g.point}"/>
    <linearGradient id="water" x2=".35" y2="1"><stop stop-color="${paper?'#e6e5cf':'#87bbaf'}"/><stop offset=".42" stop-color="${paper?'#c1d7ca':'#70a79e'}"/><stop offset="1" stop-color="${paper?'#90b9b5':'#417d84'}"/></linearGradient>
    <clipPath id="newUS"><rect x="${f((end-cam.tx)/z)}" y="-1000" width="5000" height="3000"/></clipPath>
    <pattern id="wash" width="560" height="560" patternUnits="userSpaceOnUse" patternTransform="translate(${f(cam.tx*.17)} ${f(cam.ty*.17)})">${image('pigment.png',0,0,560,560)}</pattern></defs>`;
  s+=rect(0,0,W,H,'url(#water)')+waves(t,cam,paper);
  const use=(id,fill,attr='')=>`<use xlink:href="#${id}" fill="${fill}" fill-rule="evenodd" ${attr}/>`;
  const clip=cut<1?'clip-path="url(#newUS)"':'';
  s+=group(use('land','none',`stroke="${paper?'#7e9e94':'#457f80'}" stroke-width="${f(32/z)}" opacity=".45"`)
    +use('land','none',`stroke="${paper?'#d7e3d4':'#bed7bc'}" stroke-width="${f(17/z)}" opacity=".8"`)
    +use('land',shore,`transform="translate(${f(2/z)} ${f(6/z)})"`)
    +use('land',land,`stroke="${shore}" stroke-width="${f(2.1/z)}"`)+use('us',us,clip)
    +use('tip',tip,clip)+stroke(g.road,paper?'#918c6c':'#667c67',2.05/z,'opacity=".58"'),`transform="${cam.tr}"`);
  return s+rect(0,0,W,H,'url(#wash)',0,paper?.39:.46);
}
export function borderLine(cam,u=1,{ink='#ae4b38',label=false}={}){
  const [x,y]=cam.p(-123.319,LAT),edge=mix(W+10,Math.max(-15,x),u),d=`M${W+10} ${f(y)}H${f(edge)}`;
  return stroke(d,'#fff2d1',7,'opacity=".76"')+stroke(d,ink,3.8)+(label&&u>.80?type(62,y-16,'49° N',38,{fill:ink,edge:'#e5dec6',thick:3}):'');
}
export function tipEdge(cam,col=C.red,fill='none',width=4){return group(`<use xlink:href="#tip" fill="${fill}" stroke="${col}" stroke-width="${f(width/cam.z)}"/>`,`transform="${cam.tr}"`);}

const ll=[HOME,[-123.0673,48.9861],GATES[0],[-123.0664,49.0067],[-123.0673,49.0261],[-123.0668,49.0442],[-123.0562,49.0553],[-123.0561,49.0916],[-123.0555,49.1086],[-123.0301,49.0983],[-123.0056,49.0933],[-122.9557,49.0921],[-122.8941,49.0941],[-122.8452,49.0908],[-122.8363,49.086],[-122.7995,49.0583],[-122.7686,49.0322],[-122.7585,49.018],GATES[1],[-122.7526,48.995],[-122.7421,48.9948],SCHOOL];
const pts=ll.map(base),cum=[0];for(let i=1;i<pts.length;i++)cum.push(cum[i-1]+Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]));
const dist=cum.map(x=>x/cum.at(-1));
export function routeProgress(t){return keys(t,[[q.bus,0],[q.enter+.06,dist[2]],[q.around,.31],[q.back,.76],[q.back+.35,dist[18]],[q.two,1],
  [q.reverse-.12,1],[q.reverse+.13,dist[18]],[q.reverse+.80,.61],[q.four-.14,dist[2]],[q.four+.12,0]]);}
export function position(cam,v){v=clamp(v);let i=1;while(i<dist.length-1&&v>dist[i])i++;
  const u=(v-dist[i-1])/(dist[i]-dist[i-1]),a=pts[i-1],b=pts[i];return {xy:cam.screen([mix(a[0],b[0],u),mix(a[1],b[1],u)]),i};}
export function road(cam,v,pm){
  const arr=pts.map(cam.screen),pos=position(cam,v),trail=pm?[pos.xy,...arr.slice(pos.i)]:[...arr.slice(0,pos.i),pos.xy];
  return stroke(poly(arr),'#556b61',4,'stroke-dasharray="8 12" opacity=".65"')+stroke(poly(trail),'#fff8d7',14)+stroke(poly(trail),pm?'#336581':'#b45236',7.8);
}
export function mapBus(cam,v,pm,magnify=1){
  const [x,y]=position(cam,v).xy, a=position(cam,v-.009).xy,b=position(cam,v+.009).xy;
  const angle=Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI+(pm?180:0),k=cam.z>5?1.35:1.08;
  let s=shape('M-42 -17Q-48 -14 -47 -8v19q0 8 9 8h61l7 -5 13 -1q5 -1 6 -6V-7q-2 -7 -11 -7l-9 -3z','#322f2a');
  s+=rect(-42,-14,68,28,'#f8be3c',5)+rect(24,-11,21,22,'#e9ad32',5)+rect(13,-13,9,26,'#38575a',2)
    +rect(-38,-10,47,20,'#f9d576',3)+stroke('M-37 -11h48m-48 22H11','#855d2b',2.1)+rect(-20,-6,12,12,'#f4e2a5',2)
    +rect(40,-9,4,5,'#fff2b1',1)+rect(40,4,4,5,'#fff2b1',1)+rect(-44,-11,3,6,'#ae452e',1);
  return place(s,x,y,k*magnify,angle);
}
export function guardArm(cam,which,t,pm){
  const [x,y]=cam.p(...GATES[which]);const hit=pm?[q.four-.14,q.reverse+.13][which]:[q.enter+.06,q.back+.35][which];
  const rise=ease(t,hit-.28,hit+.03)*(1-ease(t,hit+.29,hit+.63));
  const pivot=which?19:-20,side=which?-1:1;
  const bar=group(stroke('M0 0h53','#443c35',13)+stroke('M0 -1h53','#fff3d4',9)+stroke('M8 -1h8m9 0h8m10 0h7','#b54c38',9),`transform="scale(${side} 1) rotate(${-74*rise})"`);
  return place(circle(pivot,0,9,'#594e3a')+group(bar,`transform="translate(${pivot} 0)"`),x,y,cam.z>5?1.2:.9);
}
