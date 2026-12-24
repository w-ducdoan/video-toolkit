/* Night look: pale outlines on near-black navy, one lit object at a time.
   Gold = the loan and lenders, blue = the owners, green = growth, red = bad news.
   Shots still say N (ink), WH (paper), G (loan); the functions below decide how each one looks. paper(fn) draws fn as a white sheet. */
const N="#dde3f3",WH="#0a1226",G="#ffb33c",RD="#ff4d2e",M="#8490b5",LT="#16244a",MID="#9aa7d6",LAMP="#34406a",GN="#05b890",BL="#2f9dff";
let PAPER=0,ENT=1;const paper=fn=>{PAPER++;fn();PAPER--};
const EDGE=[110,130];/* how far off screen inWalk() starts people, left and right */
const FILL={[N]:"#14234a",[WH]:"#0a1226",[G]:"#33240f",[RD]:"#34130f",[M]:"#2a3558",[LT]:"#101b38",[MID]:"#22346b",[GN]:"#063a32",[BL]:"#0b2a4e"};
const PF={[N]:"#1b2750",[WH]:"#f3f5fc",[G]:"#ffcb74",[M]:"#7d86a8",[LT]:"#e1e6f4",[MID]:"#4c5a8c",[LAMP]:"#c5cce0"};
const PT={[N]:"#1b2750",[WH]:"#f3f5fc",[M]:"#6d789b",[MID]:"#4c5a8c"},NT={[N]:"#f3f6ff",[WH]:"#f3f6ff",[M]:"#96a2c8",[MID]:"#b7c2e8",[G]:"#ffbe55",[BL]:"#7cc4ff"};
const HOT=new Set([G,RD,GN,BL]);
/* ink(fill, stroke, width) -> [fill colour, line colour, line width] */
const thin=w=>w>=12?w*.6:Math.max(3,w*.56);
function ink(f,s,w){if(PAPER)return[f&&(PF[f]||f),s&&(PF[s]||s),thin(w)];
 if(HOT.has(f)&&s)s=f;else if(f===N&&(!s||s===WH)){s=N;w=6}return[f&&(HOT.has(f)&&!s?f:FILL[f]||f),s,s===WH?w:thin(w)]}
function paint(path,f,s,w,dash){const[a,b,q]=ink(f,s,w);c.lineCap="round";c.lineJoin="round";if(a){c.fillStyle=a;path?c.fill(path):c.fill()}
 if(b){c.strokeStyle=b;const st=()=>path?c.stroke(path):c.stroke();if(dash)c.setLineDash(dash);if(HOT.has(b)&&!PAPER){const o=c.globalAlpha;for(const[z,al]of[[22,.05],[12,.1]]){c.globalAlpha=o*al;c.lineWidth=q+z;st()}c.globalAlpha=o}c.lineWidth=q;st();if(dash)c.setLineDash([])}}
