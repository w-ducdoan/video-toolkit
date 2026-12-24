/* Shared by every look: timing, easing, transforms, poses and shot registration.
   A frame is drawn from the time T alone, so any moment can be drawn on its own.
   Y is the ground line. Angles are in degrees. */
const Y=1360;
let c,T=0;const IMG={};
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),lerp=(a,b,k)=>a+(b-a)*k;
const eo=x=>1-Math.pow(1-x,3),ei=x=>x*x*x,lin=x=>x,eio=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2,back=x=>1+2.6*Math.pow(x-1,3)+1.6*Math.pow(x-1,2);
const bnc=x=>{const n=7.5625,d=2.75;if(x<1/d)return n*x*x;if(x<2/d)return n*(x-=1.5/d)*x+.75;if(x<2.5/d)return n*(x-=2.25/d)*x+.9375;return n*(x-=2.625/d)*x+.984375};
/* p(t0, length, easing): progress 0..1 of a move that starts at t0 */
const p=(t0,d=.35,e=eo)=>e(clamp((T-t0)/d));
const TAU=Math.PI*2,rad=a=>a*Math.PI/180;
/* g(x, y, scale, angle, fn, opacity): run fn in its own moved, turned and scaled space */
function g(x,y,k,rot,fn,op=1){if(op<=.003||!k)return;c.save();c.globalAlpha*=op;c.translate(x,y);c.rotate(rad(rot));c.scale(k,Math.abs(k));fn();c.restore()}
const PC=new Map();function P2(d){let q=PC.get(d);if(!q){q=new Path2D(d);if(PC.size>4000)PC.clear();PC.set(d,q)}return q}
const LC=new Map();function len(d){let l=LC.get(d);if(l==null){const e=document.createElementNS("http://www.w3.org/2000/svg","path");e.setAttribute("d",d);l=e.getTotalLength();LC.set(d,l)}return l}
/* ---------- poses for man() ---------- */
const STAND={la:[-72,-215,-66,-150],ra:[72,-215,66,-150],ll:[-24,-76,-26,-14],rl:[24,-76,26,-14],lean:0,hd:0};
const po=o=>Object.assign({},STAND,o);
const HIPS=po({la:[-98,-226,-56,-178],ra:[98,-226,56,-178]}),SHRUG=po({la:[-98,-234,-142,-292],ra:[98,-234,142,-292]}),SCR=po({ra:[96,-326,40,-394],hd:6}),
 POINT=po({ra:[106,-284,178,-294]}),REACH=po({ra:[108,-262,172,-280]}),CROSS=po({la:[-86,-226,16,-212],ra:[86,-226,-16,-238]}),POCK=po({la:[-94,-222,-78,-160],ra:[94,-222,78,-160]}),
 HOLD=po({la:[-40,-214,60,-196],ra:[90,-222,112,-196]}),TIRED=po({lean:40,la:[-34,-214,30,-168],ra:[66,-222,62,-160],hd:14,ll:[-34,-80,-40,-14],rl:[30,-78,34,-14]}),
 KICK0=po({rl:[-6,-84,-70,-58],lean:4,la:[-90,-250,-130,-216],ra:[90,-250,130,-216]}),KICK1=po({rl:[62,-108,136,-86],lean:-10,la:[-96,-262,-146,-262],ra:[86,-236,120,-190]}),
 STOP=po({ra:[92,-250,122,-326],la:[-90,-226,-56,-176]}),TIP=po({ra:[100,-330,72,-398],hd:-4}),UP=po({ra:[98,-330,112,-420]}),LEFTP=po({la:[-106,-284,-178,-294]});
function mx(a,b,k){if(k<=0)return a;if(k>=1)return b;const o={};for(const n of["la","ra","ll","rl"])o[n]=a[n].map((v,i)=>lerp(v,b[n][i],k));o.lean=lerp(a.lean,b.lean,k);o.hd=lerp(a.hd,b.hd,k);return o}
function gait(ph,A,B,lean,arm){const leg=(q,hx)=>{const a=rad(A)*Math.sin(q),k=[hx+74*Math.sin(a),-150+74*Math.cos(a)],b=a-rad(B)*Math.max(0,Math.cos(q-.5));return[k[0],k[1],k[0]+62*Math.sin(b),k[1]+62*Math.cos(b)]};
 const l=leg(ph,-14),r=leg(ph+Math.PI,14),s=-14-Math.max(l[3],r[3]);const ar=(q,x,d)=>{const a=rad(arm)*Math.sin(q);const e=[x+72*Math.sin(a),-282+72*Math.cos(a)],b=a+rad(arm*1.1);return[e[0],e[1],e[0]+66*Math.sin(b),e[1]+66*Math.cos(b)]};
 return{la:ar(ph+Math.PI,-46),ra:ar(ph,46),ll:l,rl:r,lean,hd:0,dy:s}}
const walk=ph=>gait(ph,24,44,2,20),run=ph=>gait(ph,50,92,13,52);
/* a person walking in from x0 to x1: const [x, pose] = inWalk(start, x0, x1, seconds); pose is null once they arrive */
const inWalk=(s,x0,x1,d)=>{if(x0>1080)x0+=EDGE[1];if(x0<0)x0-=EDGE[0];const t=clamp((T-s)/d);return[lerp(x0,x1,t),t<1?walk(t*d*13):null]};
/* a small hop */
const jump=(t0,h=26,d=.35)=>{const k=clamp((T-t0)/d);return-h*4*k*(1-k)};
/* ---------- shots ----------
   shot({say, head, note, draw(s, w, e), sounds(s, w), join, small, pop})
     say    first words of the line this shot starts on, in script order
     head   headline text, or a list of [spoken word or null, text] to change it mid-shot
     note   the source or "example" line
     draw   draws the picture. s = start time, e = end time, w("word", offset) = when a word is spoken
     sounds list of [time, "pop" | "land" | "whoosh"]
     join   "pan" slides or fades to this shot (default), "cut" keeps the same camera move
     small  shrink a tall drawing, for example .93 (night look)
     pop    a spoken word that makes the red headline part bump (first shot, cowboy look) */
const SH=[];
const shot=o=>SH.push({a:o.say,h:Array.isArray(o.head)?o.head:[[null,o.head||""]],note:o.note||"",draw:o.draw,cues:o.sounds,tr:o.join||"pan",sm:o.small,pop:o.pop});
/* the short form used by older projects */
const S=(a,h,note,draw,cues,tr="pan")=>SH.push({a,h,note,draw,cues,tr});
