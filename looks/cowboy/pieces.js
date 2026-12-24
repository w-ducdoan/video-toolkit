/* Credit Cowboy look: navy cut-out figures on a white page between two navy bands.
   Navy = the company and people, lime = the loan and lenders, red = bad news, grey = background. */
const N="#1e2140",G="#c6f432",RD="#c9252b",M="#8b8ea3",LT="#e8eaf2",WH="#fff",MID="#5d618a",LAMP="#c9ccda";
const GN="#2f8f6b",BL=N;/* same names as the night look, so a shot can move between looks */
const EDGE=[0,0];/* how far off screen inWalk() starts people, left and right */
function pa(d,fill,stroke,w=7,dash){const q=P2(d);c.lineCap="round";c.lineJoin="round";if(fill){c.fillStyle=fill;c.fill(q)}if(stroke){c.strokeStyle=stroke;c.lineWidth=w;c.setLineDash(dash||[]);c.stroke(q);c.setLineDash([])}}
/* a line that draws itself, k = 0..1 */
function ln(d,k,w=12,col=N){if(k<=0)return;const L=len(d);pa(d,null,col,w,k>=1?null:[L*k,L*2])}
function re(x,y,w,h,fill,stroke,sw=7,r=0,dash){c.beginPath();if(r)c.roundRect(x,y,w,h,r);else c.rect(x,y,w,h);if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.lineJoin="round";c.strokeStyle=stroke;c.lineWidth=sw;c.setLineDash(dash||[]);c.stroke();c.setLineDash([])}}
function ci(x,y,r,fill,stroke,sw=7){c.beginPath();c.arc(x,y,Math.max(0,r),0,TAU);if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.strokeStyle=stroke;c.lineWidth=sw;c.stroke()}}
const FF=(s,f)=>f==="S"?`italic 700 ${s}px Georgia`:`700 ${s}px "Franklin Gothic Medium"`;
function tx(x,y,s,size=40,col=N,al="center",f="F"){c.font=FF(size,f);c.fillStyle=col;c.textAlign=al;c.textBaseline="alphabetic";c.fillText(s,x,y)}
const tw=(s,size,f="F")=>{c.font=FF(size,f);return c.measureText(s).width};
/* im: a picture from media/ (by file name without the ending). logo: the picture, or the name in plain type when there is no picture */
function im(n,x,y,w,h){const i=IMG[n];if(!i||!i.width)return;const k=Math.min(w/i.width,h/i.height),a=i.width*k,b=i.height*k;c.drawImage(i,x+(w-a)/2,y+(h-b)/2,a,b)}
const logo=(n,x,y,w,h)=>{if(IMG[n]&&IMG[n].width)return im(n,x,y,w,h);let z=h*.8;while(tw(n,z)>w&&z>12)z-=2;tx(x+w/2,y+h/2+z*.36,n,z)};
function card(n,x,y,w,h,op=1,k=1){g(x+w/2,y+h/2,k,0,()=>{re(-w/2,-h/2,w,h,WH,"#d5d7e0",4,8);logo(n,-w/2+18,-h/2+12,w-36,h-24)},op)}
function pill(x,y,s,op=1,col=N,tc=WH,size=32){c.font=FF(size,"F");const w=c.measureText(s).width+64;g(x,y,1,0,()=>{re(-w/2,-31,w,62,col,null,0,31);tx(0,size*.36,s,size,tc)},op)}
/* effects that only the night look draws */
const halo=()=>{},spot=()=>{},paper=fn=>fn();
/* ---------- people ---------- */
function limb(x0,y0,a,w,col=N){const d=`M${x0},${y0} L${a[0].toFixed(1)},${a[1].toFixed(1)} L${a[2].toFixed(1)},${a[3].toFixed(1)}`;c.lineCap=c.lineJoin="round";const q=new Path2D(d);c.strokeStyle=WH;c.lineWidth=w+10;c.stroke(q);c.strokeStyle=col;c.lineWidth=w;c.stroke(q)}
const HAT1="M-92,-372 C-70,-352 -40,-388 0,-388 C40,-388 70,-352 92,-372 C84,-336 40,-346 0,-346 C-40,-346 -84,-336 -92,-372 Z",HAT2="M-46,-376 C-50,-430 -34,-452 -16,-446 C-6,-442 6,-442 16,-446 C34,-452 50,-430 46,-376 Z",HAT3="M-47,-384 C-20,-394 20,-394 47,-384 L46,-372 C20,-382 -20,-382 -46,-372 Z";
/* man(x, y, scale, pose, options, opacity). options: hat, tie (colour), hair "bob", skirt, badge, rh / lh = draws something held in a hand, tip = hat lift 0..1 */
function man(x,y,k,pose,o={},op=1){const q=pose,br=Math.sin(T*2.4+x)*1.6;g(x,y,k,0,()=>{if(q.dy)c.translate(0,q.dy);
 for(const[l,hx]of[[q.ll,-20],[q.rl,20]]){limb(hx,-150,l,38);pa(`M${(l[2]-18).toFixed(1)},${(l[3]+14).toFixed(1)} h44 v-10 q-10,-14 -30,-14 h-14 z`,N)}
 c.save();c.translate(0,-150);c.rotate(rad(q.lean));c.translate(0,150+br);
 const hand=(a,f)=>{ci(a[2],a[3],16,WH,N,6);if(f){c.save();c.translate(a[2],a[3]);f();c.restore()}};
 limb(-46,-282,q.la,30);hand(q.la,o.lh);
 pa(o.skirt?"M-54,-290 Q-52,-312 -28,-314 L28,-314 Q52,-312 54,-290 L44,-200 L66,-112 L-66,-112 L-44,-200 Z":"M-58,-290 Q-56,-312 -30,-314 L30,-314 Q56,-312 58,-290 L46,-140 L-46,-140 Z",N,WH,5);
 pa("M-22,-314 L22,-314 L0,-232 Z",WH);if(!o.skirt)pa("M-7,-306 L7,-306 L9,-262 L0,-246 L-9,-262 Z",o.tie||N);if(o.badge){re(16,-262,34,24,WH);}
 c.save();c.translate(0,-320);c.rotate(rad(q.hd));c.translate(0,320);
 if(o.hair==="bob")pa("M-52,-318 C-66,-430 66,-430 52,-318 Z",N);
 ci(0,-358,42,WH,N,7);
 if(o.hat){const u=o.tip||0;if(u>.02)pa("M-43,-362 C-46,-410 46,-414 43,-362 C30,-384 -4,-374 -20,-386 C-24,-376 -36,-372 -43,-362 Z",N);c.save();c.translate(18*u,-12-26*u);c.rotate(rad(10*u));pa(HAT1,N);pa(HAT2,N);pa(HAT3,G);c.restore()}
 else if(o.hair==="bob")pa("M-43,-352 C-46,-410 46,-414 43,-352 C24,-380 0,-384 -43,-352 Z",N);
 else pa("M-43,-362 C-46,-410 46,-414 43,-362 C30,-384 -4,-374 -20,-386 C-24,-376 -36,-372 -43,-362 Z",N);
 c.restore();limb(46,-282,q.ra,30);hand(q.ra,o.rh);c.restore()},op)}