function pa(d,fill,stroke,w=7,dash){paint(P2(d),fill,stroke,w,dash)}
function ln(d,k,w=12,col=N){if(k<=0)return;const L=len(d);pa(d,null,col,w,k>=1?null:[L*k,L*2])}
function re(x,y,w,h,fill,stroke,sw=7,r=0,dash){c.beginPath();if(r)c.roundRect(x,y,w,h,r);else c.rect(x,y,w,h);paint(null,fill,stroke,sw,dash)}
function ci(x,y,r,fill,stroke,sw=7){c.beginPath();c.arc(x,y,Math.max(0,r),0,TAU);paint(null,fill,stroke,sw)}
const FF=(s,f)=>`700 ${(f==="S"?s*.8:s<=40?Math.max(s*.8,25):s*.76).toFixed(1)}px Mont`;
function tx(x,y,s,size=40,col=N,al="center",f="F"){c.font=FF(size,f);c.fillStyle=(PAPER?PT:NT)[col]||col;c.textAlign=al;c.textBaseline="alphabetic";c.fillText(PAPER?s:s.toUpperCase(),x,y)}
const tw=(s,size,f="F")=>{c.font=FF(size,f);return c.measureText(PAPER?s:s.toUpperCase()).width};
/* im: a picture from media/. On the dark ground "name-w.png" (a white version) is used when there is one. logo: the picture, or the name in plain type */
const pic=n=>{const a=IMG[n+"-w"],b=IMG[n];return!PAPER&&a&&a.width?a:b&&b.width?b:null};
function im(n,x,y,w,h){const i=pic(n);if(!i)return;const k=Math.min(w/i.width,h/i.height),a=i.width*k,b=i.height*k;c.drawImage(i,x+(w-a)/2,y+(h-b)/2,a,b)}
const logo=(n,x,y,w,h)=>{if(pic(n))return im(n,x,y,w,h);let z=h;while(tw(n,z)>w&&z>12)z-=2;tx(x+w/2,y+h/2+z*.27,n,z)};
function halo(x,y,r,col=G,a=.3){const q=c.createRadialGradient(x,y,0,x,y,r),h=col+Math.round(a*255).toString(16).padStart(2,"0");q.addColorStop(0,h);q.addColorStop(.45,col+Math.round(a*110).toString(16).padStart(2,"0"));q.addColorStop(1,col+"00");c.fillStyle=q;c.fillRect(x-r,y-r,2*r,2*r)}
/* draws fn as one flat picture, then shows it at strength op, so faded people never look see-through */
const LAY=[];let LV=0;function layer(fn,op){if(op<=.003)return;if(op>=.995)return fn();const pc=c,W=pc.canvas.width,H=pc.canvas.height,m=pc.getTransform(),ga=pc.globalAlpha;let L=LAY[LV];if(!L||L.canvas.width!==W||L.canvas.height!==H){const e=document.createElement("canvas");e.width=W;e.height=H;L=LAY[LV]=e.getContext("2d")}LV++;L.setTransform(1,0,0,1,0,0);L.globalAlpha=1;L.setLineDash([]);L.clearRect(0,0,W,H);L.setTransform(m);c=L;fn();c=pc;LV--;c.save();c.setTransform(1,0,0,1,0,0);c.globalAlpha=ga*op;c.drawImage(L.canvas,0,0);c.restore()}
/* light falling on a person from above */
function spot(x,k=1){if(k<=0)return;c.save();c.globalAlpha*=k;const q=c.createLinearGradient(0,Y-770,0,Y);q.addColorStop(0,"#ffe3a800");q.addColorStop(.25,"#ffe3a824");q.addColorStop(1,"#ffe3a80d");c.fillStyle=q;c.beginPath();c.moveTo(x-40,Y-770);c.lineTo(x+40,Y-770);c.lineTo(x+215,Y);c.lineTo(x-215,Y);c.fill();c.beginPath();c.ellipse(x,Y,215,17,0,0,TAU);c.fillStyle="#ffe3a81f";c.fill();c.restore()}
function card(n,x,y,w,h,op=1,k=1){g(x+w/2,y+h/2,k,0,()=>{re(-w/2,-h/2,w,h,WH,M,6,12);logo(n,-w/2+24,-h/2+20,w-48,h-40)},op)}
function pill(x,y,s,op=1,col=N,tc=WH,size=32){const w=tw(s,size)+56,k=HOT.has(col)?col:col===N?N:M;g(x,y,1,0,()=>{re(-w/2,-32,w,64,HOT.has(k)?k:WH,k,6,16);tx(0,size*.28,s,size,k===N?WH:k)},op)}
/* ---------- people ---------- */
const BODY="#0b1426",HAIR="#17264d";
function limb(x0,y0,a,w){const q=new Path2D(`M${x0},${y0} L${a[0].toFixed(1)},${a[1].toFixed(1)} L${a[2].toFixed(1)},${a[3].toFixed(1)}`);c.lineCap=c.lineJoin="round";c.strokeStyle=N;c.lineWidth=w+3;c.stroke(q);c.strokeStyle=BODY;c.lineWidth=w-5;c.stroke(q)}
const HAT1="M-92,-372 C-70,-352 -40,-388 0,-388 C40,-388 70,-352 92,-372 C84,-336 40,-346 0,-346 C-40,-346 -84,-336 -92,-372 Z",HAT2="M-46,-376 C-50,-430 -34,-452 -16,-446 C-6,-442 6,-442 16,-446 C34,-452 50,-430 46,-376 Z",HAT3="M-46,-386 C-20,-396 20,-396 46,-386 L45,-373 C20,-383 -20,-383 -45,-373 Z",HAIRP="M-43,-362 C-46,-410 46,-414 43,-362 C30,-384 -4,-374 -20,-386 C-24,-376 -36,-372 -43,-362 Z";
/* man(x, y, scale, pose, options, opacity). options: hat, tie (colour), hair "bob", skirt, rh / lh = draws something held in a hand, tip = hat lift 0..1 */
function man(x,y,k,pose,o={},op=1){const q=pose,br=Math.sin(T*2.4+x)*1.6;layer(()=>g(x,y,k,0,()=>{if(q.dy)c.translate(0,q.dy);
 for(const[l,hx]of[[q.ll,-20],[q.rl,20]]){limb(hx,-150,l,38);pa(`M${(l[2]-19).toFixed(1)},${(l[3]+14).toFixed(1)} h52 v-6 q-8,-15 -32,-17 h-20 z`,BODY,N,7)}
 c.save();c.translate(0,-150);c.rotate(rad(q.lean));c.translate(0,150+br);
 const hand=(a,f)=>{ci(a[2],a[3],16,BODY,N,7);if(f){c.save();c.translate(a[2],a[3]);f();c.restore()}};
 limb(-46,-282,q.la,30);hand(q.la,o.lh);
 pa(o.skirt?"M-54,-290 Q-52,-312 -28,-314 L28,-314 Q52,-312 54,-290 L44,-200 L66,-112 L-66,-112 L-44,-200 Z":"M-58,-290 Q-56,-312 -30,-314 L30,-314 Q56,-312 58,-290 L48,-136 L-48,-136 Z",BODY,N,7);
 pa("M-25,-313 L0,-226 L25,-313",FILL[LT],N,6);if(!o.skirt){pa("M-7,-306 L7,-306 L10,-262 L0,-242 L-10,-262 Z",o.tie||BODY,o.tie?null:N,5);pa("M0,-226 V-138 M20,-262 h20",null,N,5)}
 c.save();c.translate(0,-320);c.rotate(rad(q.hd));c.translate(0,320);
 if(o.hair==="bob")pa("M-52,-318 C-66,-430 66,-430 52,-318 Z",HAIR,N,7);
 ci(0,-358,42,BODY,N,7);
 if(o.hat){const u=o.tip||0;if(u>.02)pa(HAIRP,HAIR,N,7);c.save();c.translate(18*u,-12-26*u);c.rotate(rad(10*u));pa(HAT2,HAIR,N,7);pa(HAT3,G);pa(HAT1,HAIR,N,7);c.restore()}
 else if(o.hair==="bob")pa("M-43,-352 C-46,-410 46,-414 43,-352 C24,-380 0,-384 -43,-352 Z",HAIR,N,7);
 else pa(HAIRP,HAIR,N,7);
 c.restore();limb(46,-282,q.ra,30);hand(q.ra,o.rh);c.restore()}),op)}
