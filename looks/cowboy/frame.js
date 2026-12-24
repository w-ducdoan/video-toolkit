/* The page around the drawing: navy bands, brand line, serif headline and shot changes.
   Headline: words between *stars* turn red. */
function headline(q){const h=headNow(q);if(!h)return;const k=h[2]?1:p(h[0],.24),parts=h[1].split("*");let s=88;c.font=FF(s,"S");const wd=()=>parts.reduce((a,x)=>a+c.measureText(x).width,0);let W=wd();if(W>940){s=s*940/W;c.font=FF(s,"S");W=wd()}
 g(540,478+(1-k)*26,lerp(.94,1,k),0,()=>{let x=-W/2;c.textBaseline="alphabetic";c.textAlign="left";parts.forEach((t,i)=>{c.font=FF(s,"S");c.fillStyle=i%2?RD:N;const w=c.measureText(t).width;
  if(q.pop&&i%2){const b=T-q.w(q.pop,-.05),z=b>0&&b<.35?1+.14*Math.sin(Math.PI*b/.35):1;c.save();c.translate(x+w/2,-20);c.scale(z,z);c.fillText(t,-w/2,20);c.restore()}else c.fillText(t,x,0);x+=w})},k)}
const PAN=.34;
function art(q){const[a,b,o]=q.z,m=Math.min(.055,.012*(b-a)),k=(T-a)/(b-a),z=(q.sm||1)*(1+m*clamp(o?1-k:k,-.1,1.1));c.save();c.translate(540,Y);c.scale(z,z);c.translate(-540,-Y);q.draw(q.s,q.w,q.e);c.restore()}
const fitted=(s,size,max)=>{while(tw(s,size)>max&&size>12)size-=1;return size};
function frame(t){T=t;c.setTransform(SC,0,0,SC,OX,OY);c.globalAlpha=1;c.setLineDash([]);c.fillStyle=WH;c.fillRect(0,0,1080,1920);const n=shotAt(t),q=SH[n],box=()=>{c.beginPath();c.rect(0,350,1080,1230);c.clip()};
 c.save();box();const k=q.tr==="pan"&&n?eio(clamp((t-q.s)/PAN)):1;
 if(k<1){c.save();c.translate(-1080*k,0);box();art(SH[n-1]);c.restore();c.save();c.translate(1080*(1-k),0);box();art(q);c.restore()}else art(q);
 const src=q.note||CFG.sources;if(src)tx(540,1560,src,fitted(src,29,1000),"#6d7192");
 headline(q);c.restore();
 c.fillStyle=N;c.fillRect(0,0,1080,350);c.fillRect(0,1580,1080,340);
 const z=fitted(CFG.brand,58,620);if(CFG.logo){im(CFG.logo,196,252,100,75);im(CFG.logo,784,252,100,75)}tx(540,318,CFG.brand,z,WH);
 if(CFG.footer){c.save();c.transform(1,0,-.2,1,328,0);tx(540,1642,CFG.footer,fitted(CFG.footer,40,900),WH);c.restore()}}
