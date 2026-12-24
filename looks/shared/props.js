/* Smaller pieces, drawn with the look's own colours, so they work in every look. */
/* arrow(x0, y0, x1, y1, drawn 0..1, width, colour) */
const arrow=(x0,y0,x1,y1,k,w=14,col=N)=>{ln(`M${x0},${y0} L${x1},${y1}`,k,w,col);if(k>.75){const a=Math.atan2(y1-y0,x1-x0),q=(k-.75)*4*38;ln(`M${(x1-q*Math.cos(a-.72)).toFixed(1)},${(y1-q*Math.sin(a-.72)).toFixed(1)} L${x1},${y1} L${(x1-q*Math.cos(a+.72)).toFixed(1)},${(y1-q*Math.sin(a+.72)).toFixed(1)}`,1,w,col)}};
/* turned-out empty pockets, placed at the same x, y and scale as the person */
const pockets=(k,x,y,s,op=1)=>{if(k<=0)return;g(x,y,s,0,()=>{for(const f of[-1,1])g(f*46,-172,f,0,()=>pa(`M0,0 q${46*k},10 ${40*k},${62*k} l${-26*k},${-6*k} l${-12*k},${-50*k} Z`,WH,N,6))},op)};
/* a rating star; put several in a row with x */
const star=(x,k)=>g(x,0,1,0,()=>{const d="M0,-46 L13,-15 L46,-14 L20,7 L29,39 L0,20 L-29,39 L-20,7 L-46,-14 L-13,-15 Z";pa(d,WH,N,6);if(k>0)g(0,0,k,0,()=>pa(d,STAR[0],STAR[1],6))});
const bell=(x,y,k,ring)=>g(x,y,k,ring?Math.sin(T*60)*2.4:0,()=>{pa("M-120,0 A120,120 0 0 1 120,0 Z",N);re(-146,0,292,26,N,null,0,10);re(-12,-146,24,30,N);ci(0,-150+(ring?5:0),18,N);pa("M-70,-30 A80,80 0 0 1 -20,-86",null,WH,10);if(ring)for(const d of["M-130,-120 L-168,-152","M130,-120 L168,-152","M0,-196 V-236"])pa(d,null,N,10)});
/* a small app window */
const appwin=(x,y,k,rot,op=1)=>g(x,y,k,rot,()=>{re(-62,-46,124,92,WH,N,6,10);re(-62,-46,124,24,N,null,0,6);re(-44,-8,56,9,LAMP);re(-44,12,80,9,LAMP);re(28,-12,16,16,G)},op);
/* sweat drops and speed lines */
const sweat=(x,y,k=1)=>{for(let i=0;i<3;i++){const t=((T*1.3)+i*.33)%1;g(x+(i-1)*34*k,y-20*k+t*70*k,k,(i-1)*14,()=>pa("M0,-18 C12,0 12,14 0,14 C-12,14 -12,0 0,-18 Z",WH,N,5),1-t)}};
const speed=(x,y,n=3)=>{for(let i=0;i<n;i++){const o=30*Math.sin(T*22+i*2);pa(`M${x-60+o-(i==1?30:0)},${y+i*80} h80`,null,N,10)}};
/* phone(x, y, scale, fn): fn draws the screen; without fn it shows a plain page */
const phone=(x,y,k,fn)=>g(x,y,k,0,()=>{re(-70,-125,140,250,WH,N,9,24);re(-24,-112,48,10,N,null,0,5);if(fn)fn();else{re(-44,-70,88,60,LT);re(-44,6,88,12,LAMP);re(-44,30,60,12,LAMP);re(-44,62,88,36,G,null,0,10)}});
const can=(x,y,rot)=>g(x,y,1,rot,()=>{re(-34,-46,68,92,WH,N,7,10);pa("M-34,-22 H34 M-34,22 H34",null,N,5)});
/* a moth fluttering out of something empty, starting at time t0 */
const moth=(x,y,t0)=>{const u=T-t0;if(u>0)g(x+60*Math.sin(u*2.2),y-26*Math.sin(u*4),1,10*Math.sin(u*5),()=>{const q=Math.abs(Math.sin(u*15));for(const z of[-1,1])g(0,0,z*(.35+.65*q),0,()=>pa("M0,0 C20,-44 62,-40 50,-8 C62,10 24,30 0,6 Z",M,N,5));ci(0,0,6,N)},p(t0,.3))};
/* money flying out of a point, starting at t0 */
const flyNotes=(x,y,t0,n=9)=>{for(let i=0;i<n;i++){const t=T-t0-i*.13;if(t>0&&t<2.2){const f=i%2?1:-1;note(x+f*(70+t*(90+i*16)),y-t*300+t*t*(150+i*9)-60*Math.sin(t*3+i),.8,t*130*f+i*30,clamp((2.2-t)/.5))}}};
/* confetti falling around x, starting at t0; it lands on the ground and fades */
const confetti=(x,t0)=>{for(let i=0;i<26;i++){const t=T-t0-i*.012;if(t>0){const xx=x+((i*97)%620)-310+Math.sin(t*4+i)*16,y=Math.min(Y-8,640+((i*53)%160)-120+t*t*260+t*120);g(xx,y,1,y>=Y-8?i*20:t*300+i*40,()=>re(-12,-7,24,14,i%3?G:N,N,3),1-p(t0+2,.6))}}};
/* a rubber stamp hitting the page at t0 */
const stamp=(x,y,s,t0,size=84)=>{if(T<t0)return;const k=p(t0,.16,ei);g(x,y,lerp(2.4,1,k),-12,()=>{const w=tw(s,size)/2+44;re(-w,-size*.88,2*w,size*1.76,WH,RD,12,10);tx(0,size*.36,s,size,RD)},Math.min(1,k*2))};
/* tv(x, y, scale, title, fn): fn draws on the screen, centred on 0, 0 */
const tv=(x,y,k,title,fn)=>g(x,y,k,0,()=>{pa("M-120,300 L-200,378 M120,300 L200,378",null,N,18);re(-440,-330,880,640,N,N,8,30);re(-405,-295,810,570,WH,null,0,12);if(title)tx(0,-195,title,38,M);if(fn)fn()});
/* a credit card */
const plastic=(x,y,k,rot,lab)=>g(x,y,k,rot,()=>{re(-190,-120,380,240,N,null,0,24);re(-190,-74,380,46,MID);re(-156,14,66,48,G,null,0,8);if(lab)tx(150,92,lab,30,WH,"right")});
/* door(x, y, width, height, line 1, line 2, on): a door with words; on = the filled one */
const door=(x,y,w,h,a,b,on)=>{re(x-w/2,y-h,w,h,DOOR[on?0:1],N,8);const t=on?(DOOR[0]===N?WH:N):N;tx(x,y-h*.68,a,42,t);if(b)tx(x,y-h*.68+50,b,42,t);ci(x+w/2-32,y-h*.46,12,WH,N,7)};
/* dial(x, y, scale, value 0..1, low label, high label, name) */
const dial=(x,y,k,v,lo,hi,name)=>g(x,y,k,0,()=>{pa("M-170,0 A170,170 0 0 1 170,0",null,N,18);for(let i=0;i<7;i++){const a=rad(180+i*30);pa(`M${(140*Math.cos(a)).toFixed(0)},${(140*Math.sin(a)).toFixed(0)} L${(118*Math.cos(a)).toFixed(0)},${(118*Math.sin(a)).toFixed(0)}`,null,N,7)}const a=rad(180+clamp(v)*180);pa(`M0,0 L${(108*Math.cos(a)).toFixed(1)},${(108*Math.sin(a)).toFixed(1)}`,null,RD,14);ci(0,0,18,N);tx(-150,50,lo,34);tx(150,50,hi,34,M);if(name)tx(0,96,name,36)});
/* bar(x, width, height, {col, tc, name, value, k}): one chart bar standing on the ground. Keep every bar in a shot on one scale */
const bar=(x,w,h,o={})=>{const{col=N,tc=WH,name,value,k=1}=o;if(k<=0)return;re(x,Y-h*k,w,h*k,col,N,7);if(k>.6){if(value)tx(x+w/2,Y-h*k-26,value,64);if(name)tx(x+w/2,Y-h*k/2+14,name,42,tc)}};
/* a dashed red line at height h, from x0, drawn 0..1 */
const redline=(h,k,x0=80,x1=1000)=>{if(k>0)pa(`M${x0},${Y-h} H${x0+(x1-x0)*k}`,null,RD,6,[14,12])};
/* words under the ground line: a plain label, or a name plate */
const under=(x,s,op=1,size=36)=>g(x,Y+112,1,0,()=>tx(0,0,s,size),op);
const plateName=(x,s,k=1,col=N)=>g(x,Y+118,k,0,()=>pill(0,0,s,1,col,col===G?N:WH,38));