/* ---------- things ---------- */
/* name sign: a picture from media/ or plain text */
const sign=(n,x,y,k=1,op=1)=>g(x,y,k,0,()=>{re(-150,-42,300,84,WH,N,7,8);logo(n,-125,-27,250,54)},op);
/* bld(x, y, {w, rows, cols, fh = floor height, lit 0..1, name = sign text or null, sign = sign size, from = first floor drawn as new}) */
function bld(x,y,o={}){let{w=330,rows=7,cols=4,fh=74,lit=1,name=CFG.company,k=1,op=1,sign:big=1,from=99}=o;lit*=ENT;g(x,y,k,0,()=>{const h=rows*fh+110;re(0,-h,w,h,N,N,8);const cw=(w-40)/cols;
 for(let r=0;r<Math.ceil(rows);r++){const a=clamp(rows-r);if(a<.55)continue;for(let q=0;q<cols;q++){const on=(r*cols+((q*3)%cols))/(Math.ceil(rows)*cols)<lit,wx=20+q*cw+7,wy=-110-(r+1)*fh+20,ww=cw-14,wh=fh-42;c.beginPath();c.rect(wx,wy,ww,wh);if(on){c.fillStyle=r>=from?"#19c79d":"#e3a23a";c.fill()}else{c.fillStyle="#0c1734";c.fill();c.strokeStyle="#34467c";c.lineWidth=3;c.stroke()}}}
 re(w/2-36,-88,72,88,WH,N,6);pa(`M${w/2},-88 V0`,null,N,5);if(name)sign(name,w/2,-h-42,big)},op)}