/* ---------- things ---------- */
/* name sign: a picture from media/ or plain text */
const sign=(n,x,y,k=1,op=1)=>g(x,y,k,0,()=>{re(-150,-42,300,84,WH,N,6,8);logo(n,-125,-32,250,62)},op);
/* bld(x, y, {w, rows, cols, fh = floor height, lit 0..1, name = sign text or null, sign = sign size, from = first floor drawn as new}) */
function bld(x,y,o={}){const{w=330,rows=7,cols=4,fh=84,lit=1,name=CFG.company,k=1,op=1,sign:big=1,from=99}=o;g(x,y,k,0,()=>{const h=rows*fh+110;re(0,-h,w,h,N);const cw=(w-40)/cols;
 for(let r=0;r<Math.ceil(rows);r++){const a=clamp(rows-r);if(a<.55)continue;for(let q=0;q<cols;q++){const on=(r*cols+((q*3)%cols))/(Math.ceil(rows)*cols)<lit;re(20+q*cw+9,-110-(r+1)*fh+18,cw-18,fh-32,on?(r>=from?"#a9adc6":WH):"#3a3e63")}}
 re(w/2-34,-92,68,92,WH);ci(w/2+18,-44,6,N);if(name)sign(name,w/2,-h-42,big)},op)}
const ghost=(x,y,w,h,k=1,op=1)=>{if(k<=0)return;c.save();c.globalAlpha*=op;c.beginPath();c.rect(x-10,y-h*k-10,w+20,h*k+20);c.clip();re(x,y-h,w,h,null,M,6,0,[22,16]);c.restore()};
function ball(x,y,r,label,rot=0,sub,fs){g(x,y,1,0,()=>{ci(0,0,r,G,N,8);c.save();c.rotate(rad(rot));for(const[a,q]of[[.74,.0],[.84,.25],[.6,2.6]]){c.beginPath();c.arc(0,0,r*a,q+1.7,q+2.7);c.strokeStyle="rgba(30,33,64,.42)";c.lineWidth=6;c.lineCap="round";c.stroke()}c.restore();if(label)tx(0,(sub?0:.14)*r+(sub?r*.06:0),label,fs||r*.42);if(sub)tx(0,r*.36,sub,r*.19)})}
function lump(x,y,r,s){ci(x,y,r,G,N,7);if(s)tx(x,y+r*.3,s,r*.72)}
function coin(x,y,r,s="$1",col=WH,op=1){g(x,y,1,0,()=>{ci(0,0,r,col,N,7);ci(0,0,r-14,null,N,3);tx(0,r*.27,s,r*.7)},op)}
/* stack of flat coins; at(i) gives the time coin i lands */
function stack(x,y,n,w,h,col,at){for(let i=0;i<Math.ceil(n);i++){const k=at?p(at(i),.22,ei):1;if(at&&T<at(i))continue;const ww=n-i<1?w*(n-i):w,dr=clamp(y-(i+1)*h-590,0,260);re(x-w/2,y-(i+1)*h-(1-k)*dr,ww,h-4,col,N,6,14)}}
function tag(x,y,s,o={}){const{w=330,fs=76,tc=N,sub,rot=0,k=1,op=1,col=WH}=o;g(x,y,k,rot,()=>{pa(`M0,0 L60,-70 H${w} V70 H60 Z`,col,N,7);ci(52,0,13,WH,N,6);tx((w+76)/2,sub?12:26,s,fs,tc);if(sub)tx((w+76)/2,50,sub,26,tc)},op)}
function key(x,y,k,rot,op=1){g(x,y,k,rot,()=>{pa("M30,0 H112 M84,0 V26 M106,0 V26",null,N,13);ci(0,0,30,G,N,8);ci(0,0,9,WH,N,6)},op)}
function glass(x,y,r=78){g(x,y,1,0,()=>{const d=`M${r*.7},${r*.7} L${r*1.7},${r*1.7}`;pa(d,null,WH,40);pa(d,null,N,26);ci(0,0,r,null,N,16)})}
function bag(x,y,k=1,s="$",col=G,op=1){g(x,y,k,0,()=>{pa("M-26,-92 L-44,-120 H44 L26,-92 Z",col,N,7);pa("M-26,-92 C-90,-60 -86,0 -50,0 H50 C86,0 90,-60 26,-92 Z",col,N,7);tx(0,-22,s,54)},op)}
function kase(x,y,k=1,open=0,lab){g(x,y,k,0,()=>{g(-90,-110,1,-105*open,()=>{re(0,-14,180,24,N,WH,4,8)});if(open<.1){pa("M-30,-124 V-146 H30 V-124",null,N,12)}re(-95,-110,190,110,N,WH,4,12);re(-95,-66,190,8,WH);re(-14,-76,28,28,G,N,4,4);if(lab)tx(0,-24,lab,34,WH)})}
function note(x,y,k,rot,op){g(x,y,k,rot,()=>{re(-52,-28,104,56,WH,N,6,6);ci(0,0,15,null,N,4);tx(0,9,"$",26)},op)}
function box(x,y,k=1,col=WH,s=""){g(x,y,k,0,()=>{re(-60,-100,120,100,col,N,7,6);re(-14,-100,28,34,N);if(s)tx(0,-24,s,34)})}
function drawer(x,y,k,t,op=1,open=1,fn){g(x,y,k,0,()=>{const h=160*open;re(-180,-70-h,360,h+70,WH,N,8);if(open>.1){re(-150,-70-h+28,300,Math.max(0,h-28),LT);c.save();c.beginPath();c.rect(-150,-70-h+28,300,h-28);c.clip();if(fn)fn();c.restore()}re(-180,-70,360,70,N);tx(0,-24,t,36,WH)},op)}
const web=()=>pa("M-150,-202 L-60,-120 M-150,-160 Q-110,-160 -104,-202 M-150,-128 Q-80,-130 -70,-202",null,M,5);
function street(scroll=0,lamps=1,op=1){c.save();c.globalAlpha*=op;if(lamps>0){c.save();c.globalAlpha*=lamps;for(const[x,d]of[[40,1],[1040,-1]]){pa(`M${x},${Y} V${Y-330} q0,-34 ${34*d},-34 h${20*d}`,null,LAMP,8);ci(x+60*d,Y-354,13,LAMP)}c.restore()}
 re(-600,Y,2300,8,N);c.beginPath();c.moveTo(-600-(scroll%80),Y+62);c.lineTo(1800,Y+62);c.strokeStyle=M;c.lineWidth=5;c.lineCap="butt";c.setLineDash([46,34]);c.stroke();c.setLineDash([]);c.restore()}
