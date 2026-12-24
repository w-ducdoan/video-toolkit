/* The page around the drawing: dark sky, brand line, headline and shot changes.
   Headline: two short lines at top left. "|" starts a new line; ~r ~g ~n ~b ~w turn the rest of the line red, gold, green, blue or white. */
const HC={r:RD,g:G,n:GN,b:BL,w:"#fff"};
const fade=(h,k)=>{h=h.length===4?h.replace(/[0-9a-f]/g,"$&$&"):h;const v=[1,3,5].map((i,j)=>Math.round(lerp([1,4,11][j],parseInt(h.slice(i,i+2),16),k)));return`rgb(${v})`};
function headline(q){const h=headNow(q);if(!h)return;let i=0;c.textAlign="left";c.textBaseline="alphabetic";c.lineJoin="round";
 const rows=h[1].split("|"),plain=r=>r.replace(/~[rgnbw]/g,"");c.font="700 60px Mont";const size=Math.min(60,60*934/Math.max(...rows.map(r=>c.measureText(plain(r)).width)));
 rows.forEach((t,r)=>{let col="#fff",x=73;for(let part of t.split(/(?=~[rgnbw])/)){if(part[0]==="~"){col=HC[part[1]];part=part.slice(2)}for(const w of part.split(/(?<= )/)){const k=h[2]?1:clamp((T-h[0]-i*.085)/.17);i++;c.font=`700 ${size}px Mont`;if(k>0){c.save();c.fillStyle=c.strokeStyle=fade(col,k);c.lineWidth=2.6;c.strokeText(w,x,523+r*71);c.fillText(w,x,523+r*71);c.restore()}x+=c.measureText(w).width}}})}
/* background, drawn once: near-black navy with two soft blue glows; fine noise stops banding */
let BG=null;function bg(){if(BG)return BG;BG=document.createElement("canvas");BG.width=1080;BG.height=1920;const b=BG.getContext("2d");b.fillStyle="#01040b";b.fillRect(0,0,1080,1920);
 for(const[x,y,r,col]of[[206,112,470,"8,30,92"],[1080,1215,480,"5,34,96"]]){const q=b.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,`rgba(${col},.5)`);q.addColorStop(.5,`rgba(${col},.2)`);q.addColorStop(1,`rgba(${col},0)`);b.fillStyle=q;b.fillRect(0,0,1080,1920)}
 const d=b.getImageData(0,0,1080,1920),a=d.data;let s=7;for(let i=0;i<a.length;i+=4){s^=s<<13;s^=s>>>17;s^=s<<5;const n=((s>>>9)%3)-1;a[i]+=n;a[i+1]+=n;a[i+2]+=n}b.putImageData(d,0,0);return BG}
const STARS=(()=>{let s=11;const r=()=>(s=(s*1103515245+12345)&0x7fffffff)/0x7fffffff;return Array.from({length:84},()=>[r()*1080,r()*1920,1.2+r()*2,.16+r()*.5,4+r()*9,r()*6.28,r()<.35])})();
function stars(){for(const[x,y,r,a,v,f,bl]of STARS){c.globalAlpha=a*(.7+.3*Math.sin(T*1.3+f));c.fillStyle=bl?"#5f93ff":"#dfe7ff";c.beginPath();c.arc((x+T*v*.5)%1080,((y-T*v)%1920+1920)%1920,r,0,TAU);c.fill()}c.globalAlpha=1}
const AS=.88,GY=1300;/* drawing scale and where the ground sits on the page */
function art(q,op=1){if(op<=.003)return;const[a,b,o]=q.z,m=Math.min(.06,.013*(b-a)),k=(T-a)/(b-a),z=AS*(q.sm||1)*(1+m*clamp(o?1-k:k,-.1,1.1));ENT=q.tr==="cut"||q===SH[0]?1:p(q.s+.05,.8,lin);layer(()=>{c.save();c.translate(540,GY);c.scale(z,z);c.translate(-540,-Y);PAPER=0;q.draw(q.s,q.w,q.e);c.restore()},op)}
/* the small source line at top left, split into two even lines when it is long */
function sourceLine(s){if(!s)return;c.font="700 23px Mont";c.fillStyle="#7d88ad";c.textAlign="left";c.textBaseline="alphabetic";let L=[s];if(c.measureText(s).width>575){const a=s.split(" ");let b=1,bw=1e9;for(let i=1;i<a.length;i++){const m=Math.max(c.measureText(a.slice(0,i).join(" ")).width,c.measureText(a.slice(i).join(" ")).width);if(m<bw){bw=m;b=i}}L=[a.slice(0,b).join(" "),a.slice(b).join(" ")]}L.forEach((s,i)=>c.fillText(s,73,364+(i-(L.length-1)/2)*30))}
/* a scene dims in its last 0.2 s, then the next one appears over its fading trace */
const OUT=.2,IN=.16,DIM=.4;
function frame(t){T=t;c.setTransform(SC,0,0,SC,OX,OY);c.globalAlpha=1;c.setLineDash([]);c.drawImage(bg(),0,0);stars();const n=shotAt(t),q=SH[n],nx=SH[n+1];
 const k=q.tr!=="cut"&&n?clamp((t-q.s)/IN):1,o=nx&&nx.tr!=="cut"?lerp(1,DIM,clamp((t-nx.s+OUT)/OUT)):1;
 if(k<1)art(SH[n-1],DIM*(1-k));art(q,k*o);
 c.globalAlpha=1;c.setLineDash([]);sourceLine(q.note||CFG.sources);
 const B=CFG.brand.toUpperCase();c.fillStyle="#fff";c.textAlign="right";c.textBaseline="alphabetic";c.font="700 27px Mont";c.fillText(B,1008,366);const W=c.measureText(B).width;PAPER=0;if(CFG.logo)im(CFG.logo,1008-W-74,327,66,49.5);
 if(CFG.tag){const G2=CFG.tag.toUpperCase();c.font="700 19px Mont";const w=Math.max(120,c.measureText(G2).width+52);c.beginPath();c.roundRect(1008-w,397,w,44,22);c.fillStyle="#0a1226";c.fill();c.strokeStyle="#33416b";c.lineWidth=2.5;c.stroke();c.fillStyle="#a3aed2";c.textAlign="center";c.fillText(G2,1008-w/2,426)}
 headline(q)}
