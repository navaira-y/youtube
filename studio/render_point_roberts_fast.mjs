#!/usr/bin/env node
/** 1080p30 native D3/SVG production render. A single bounded frame pipe; no PNG farm.
 * node studio/render_point_roberts_fast.mjs [--still SECONDS output.png]
 * FFmpeg and ffprobe must be on PATH (or set FFMPEG / FFPROBE).
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {spawn,spawnSync} from 'node:child_process';
import {once} from 'node:events';
import {Resvg} from '@resvg/resvg-js';
import {frameSvg} from './point_roberts/art.mjs';
import {dir,timeline,fontPaths,W,H} from './point_roberts/layout.mjs';

const self=fileURLToPath(import.meta.url), studio=path.dirname(self);
const ff=process.env.FFMPEG||'ffmpeg', probe=process.env.FFPROBE||'ffprobe';
const env={...process.env,RAYON_NUM_THREADS:'1',UV_THREADPOOL_SIZE:'1',OMP_NUM_THREADS:'1',MALLOC_ARENA_MAX:'2'};
const {fps,frames}=timeline, duration=frames/fps;
const opts={font:{loadSystemFonts:false,fontFiles:fontPaths,defaultFontFamily:'Space Grotesk'},logLevel:'error'};
const raster=i=>new Resvg(frameSvg(i),opts).render();
function run(exe,args,options={}) {
  const r=spawnSync(exe,args,{env,stdio:'inherit',...options});
  if(r.error)throw r.error;
  if(r.status!==0)throw new Error(`${path.basename(exe)} exited ${r.status??r.signal}`);
  return r;
}
function inspect(file){
  const r=run(probe,['-v','error','-show_streams','-show_format','-of','json',file],{stdio:['ignore','pipe','inherit'],encoding:'utf8'});
  return JSON.parse(r.stdout);
}
function checkVideo(file,n,withAudio=false){
  const {streams,format}=inspect(file), v=streams.find(s=>s.codec_type==='video'), a=streams.find(s=>s.codec_type==='audio');
  if(v?.codec_name!=='h264'||v.width!==W||v.height!==H||v.pix_fmt!=='yuv420p'||v.avg_frame_rate!==`${fps}/1`||Number(v.nb_frames)!==n)
    throw new Error(`Frame verification failed: ${file}`);
  if(withAudio&&(a?.codec_name!=='aac'||a.channels!==2||Math.abs(Number(a.duration)-duration)>.05||Math.abs(Number(format.duration)-duration)>.05))
    throw new Error(`Master audio or duration mismatch: ${file}`);
  if(withAudio&&[v.color_space,v.color_transfer,v.color_primaries].some(tag=>tag!=='bt709'))
    throw new Error(`Incomplete master color signaling: ${file}`);
}
async function segment(start,end,out){
  if(!(Number.isInteger(start)&&Number.isInteger(end)&&0<=start&&start<end&&end<=frames))throw new Error('Invalid segment');
  const p=spawn(ff,['-nostdin','-y','-v','error','-threads','1','-filter_threads','1','-filter_complex_threads','1',
    '-f','rawvideo','-pix_fmt','rgba','-s:v',`${W}x${H}`,'-framerate',String(fps),'-i','pipe:0','-an',
    '-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','1',
    '-preset','veryfast','-crf','19','-profile:v','high','-g','60','-x264-params','threads=1:lookahead-threads=1:rc-lookahead=8',
    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-video_track_timescale','90000',out],
    {env,stdio:['pipe','ignore','inherit']});
  const ended=once(p,'close');p.stdin.on('error',()=>{}); // handled by write callback / exit status
  try{
    for(let i=start;i<end;i++){
      const pixels=raster(i).pixels;
      // Wait for this frame to enter FFmpeg before allocating the next one.
      await new Promise((resolve,reject)=>p.stdin.write(pixels,err=>err?reject(err):resolve()));
      if(i%8===7)global.gc?.();
    }
    p.stdin.end();const [status]=await ended;if(status!==0)throw new Error(`Encoder exited ${status}`);
  }finally{if(p.exitCode===null&&!p.signalCode)p.kill();}
}
function signature(){
  const hash=createHash('sha256').update(process.version);
  const art=fs.readdirSync(dir+'assets').filter(n=>/\.(jpg|png|geojson)$/.test(n)).sort();
  for(const f of [self,...['art','layout','map','props'].map(n=>path.join(studio,`point_roberts/${n}.mjs`)),
    path.join(studio,'package-lock.json'),dir+'timeline.json',...fontPaths,
    ...art.map(n=>dir+'assets/'+n)])hash.update(fs.readFileSync(f));
  return hash.digest('hex').slice(0,20);
}
function master(){
  const audio=dir+'audio_final.mp3';
  if(Math.abs(Number(inspect(audio).format.duration)-duration)>.09)throw new Error('Master does not match the voice edit');
  const cache=path.join(process.env.PR_CACHE||path.join(os.tmpdir(),'oddstateout-pr'),signature());
  fs.mkdirSync(cache,{recursive:true});const entries=[];
  console.log(`Point Roberts · ${frames} frames · ${duration.toFixed(3)}s · serial, ${cache}`);
  const batch=fps*4;
  for(let start=0;start<frames;start+=batch){
    const end=Math.min(frames,start+batch), name=`${String(start).padStart(5,'0')}-${end}.mp4`,file=path.join(cache,name);
    let good=false;
    if(fs.existsSync(file)){try{checkVideo(file,end-start);good=true;}catch{console.warn(`Rebuilding incomplete segment: ${name}`);}}
    if(!good){
      const tmp=file+'.partial.mp4';
      // A fresh child per four seconds bounds native allocator lifetime, even on a long edit.
      run(process.execPath,['--expose-gc','--max-old-space-size=256',self,'--segment',String(start),String(end),tmp]);
      checkVideo(tmp,end-start);fs.renameSync(tmp,file);
    }
    entries.push(`file '${name}'`);console.log(`${good?'Reused':'Verified'} frames ${start}–${end-1} / ${frames-1}`);
  }
  fs.writeFileSync(path.join(cache,'segments.ffconcat'),'ffconcat version 1.0\n'+entries.join('\n')+'\n');
  const tmp=dir+`.master-${process.pid}.mp4`;
  try{
    run(ff,['-nostdin','-v','error','-y','-threads','1','-filter_threads','1','-f','concat','-safe','1','-i',path.join(cache,'segments.ffconcat'),
      '-threads','1','-i',audio,'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-threads:a','1','-ar','48000',
      '-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',
      '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
      '-t',duration.toFixed(6),'-movflags','+faststart+write_colr','-metadata','title=My bus got stuck in Canada | Point Roberts, Washington | Odd State Out',tmp]);
    checkVideo(tmp,frames,true);fs.renameSync(tmp,dir+'final_short.mp4');
  }finally{fs.rmSync(tmp,{force:true});}
  console.log(`Ready: ${dir}final_short.mp4`);
}
const [action,...args]=process.argv.slice(2);
try{
  if(action==='--cache-key')console.log(signature());
  else if(action==='--segment')await segment(Number(args[0]),Number(args[1]),args[2]);
  else if(action==='--still'){
    const i=Math.round(Number(args[0])*fps);
    if(!Number.isInteger(i)||i<0||i>=frames||!args[1]?.endsWith('.png'))throw new Error('Use --still SECONDS output.png (within the cut)');
    fs.writeFileSync(args[1],raster(i).asPng());
  }else if(!action)master();else throw new Error('Unknown option: '+action);
}catch(e){console.error(e.message);process.exitCode=1;}