const ghost=(x,y,w,h,k=1,op=1)=>{if(k<=0)return;c.save();c.globalAlpha*=op;c.beginPath();c.rect(x-10,y-h*k-10,w+20,h*k+20);c.clip();re(x,y-h,w,h,null,M,7,0,[16,14]);c.restore()};
function ball(x,y,r,label,rot=0,sub,fs){halo(x,y,r*1.75,G,.34);g(x,y,1,0,()=>{const q=c.createRadialGradient(-r*.3,-r*.35,r*.1,0,0,r);q.addColorStop(0,"#5a3f14");q.addColorStop(1,"#1d1407");c.beginPath();c.arc(0,0,r,0,TAU);c.fillStyle=q;c.fill();c.beginPath();c.arc(0,0,r,0,TAU);paint(null,null,G,10);c.save();c.rotate(rad(rot));for(const[a,z]of[[.76,0],[.86,.25],[.64,2.6]]){c.beginPath();c.arc(0,0,r*a,z+1.7,z+2.7);c.strokeStyle="#ffb33c66";c.lineWidth=4;c.lineCap="round";c.stroke()}c.restore();if(label)tx(0,(sub?0:.14)*r+(sub?r*.06:0),label,fs||r*.42,G);if(sub)tx(0,r*.36,sub,r*.2,G)})}
function lump(x,y,r,s){halo(x,y,r*2,G,.3);ci(x,y,r,G,N,7);if(s)tx(x,y+r*.3,s,r*.8,G)}
function coin(x,y,r,s="$1",col=WH,op=1){g(x,y,1,0,()=>{ci(0,0,r,col===WH?N:col,N,8);ci(0,0,r-14,null,HOT.has(col)?col:M,5);tx(0,r*.25,s,r*.72,HOT.has(col)?col:N)},op)}
function stack(x,y,n,w,h,col,at){for(let i=0;i<Math.ceil(n);i++){const k=at?p(at(i),.22,ei):1;if(at&&T<at(i))continue;const ww=n-i<1?w*(n-i):w,dr=clamp(y-(i+1)*h-590,0,260);re(x-w/2,y-(i+1)*h-(1-k)*dr,ww,h-6,col===WH?N:col,N,6,12)}}
function tag(x,y,s,o={}){const{w=330,fs=76,tc=N,sub,rot=0,k=1,op=1,col=WH}=o;g(x,y,k,rot,()=>{pa(`M0,0 L60,-70 H${w} V70 H60 Z`,HOT.has(tc)?tc:N,N,8);ci(50,0,12,WH,HOT.has(tc)?tc:N,6);let z=fs;while(tw(s,z)>w-96)z-=2;tx((w+70)/2,sub?12:z*.27,s,z,tc);if(sub)tx((w+70)/2,50,sub,26,tc)},op)}
function key(x,y,k,rot,op=1){g(x,y,k,rot,()=>{halo(40,0,120,G,.3);pa("M30,0 H112 M84,0 V26 M106,0 V26",null,G,13);ci(0,0,30,G,N,10);ci(0,0,9,WH,G,6)},op)}
function glass(x,y,r=78){g(x,y,1,0,()=>{pa(`M${r*.72},${r*.72} L${r*1.7},${r*1.7}`,null,N,24);c.beginPath();c.arc(0,0,r,0,TAU);c.fillStyle="#9fc4ff1c";c.fill();ci(0,0,r,null,N,13)})}
function bag(x,y,k=1,s="$",col=G,op=1){if(col===WH)col=BL;g(x,y,k,0,()=>{pa("M-26,-92 L-44,-120 H44 L26,-92 Z",col,N,8);pa("M-26,-92 C-90,-60 -86,0 -50,0 H50 C86,0 90,-60 26,-92 Z",col,N,8);tx(0,-24,s,56,col)},op)}
function kase(x,y,k=1,open=0,lab){g(x,y,k,0,()=>{g(-90,-110,1,-105*open,()=>{re(0,-14,180,24,N,N,7,4)});if(open<.1){pa("M-30,-124 V-146 H30 V-124",null,N,8)}re(-95,-110,190,110,N,N,7,10);pa("M-95,-62 H95",null,N,6);for(const q of[-52,52])re(q-9,-72,18,20,G,null,0,3);if(lab)tx(0,-24,lab,34,WH)})}
function note(x,y,k,rot,op){g(x,y,k,rot,()=>{re(-52,-28,104,56,N,N,6,4);ci(0,0,15,null,N,5);tx(0,8,"$",26)},op)}
function box(x,y,k=1,col=WH,s=""){g(x,y,k,0,()=>{re(-60,-100,120,100,N,N,7,4);re(-14,-100,28,34,WH,N,5);if(s)tx(0,-24,s,34)})}
function drawer(x,y,k,t,op=1,open=1,fn){g(x,y,k,0,()=>{const h=160*open;re(-180,-70-h,360,h+70,WH,N,6);if(open>.1){re(-150,-70-h+28,300,Math.max(0,h-28),LT);c.save();c.beginPath();c.rect(-150,-70-h+28,300,h-28);c.clip();if(fn)fn();c.restore()}re(-180,-70,360,70,N,N,6);tx(0,-24,t,38,WH)},op)}
const web=()=>pa("M-150,-202 L-60,-120 M-150,-160 Q-110,-160 -104,-202 M-150,-128 Q-80,-130 -70,-202",null,M,4);
/* a far-off skyline, barely visible */
const SKY=[[-120,150,300],[60,120,390],[205,170,250],[640,130,340],[800,170,470],[1000,140,300],[1165,170,400]];
function skyline(op=1){c.save();c.globalAlpha*=.5*op;for(const[x,w,h]of SKY){c.beginPath();c.rect(x,Y-h,w,h);c.fillStyle="#040a18";c.fill();c.strokeStyle="#1a2747";c.lineWidth=3;c.stroke();for(let r=0;r<Math.floor(h/62)-1;r++)for(let q=0;q<3;q++){c.fillStyle=(r*7+q*5+x)%9<2?"#5a451f":"#0d1730";c.fillRect(x+18+q*(w-28)/3,Y-h+26+r*62,(w-28)/3-12,22)}}c.restore()}
const lamp=(x,d,y=Y)=>{pa(`M${x},${y} V${y-330} q0,-34 ${34*d},-34 h${20*d}`,null,"#3c4a78",8);halo(x+60*d,y-354,60,G,.35);ci(x+60*d,y-354,11,G)};
function road(y,x0,x1,scroll,dash=1){c.fillStyle="#060e1c";c.fillRect(x0,y,x1-x0,284);pa(`M${x0},${y} H${x1}`,null,N,7);if(dash){c.beginPath();c.moveTo(x0-(scroll%80),y+84);c.lineTo(x1,y+84);c.strokeStyle="#27324c";c.lineWidth=5;c.lineCap="butt";c.setLineDash([46,34]);c.stroke();c.setLineDash([])}}
function street(scroll=0,lamps=1,op=1){c.save();c.globalAlpha*=op;if(lamps>0){skyline(lamps);road(Y,-600,1700,scroll);c.save();c.globalAlpha*=lamps;lamp(0,1);lamp(1080,-1);c.restore()}
 else if(scroll){road(Y,-600,1700,scroll)}else{const q=c.createLinearGradient(-40,0,1120,0);q.addColorStop(0,"#dde3f300");q.addColorStop(.09,N);q.addColorStop(.91,N);q.addColorStop(1,"#dde3f300");c.strokeStyle=q;c.lineWidth=4.5;c.setLineDash([]);c.beginPath();c.moveTo(-40,Y);c.lineTo(1120,Y);c.stroke()}c.restore()}