const lampsScroll=s=>{for(let i=-1;i<4;i++){const x=i*520-(s%520);pa(`M${x},${Y} V${Y-330} q0,-34 34,-34 h20`,null,LAMP,8);ci(x+60,Y-354,13,LAMP)}};
/* bill(x, y, height, unrolled 0..1, {title, sub, total}): a paper bill; draw its height to scale */
function bill(x,y,H,fr=1,o={}){const W=170,top=-H;c.save();c.translate(x,y);let d=`M-${W},${top} H${W} V0 `;for(let i=0;i<12;i++)d+=`L${(W-28.33*i-14.2).toFixed(1)},${i%2?0:20} `;d+=`L-${W},0 Z`;c.beginPath();c.rect(-W-20,top-20,2*W+40,(H+60)*fr);c.clip();pa(d,WH,N,7);tx(0,top+70,o.title||"INTEREST",44);tx(0,top+118,o.sub||"one year",30,M);for(let q=top+166;q<-170;q+=50){re(-130,q,190,9,LAMP);re(96,q,34,9,LAMP)}tx(0,-60,o.total||"$0",84,RD);c.restore()}
const bubble=(x,y,s,k,o={})=>g(x,y,k,0,()=>{const{size=46,col=WH,tc=N,dir=-1}=o;c.font=FF(size,"F");const ww=c.measureText(s).width/2+34;pa(`M${dir*ww*.3},34 L${dir*ww*.62},78 L${dir*ww*.05},38 Z`,col,N,6);re(-ww,-44,2*ww,86,col,N,6,30);pa(`M${dir*ww*.32},36 L${dir*ww*.56},64 L${dir*ww*.09},38 Z`,col);tx(0,size*.36,s,size,tc)});
/* bucket(x, y, height, fill 0..1, colour, label) */
const bucket=(x,y,h,fill,col,lab)=>{const wT=170,wB=130;const d=`M${x-wT},${y-h} L${x-wB},${y} H${x+wB} L${x+wT},${y-h}`;c.save();const q=P2(d+" Z");c.fillStyle=WH;c.fill(q);c.clip(q);if(fill>0){re(x-200,y-h*fill,400,h*fill+5,col);}c.restore();pa(d,null,N,11);tx(x,y-34,lab,40)};
const lampsOn=(s,y)=>{for(let i=-1;i<4;i++){const x=i*520-(s%520);pa(`M${x},${y} V${y-330} q0,-34 34,-34 h20`,null,LAMP,8);ci(x+60,y-354,13,LAMP)}};
/* slope(angle, y at the left edge, scroll, fn): fn draws on a tilted street whose ground is y = 0 */
const slope=(a,y0,sc,fn)=>g(0,y0,1,a,()=>{lampsOn(sc,0);re(-300,0,1700,8,N);c.beginPath();c.moveTo(-300-(sc%80),62);c.lineTo(1500,62);c.strokeStyle=M;c.lineWidth=5;c.lineCap="butt";c.setLineDash([46,34]);c.stroke();c.setLineDash([]);fn()});
const STAR=[N,N],DOOR=[N,WH];
