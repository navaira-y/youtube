import {makeScene2D,Node,Img,Rect,Circle,Txt} from '@motion-canvas/2d';
import {Logger,Player,Stage,Vector2,PlaybackState,waitFor} from '@motion-canvas/core';
import manifest from '../puppets/manifest.json';
import timing from './timing.json';
const FPS=12,S=.59,W=960,H=540;
let performers={},props={};
function makePuppet(name){
 const data=manifest[name],root=new Node({x:0,y:250}), body=new Node({}), parts={};root.add(body);
 function part(id,parent=null){let a=data.parts[id],bb=a.bbox,p=a.pivot;let px=(p[0]-data.center)*S,py=(p[1]-data.bottom)*S;let group=new Node({x:px,y:py});let im=new Img({src:'/puppets/'+a.file,x:((bb[0]+bb[2])/2-p[0])*S,y:((bb[1]+bb[3])/2-p[1])*S,width:(bb[2]-bb[0])*S,height:(bb[3]-bb[1])*S});group.add(im);(parent||body).add(group);parts[id]=group;return group;}
 part('leg_l');part('leg_r');
 for(let side of ['l','r']){let upper=part('upper_'+side);let a=data.parts['upper_'+side].pivot,b=data.parts['lower_'+side].pivot;let lowerData=data.parts['lower_'+side],bb=lowerData.bbox;let lower=new Node({x:(b[0]-a[0])*S,y:(b[1]-a[1])*S});lower.add(new Img({src:'/puppets/'+lowerData.file,x:((bb[0]+bb[2])/2-b[0])*S,y:((bb[1]+bb[3])/2-b[1])*S,width:(bb[2]-bb[0])*S,height:(bb[3]-bb[1])*S}));upper.add(lower);parts['lower_'+side]=lower;}
 part('body');let head=part('head');
 let mouth=new Circle({x:(name==='man'?3:0)*S,y:(name==='man'?-52:-28)*S,width:10,height:1,fill:'#4c2523',stroke:'#38221d',lineWidth:1,opacity:0});head.add(mouth);
 let eyeY=name==='man'?-49:-35; let blinkL=new Rect({x:-12,y:eyeY,width:13,height:3,radius:2,fill:'#e6b08c',opacity:0}),blinkR=new Rect({x:12,y:eyeY,width:13,height:3,radius:2,fill:'#e6b08c',opacity:0});head.add(blinkL);head.add(blinkR);
 return {root,body,parts,mouth,blinkL,blinkR};
}
const scene=makeScene2D(function*(view){
 const world=new Node({});view.add(world);world.add(new Img({src:'/design/office_plate.png',width:960,height:540}));
 let shadow1=new Circle({width:170,height:24,x:-180,y:251,fill:'#2d2322',opacity:.22}),shadow2=new Circle({width:170,height:24,x:240,y:251,fill:'#2d2322',opacity:.22});world.add(shadow1);world.add(shadow2);
 let man=makePuppet('man'),woman=makePuppet('woman');world.add(man.root);world.add(woman.root);
 let sandwich=new Img({src:'/puppets/sandwich.png',width:88,height:69,x:-262,y:20});world.add(sandwich);
 // Independent event card becomes an expressive calendar monster.
 let monster=new Node({x:650,y:-80,opacity:0});
 monster.add(new Rect({width:270,height:232,radius:18,fill:'#fff4d9',stroke:'#352a35',lineWidth:8}));monster.add(new Rect({width:270,height:48,y:-92,radius:12,fill:'#e66f61',stroke:'#352a35',lineWidth:7}));
 for(let row=0;row<3;row++)for(let col=0;col<4;col++)monster.add(new Rect({x:-86+col*57,y:-30+row*40,width:39,height:25,radius:5,fill:['#a0cdb9','#facd76','#e9907f'][(row+col)%3],stroke:'#544849',lineWidth:2}));
 let eyeL=new Circle({x:-54,y:-5,width:44,height:44,fill:'#fff',stroke:'#342a34',lineWidth:5,opacity:0}),eyeR=new Circle({x:54,y:-5,width:44,height:44,fill:'#fff',stroke:'#342a34',lineWidth:5,opacity:0}),pupilL=new Circle({x:-50,y:0,width:13,height:13,fill:'#27202a',opacity:0}),pupilR=new Circle({x:50,y:0,width:13,height:13,fill:'#27202a',opacity:0}),mouth=new Circle({x:0,y:67,width:105,height:20,fill:'#3c2430',opacity:0});for(let item of [eyeL,eyeR,pupilL,pupilR,mouth])monster.add(item);world.add(monster);
 let end=new Node({opacity:0});end.add(new Rect({size:[960,540],fill:'#1d2a3b',opacity:.83}));end.add(new Txt({text:'PROMOTED.',fontFamily:'DejaVu Sans',fontWeight:800,fontSize:72,fill:'#fff0d3',y:-135}));end.add(new Txt({text:'ORGANIZER: SANDWICH',fontFamily:'DejaVu Sans',fontWeight:700,fontSize:30,fill:'#ffc861',y:158}));let endSandwich=new Img({src:'/puppets/sandwich.png',width:260,height:210,y:3});end.add(endSandwich);view.add(end);
 performers={man,woman};props={world,shadow1,shadow2,sandwich,monster,eyeL,eyeR,pupilL,pupilR,mouth,end,endSandwich};yield* waitFor(120);
});scene.name='quick-meeting';
const project={name:'the-quick-meeting',scenes:[scene],logger:new Logger(),variables:{},experimentalFeatures:false};const player=new Player(project,{fps:FPS,size:new Vector2(W,H)});player.deactivate();const stage=new Stage();stage.configure({size:new Vector2(W,H),resolutionScale:1});document.body.style.margin='0';document.body.appendChild(stage.finalBuffer);player.playback.state=PlaybackState.Rendering;await player.playback.recalculate();await player.playback.reset();
const sm=(a,b,x)=>{x=Math.max(0,Math.min(1,x));x=x*x*(3-2*x);return a+(b-a)*x};
function voice(name,t){for(const l of timing.lines)if(l.speaker===name&&t>=l.start&&t<l.end){return l.levels[Math.min(l.levels.length-1,Math.floor((t-l.start)*FPS))]||0}return 0}
function gesture(r,t,speaking,walking,react){let a=r.parts;let v=voice(r===performers.man?'man':'woman',t);let phase=t*8.1;let stride=walking?Math.sin(phase):0;let idle=Math.sin(t*1.8);r.body.y(-Math.abs(stride)*8+idle*1.8);r.body.rotation((walking?stride*3:Math.sin(t*.7)*1.5)+react*8);a.leg_l.rotation(stride*22);a.leg_r.rotation(-stride*22);a.upper_l.rotation((walking?-stride*20:Math.sin(t*2.3)*5)+(speaking?18*Math.sin(t*2.1):3)+react*22);a.upper_r.rotation((walking?stride*20:Math.sin(t*2.0+1)*6)-(speaking?18*Math.sin(t*2.4+.8):3)-react*20);a.lower_l.rotation(walking?Math.max(0,-stride)*14:(speaking?Math.sin(t*3.2)*12:0));a.lower_r.rotation(walking?Math.max(0,stride)*-14:(speaking?Math.sin(t*3.0+1)*-12:0));a.head.rotation(Math.sin(t*1.15)*2+(speaking?Math.sin(t*4)*1.5:0)-react*8);r.mouth.opacity(v>.06?1:0);r.mouth.height(Math.max(2,v*13));let blink=(t%5.3)<.11;r.blinkL.opacity(blink?1:0);r.blinkR.opacity(blink?1:0);}
window.drawAt=async(frame)=>{let t=frame/FPS;await player.playback.seek(frame);let {man,woman}=performers,{world,shadow1,shadow2,sandwich,monster,eyeL,eyeR,pupilL,pupilR,mouth,end,endSandwich}=props;
 let manX=t<3?sm(-610,-190,t/3):t<23?-190:t<26?sm(-190,-105,(t-23)/3):t<47?-105:t<50?sm(-105,-190,(t-47)/3):t<74?-190:t<79?sm(-190,-275,(t-74)/5):t<103?-275:t<112?sm(-275,-390,(t-103)/9):-390;
 let womanX=t<10?650:t<13?sm(650,230,(t-10)/3):t<20?230:t<23?sm(230,90,(t-20)/3):t<28?90:t<31?sm(90,260,(t-28)/3):t<35?260:t<38?sm(260,100,(t-35)/3):t<44?100:t<48?sm(100,230,(t-44)/4):t<74?230:t<79?sm(230,330,(t-74)/5):t<103?330:t<112?sm(330,420,(t-103)/9):420;
 man.root.x(manX);woman.root.x(womanX);shadow1.x(manX);shadow2.x(womanX);woman.root.opacity(t<9.8?0:1);
 let mw=t<3||(t>=23&&t<26)||(t>=47&&t<50)||(t>=74&&t<79)||(t>=103&&t<112),ww=(t>=10&&t<13)||(t>=20&&t<23)||(t>=28&&t<31)||(t>=35&&t<38)||(t>=44&&t<48)||(t>=74&&t<79)||(t>=103&&t<112);let mr=t>=74&&t<104?1:0,wr=t>=82&&t<104?.65:0;gesture(man,t,voice('man',t)>.04,mw,mr);gesture(woman,t,voice('woman',t)>.04,ww,wr);
 // Sandwich changes hands, is interviewed, then escapes the calendar.
 if(t<35){sandwich.x(manX-110);sandwich.y(57+Math.sin(t*2)*3);sandwich.width(86);sandwich.height(65)}else if(t<72){sandwich.x(sm(manX-110,-10,(t-35)/2));sandwich.y(135+Math.sin(t*1.7)*3);sandwich.width(100);sandwich.height(76)}else{sandwich.x(sm(-10,0,(t-72)/4)+Math.sin(t*3)*4);sandwich.y(sm(135,44,(t-72)/4));sandwich.width(100);sandwich.height(76)}
 sandwich.rotation(t>74&&t<109?Math.sin(t*7)*7:Math.sin(t*1.8)*2);sandwich.opacity(t<114?1:0);
 // Calendar grows into the antagonist and chases both actors.
 if(t<74){monster.opacity(0)}else{monster.opacity(1);let x=t<79?sm(600,0,(t-74)/5):t<103?Math.sin(t*.9)*35:t<113?sm(0,0,(t-103)/10):0;monster.x(x);monster.y(t<79?sm(-100,-25,(t-74)/5):-25+Math.sin(t*2)*8);monster.scale(t<79?sm(.2,.85,(t-74)/5):t<103?.85:t<113?sm(.85,2.3,(t-103)/10):2.3);monster.rotation(Math.sin(t*2.6)*4);let a=sm(0,1,(t-78)/2);for(const n of [eyeL,eyeR,pupilL,pupilR,mouth])n.opacity(a);mouth.height(25+Math.abs(Math.sin(t*5))*45)}
 // Subtle camera moves follow the action; transitions are continuous.
 let focusMan=(t>=4&&t<9)||(t>=50&&t<58);let focusWoman=(t>=14&&t<19)||(t>=39&&t<43)||(t>=63&&t<70);let focus=focusMan?manX:focusWoman?womanX:0;let close=(focusMan||focusWoman)?1.25:1;let zoom=t>=74&&t<104?.92:t>=104&&t<114?sm(.92,1.05,(t-104)/10):close;
 world.scale(zoom);world.x(-focus*.42+Math.sin(t*.26)*4);end.opacity(t<114?0:sm(0,1,(t-114)/2));endSandwich.rotation(Math.sin(t*3)*4);
 await stage.render(player.playback.currentScene,player.playback.previousScene);return true};window.ready=true;await window.drawAt(1);