const lampsScroll=s=>{for(let i=-1;i<4;i++)lamp(i*520-(s%520),1)};
/* bill(x, y, height, unrolled 0..1, {title, sub, total}): a paper bill; draw its height to scale */
function bill(x,y,H,fr=1,o={}){const W=170,top=-H;c.save();c.translate(x,y);let d=`M-${W},${top} H${W} V0 `;for(let i=0;i<12;i++)d+=`L${(W-28.33*i-14.2).toFixed(1)},${i%2?0:20} `;d+=`L-${W},0 Z`;c.beginPath();c.rect(-W-20,top-20,2*W+40,(H+60)*fr);c.clip();paper(()=>{pa(d,WH,null);tx(0,top+70,o.title||"INTEREST",46);tx(0,top+116,o.sub||"one year",32,M);for(let q=top+166;q<-170;q+=50){re(-130,q,190,9,LAMP);re(96,q,34,9,LAMP)}tx(0,-60,o.total||"$0",88,RD)});c.restore()}
const bubble=(x,y,s,k,o={})=>g(x,y,k,0,()=>{const{size=46,col=WH,dir=-1}=o,z=HOT.has(col)?col:N,ww=tw(s,size)/2+36;pa(`M${dir*ww*.3},34 L${dir*ww*.62},80 L${dir*ww*.05},38 Z`,col,z,7);re(-ww,-46,2*ww,90,col,z,7,30);c.fillStyle=FILL[col];c.fill(P2(`M${dir*ww*.32},30 L${dir*ww*.55},64 L${dir*ww*.09},30 Z`));tx(0,size*.28,s,size,z)});
/* bucket(x, y, height, fill 0..1, colour, label) */
const bucket=(x,y,h,fill,col,lab)=>{const wT=170,wB=130;const d=`M${x-wT},${y-h} L${x-wB},${y} H${x+wB} L${x+wT},${y-h}`;c.save();const q=P2(d+" Z");c.fillStyle="#0a1226";c.fill(q);c.clip(q);if(fill>0){halo(x,y-60,300,G,.3);c.fillStyle="#8a5f1c";c.fillRect(x-200,y-h*fill,400,h*fill+5);c.fillStyle=G;c.fillRect(x-200,y-h*fill,400,5)}c.restore();pa(d,null,N,9);tx(x,y-34,lab,40)};
const lampsOn=(s,y)=>{for(let i=-1;i<4;i++)lamp(i*520-(s%520),1,y)};
/* slope(angle, y at the left edge, scroll, fn): fn draws on a tilted street whose ground is y = 0 */
const slope=(a,y0,sc,fn)=>g(0,y0,1,a,()=>{road(0,-400,1700,sc);lampsOn(sc,0);fn()});
const STAR=["#ffb33c","#c57a10"],DOOR=[G,WH];
