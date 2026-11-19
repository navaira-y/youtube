// Shared drawing primitives for the late-slip cut. Native 1080 × 1920.
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';

export const dir=fileURLToPath(new URL('../../videos/02-point-roberts/',import.meta.url));
export const timeline=JSON.parse(fs.readFileSync(dir+'timeline.json'));
export const phrases=timeline.scenes.flatMap(s=>s.groups);
export const cues=Object.fromEntries(phrases.map(g=>[g.key,g.start]));
export const W=1080,H=1920;
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
export const ramp=(t,a,b)=>clamp((t-a)/(b-a));
export const smooth=u=>u*u*(3-2*u);
export const ease=(t,a,b)=>smooth(ramp(t,a,b));
export const mix=(a,b,p)=>a+(b-a)*p;
export const f=x=>+x.toFixed(2);
export const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
export const C={ink:'#282c2a',navy:'#21466b',paper:'#fff4d8',red:'#b33e36',gold:'#ffd15a',cream:'#fff9e9'};
export const group=(s,attr='')=>`<g ${attr}>${s}</g>`;
export const place=(s,x,y,k=1,rot=0)=>group(s,`transform="translate(${f(x)} ${f(y)}) rotate(${f(rot)}) scale(${f(k)})"`);
export const rect=(x,y,w,h,fill,rx=0,op=1)=>`<rect x="${f(x)}" y="${f(y)}" width="${f(Math.max(0,w))}" height="${f(Math.max(0,h))}" rx="${rx}" fill="${fill}" opacity="${f(op)}"/>`;
export const circle=(x,y,r,fill,attr='')=>`<circle cx="${f(x)}" cy="${f(y)}" r="${f(r)}" fill="${fill}" ${attr}/>`;
export const shape=(d,fill,attr='')=>`<path d="${d}" fill="${fill}" ${attr}/>`;
export const stroke=(d,col,width,extra='')=>shape(d,'none',`stroke="${col}" stroke-width="${f(width)}" stroke-linecap="round" stroke-linejoin="round" ${extra}`);
export function type(x,y,str,size,{font='Kalam',weight=700,fill=C.ink,anchor='start',space=0,edge,thick=5}={}){
  const a=`x="${f(x)}" y="${f(y)}" font-family="${font}" font-weight="${weight}" font-size="${size}" text-anchor="${anchor}" letter-spacing="${space}"`,v=esc(str);
  return (edge?`<text ${a} fill="${edge}" stroke="${edge}" stroke-width="${thick}" stroke-linejoin="round">${v}</text>`:'')+`<text ${a} fill="${fill}">${v}</text>`;
}
const assets=new Map();
export function image(name,x,y,w,h,aspect='xMidYMid slice'){
  if(!assets.has(name))assets.set(name,`data:image/${name.endsWith('.png')?'png':'jpeg'};base64,`+fs.readFileSync(dir+'assets/'+name).toString('base64'));
  return `<image x="${f(x)}" y="${f(y)}" width="${f(w)}" height="${f(h)}" xlink:href="${assets.get(name)}" preserveAspectRatio="${aspect}"/>`;
}
export const fontPaths=['Montserrat-Bold.ttf','SpaceGrotesk-Bold.ttf','kalam/Kalam-Bold.ttf','kalam/Kalam-Regular.ttf'].map(n=>fileURLToPath(new URL('../fonts/'+n,import.meta.url)));
export const poly=points=>points.map(([x,y],i)=>`${i?'L':'M'}${f(x)} ${f(y)}`).join('');
export function keys(t,ks){
  let i=0;while(i+1<ks.length&&t>=ks[i+1][0])i++;
  const [a,x]=ks[i],[b,y]=ks[Math.min(i+1,ks.length-1)];return a===b?x:mix(x,y,ramp(t,a,b));
}
