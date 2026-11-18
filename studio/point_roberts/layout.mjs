// All coordinates are native 1080 × 1920. Primary copy lives left of x=888,
// between y=160 and 1508; the remaining area can take the Shorts UI.
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';

export const dir = fileURLToPath(new URL('../../videos/02-point-roberts/', import.meta.url));
export const timeline = JSON.parse(fs.readFileSync(dir+'timeline.json'));
export const cues = Object.fromEntries(timeline.scenes.flatMap(s => s.groups.map(g => [g.key,g.start])));
export const W=1080, H=1920;
export const clamp = (n,a=0,b=1) => Math.min(b,Math.max(a,n));
export const ramp = (t,a,b) => clamp((t-a)/(b-a));
export const smooth = u => u*u*(3-2*u);
export const ease = (t,a,b) => smooth(ramp(t,a,b));
export const mix = (a,b,p) => a+(b-a)*p;
export const f = n => +n.toFixed(2);
export const esc = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
export const C = {ink:'#0b1b20', ocean:'#102a35', paper:'#f0e7cf', white:'#f9f3e5', gold:'#ffcb4c', red:'#ff795c',
                  mint:'#a5dfca', mute:'#aac4c3', darkMute:'#486463', navy:'#112a32'};
export const D = 'Montserrat', S = 'Space Grotesk';
export function text(x,y,str,size,color=C.white,opts={}) {
  const {font=S,weight=700,space=0,anchor='start',opacity=1}=opts;
  return `<text x="${f(x)}" y="${f(y)}" fill="${color}" font-family="${font}" font-size="${size}" font-weight="${weight}" letter-spacing="${space}" text-anchor="${anchor}" opacity="${f(opacity)}">${esc(str)}</text>`;
}
export const micro = (x,y,str,col=C.mute,sz=24,anchor='start') => text(x,y,str,sz,col,{space:2,anchor});
export const rect=(x,y,w,h,fill,rx=0,alpha=1)=>`<rect x="${f(x)}" y="${f(y)}" width="${f(Math.max(w,0))}" height="${f(Math.max(h,0))}" rx="${rx}" fill="${fill}" opacity="${f(alpha)}"/>`;
export const stroke=(d,color,w,extra='')=>`<path d="${d}" fill="none" stroke="${color}" stroke-width="${f(w)}" stroke-linecap="round" stroke-linejoin="round" ${extra}/>`;
export const circ=(x,y,r,fill,extra='')=>`<circle cx="${f(x)}" cy="${f(y)}" r="${f(r)}" fill="${fill}" ${extra}/>`;
export const group=(content,attr='')=>`<g ${attr}>${content}</g>`;
export function pill(x,y,label,bg=C.ink,fg=C.white,sz=25,w) {
  const width=w??(label.length*sz*.62+32);
  return rect(x,y,width,sz+19,bg,3)+text(x+width/2,y+sz+4,label,sz,fg,{anchor:'middle',space:1});
}
export function bracket(x,y,w,h,col) {
  const a=18;
  return stroke(`M${x+a} ${y}h-${a}v${a} M${x+w-a} ${y}h${a}v${a} M${x} ${y+h-a}v${a}h${a} M${x+w} ${y+h-a}v${a}h-${a}`,col,3);
}
export const fontPaths = ['Montserrat-Bold.ttf','Montserrat-ExtraBold.ttf','SpaceGrotesk-Bold.ttf','SpaceGrotesk-Medium.ttf']
  .map(name=>fileURLToPath(new URL('../fonts/'+name,import.meta.url)));
