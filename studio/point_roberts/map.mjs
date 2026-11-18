// Geographic layer and journey. All shores are clipped GSHHG vectors, not a map image.
import fs from 'node:fs';
import {geoPath,geoTransform,geoClipRectangle} from 'd3-geo';
import {C,dir,clamp,f,mix,smooth,ramp,cues as q,W,H,rect,text,micro,stroke,circ,pill,group} from './layout.mjs';

const CY=1/Math.cos(49*Math.PI/180), lat0=49.0021;
const base=([lon,lat])=>[(lon+123)*1000,(49-lat)*1000*CY];
const local=geoTransform({point(lon,lat){this.stream.point(...base([lon,lat]));}});
const features=JSON.parse(fs.readFileSync(dir+'assets/map.geojson')).features;
function paths(crop) {
  const geo=crop?{stream:s=>local.stream(geoClipRectangle(...crop)(s))}:local;
  const path=geoPath(geo).digits(2), layers={land:'',washington:'',point:'',road:''};
  for(const a of features) layers[a.properties.layer]+=path(a)||'';
  return layers;
}
const wide=paths(null), close=paths([-209,-238,102,245]);
// [longitude, latitude, screen-pixels per base unit, y anchor]. North is always up.
const overview=[-122.933,49.05,2.19,893];
const closeup=[-123.055,48.994,10.2,906];
const locator=[-123.044,49.147,1.55,887];
const border=[-123.0625,49.0073,13.15,864];
const routeCam=[-122.929,49.049,2.30,905];
const keys=[
  [0,overview],[q.schoolDay,[-122.934,49.048,2.27,897]],
  [q.homeWA+.35,[-122.946,49.047,2.34,902]],[q.highSchool,[-122.946,49.047,2.34,902]],
  [q.alsoWA,overview],[q.point,overview],[q.point+.82,closeup],
  [q.area+.5,[-123.056,48.9945,10.75,906]],[q.tip+.52,[-123.055,48.9955,10.38,908]],
  [q.vancouver+.22,locator],[q.parallel-.01,locator],
  [q.parallel,[-123.057,48.996,7.2,897]],[q.straight,[-123.057,48.996,8.65,897]],
  [q.coast,[-123.057,48.993,9.18,907]],[q.watch,closeup],
  [q.watch+.94,routeCam],[q.south,[-122.926,49.048,2.28,905]],
  [q.bell,routeCam],[q.dayTotal+.4,overview],[q.total,overview],
  [q.street-.01,overview],[q.street,border],[q.boundary,[-123.066,49.0052,15.4,857]],
  [q.ditch,[-123.068,49.0032,16.7,866]],[q.queue,[-123.068,49.0032,16.7,866]],
  [q.tomorrow-.01,border],[q.tomorrow,[-123.038,49.025,3.7,906]],[q.kids+.3,overview],[q.clocking+.5,overview]
];
export function camera(t) {
  let i=0; while(i+1<keys.length&&keys[i+1][0]<=t)i++;
  const [a,k]=keys[i],[b,l]=keys[Math.min(i+1,keys.length-1)];
  const v=b>a?smooth(ramp(t,a,b)):0;
  // Log interpolation keeps the zoom speed perceptually even.
  const lon=mix(k[0],l[0],v), lat=mix(k[1],l[1],v), z=Math.exp(mix(Math.log(k[2]),Math.log(l[2]),v));
  const [bx,by]=base([lon,lat]), tx=510-z*bx, ty=mix(k[3],l[3],v)-z*by;
  return {lon,lat,z,tx,ty,p:(lon,lat)=>{const [x,y]=base([lon,lat]);return [x*z+tx,y*z+ty];}};
}
const poly=(p)=>p.map(([x,y],i)=>`${i?'L':'M'}${f(x)} ${f(y)}`).join('');
export function basemap(cam,paper=false,cut=1) {
  const {tx,ty,z,p}=cam, g=z>6.2&&cam.lon< -123.002?close:wide;
  const ocean=paper?'#b6ceca':C.ocean, field=paper?'#e9dbba':'#28504d', us=paper?'#dbbc85':'#4d6558';
  const edge=paper?'#788e84':'#8aada1';
  const sweepX=(mix(W+5,Math.max(-10,p(-123.319,lat0)[0]),cut)-tx)/z;
  const clipSouth=cut<1?'clip-path="url(#surveyCut)"':'';
  let s=rect(0,0,W,H,ocean)+`<defs><path id="land" d="${g.land}"/><path id="point" d="${g.point}"/><clipPath id="surveyCut"><rect x="${f(sweepX)}" y="-1500" width="6000" height="3000"/></clipPath></defs>`;
  s+=group(`<use xlink:href="#land" fill="none" stroke="${paper?'#a0bcb6':'#193b46'}" stroke-width="${f(34/z)}" stroke-linejoin="round"/>
    <use xlink:href="#land" fill="none" stroke="${paper?'#a8c3bb':'#254752'}" stroke-width="${f(15/z)}" stroke-linejoin="round"/>
    <use xlink:href="#land" fill="${field}" fill-rule="evenodd" stroke="${edge}" stroke-width="${f(2.5/z)}"/>
    <path d="${g.washington}" fill="${us}" fill-rule="evenodd" ${clipSouth}/><path d="${g.road}" fill="none" stroke="${paper?'#aa9b7e':'#678379'}" stroke-width="${f(1.8/z)}" opacity=".59"/>
    <use xlink:href="#point" ${clipSouth} fill="${paper?'#df8459':'#d3ad57'}" stroke="${paper?'#ae5738':'#ffe196'}" stroke-width="${f(2.6/z)}"/>`,
    `transform="translate(${f(tx)} ${f(ty)}) scale(${z.toFixed(6)})"`);
  // Geographic graticule stays attached to the projection while the camera moves.
  const step=z>6?.02:.10, grid=paper?'#476a6e':'#aacdc6'; let lines='';
  for(let i=Math.floor((cam.lon-.65)/step); i<=Math.ceil((cam.lon+.65)/step);i++){
    const [x]=p(i*step,cam.lat); if(x>0&&x<W) lines+=`M${f(x)} 0v${H}`;
  }
  for(let i=Math.floor((cam.lat-.54)/step);i<=Math.ceil((cam.lat+.54)/step);i++){
    const [,y]=p(cam.lon,i*step); if(y>0&&y<H) lines+=`M0 ${f(y)}h${W}`;
  }
  return s+stroke(lines,grid,1.5,'opacity=".20" stroke-dasharray="3 6"')+rect(0,0,W,H,'url(#screen)');
}
export function boundary(cam,fraction=1,paper=false,showLabel=true) {
  const [gx,y]=cam.p(-123.319,lat0), left=Math.max(-10,gx), x=mix(W+5,left,clamp(fraction));
  const d=`M${W+5} ${f(y)}H${f(x)}`, c=paper?'#ad422c':C.red;
  return stroke(d,c,13,'opacity=".16"')+stroke(d,c,3.6)
    +(fraction<1?circ(x,y,7,c):'')
    +(showLabel&&fraction>.6?pill(69,y-50,'49° N',paper?'#8e3c2a':'#603e36',C.white,23,112):'');
}
export const HOME=[-123.0626,48.9861], SCHOOL=[-122.7415,48.9929];
const ll=[HOME,[-123.0673,48.9861],[-123.0673,lat0],[-123.0664,49.0067],[-123.0673,49.0261],[-123.0668,49.0442],[-123.0562,49.0553],[-123.0561,49.0916],[-123.0555,49.1086],[-123.0301,49.0983],[-123.0056,49.0933],[-122.9557,49.0921],[-122.8941,49.0941],[-122.8452,49.0908],[-122.8363,49.086],[-122.7995,49.0583],[-122.7686,49.0322],[-122.7585,49.018],[-122.75495,lat0],[-122.7526,48.995],[-122.7421,48.9948],SCHOOL];
const pts=ll.map(base), lengths=[0];
for(let i=1;i<pts.length;i++) lengths.push(lengths[i-1]+Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]));
const stops=lengths.map(x=>x/lengths.at(-1));
export const gate1=stops[2], gate2=stops[18];
function routeAt(v){
  v=clamp(v);let i=1;while(i<stops.length-1&&v>stops[i])i++;
  const u=(v-stops[i-1])/(stops[i]-stops[i-1]);const a=pts[i-1],b=pts[i];
  return {xy:[mix(a[0],b[0],u),mix(a[1],b[1],u)],i,angle:Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI};
}
export function routeFraction(t) {
  const ks=[[q.watch,0],[q.north+.05,gate1],[q.bay,.37],[q.south,.77],[q.south+.76,gate2],[q.miles,1],
    [q.bell,1],[q.reverse-.05,gate2],[q.reverse+.78,.34],[q.dayTotal-.04,gate1],[q.dayTotal+.25,0]];
  let i=0; while(i+1<ks.length&&ks[i+1][0]<=t)i++;
  const [a,v]=ks[i],[b,w]=ks[Math.min(i+1,ks.length-1)];return b>a?mix(v,w,ramp(t,a,b)):v;
}
export function busIcon(x,y,angle,scale=1) {
  return group(rect(-29,-15,58,30,C.ink,8)+rect(-25,-12,51,24,C.gold,6)
    +rect(11,-10,6,20,'#30535a',2)+rect(-19,-8,24,3,'#ab8133',1)+rect(-19,5,24,3,'#ab8133',1)
    +rect(-15,-3,10,6,'#fff0b5',2)+rect(22,-9,3,4,C.white,1)+rect(22,5,3,4,C.white,1),
    `transform="translate(${f(x)} ${f(y)}) rotate(${f(angle)}) scale(${scale})"`);
}
export function route(cam,t,v,{reverse=false,icon=true,ghostOnly=false}={}) {
  const project=([x,y])=>[cam.tx+x*cam.z,cam.ty+y*cam.z];
  const all=pts.map(project), pos=routeAt(v), xy=project(pos.xy);
  const trail=reverse?[xy,...all.slice(pos.i)]:[...all.slice(0,pos.i),xy];
  const d=poly(all), cut=poly(trail);
  let s=stroke(d,C.ink,11,'opacity=".76"')+stroke(d,'#d8e1ce',3.2,`stroke-dasharray="7 11" stroke-dashoffset="${f(-t*14)}" opacity=".84"`);
  if(!ghostOnly)s+=stroke(cut,C.gold,14,'opacity=".20"')+stroke(cut,C.gold,6);
  // Direction markers travel on the vector path; the afternoon really runs backward.
  for(const at of [.24,.53,.76]){
    const a=routeAt(at),[x,y]=project(a.xy);
    if(!ghostOnly&&(reverse?at>v+.035:at<v-.035))s+=group(stroke('M-6 -6l7 6-7 6',C.ink,7)+stroke('M-6 -6l7 6-7 6',C.gold,3.5),`transform="translate(${f(x)} ${f(y)}) rotate(${f(a.angle+(reverse?180:0))})"`);
  }
  const mark=(p,col)=>circ(...p,10,C.ink,`stroke="${col}" stroke-width="4"`);
  s+=mark(all[0],C.gold)+mark(all.at(-1),C.mint);
  if(icon)s+=busIcon(...xy,pos.angle+(reverse?180:0),1.13);
  return s;
}
export function pin(cam,lon,lat,txt,{side=1,dy=54,col=C.gold,wide,alpha=1}={}) {
  const [x,y]=cam.p(lon,lat), w=wide??(txt.length*15+35), endX=clamp(x+side*32,64,904), endY=y+dy;
  const boxX=clamp(endX-(side<0?w:0),65,914-w), attach=clamp(endX,boxX+10,boxX+w-10);
  return group(stroke(`M${f(x)} ${f(y)}L${f(attach)} ${f(endY)}`,C.ink,6)+stroke(`M${f(x)} ${f(y)}L${f(attach)} ${f(endY)}`,col,2.5)
    +circ(x,y,8,C.ink,`stroke="${col}" stroke-width="3"`)+pill(boxX,endY-20,txt,C.ink,col,24,w),`opacity="${f(alpha)}"`);
}
export function routeLabels(cam,{home='POINT ROBERTS',school='BLAINE',alpha=1}={}) {
  const [bx,by]=cam.p(-122.909,49.039);
  return group(text(bx,by,'Boundary Bay',31,'#b3d1ce',{space:1,anchor:'middle'})
    +pin(cam,...HOME,home,{side:1,dy:74,wide:home.length>14?252:208})
    +pin(cam,...SCHOOL,school,{side:-1,dy:66,wide:school.length>9?230:132,col:C.mint}),`opacity="${f(alpha)}"`);
}
export function northScale(cam,paper=false) {
  const col=paper?C.darkMute:C.mute, km=cam.z>5?1:5;
  const w=km*1000/(111.195/CY)*cam.z;
  // 1000 base units = one longitude degree at 49° N.
  return group(stroke(`M70 1234v8h${f(w)}v-8`,col,2)+micro(70,1271,`${km} KM`,col,20)
    +stroke('M991 1215v-34m-8 11 8-12 8 12',col,2.5)+text(991,1171,'N',23,col,{anchor:'middle'}),'opacity=".88"');
}
export function pointOutline(cam,paper=false){
  return group(`<use xlink:href="#point" fill="none" stroke="${paper?'#ab402a':C.gold}" stroke-width="${f(5/cam.z)}"/>`,
    `transform="translate(${f(cam.tx)} ${f(cam.ty)}) scale(${cam.z.toFixed(6)})"`);
}
