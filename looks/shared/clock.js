/* Puts the shots on the voice's clock. WORDS = [[text, start, end], ...], END = length of the video in seconds.
   Loaded after the project's shots.js. Adds to each shot: s start, e end, w(word) time a word is spoken,
   H headline changes, C sounds, z the slow camera push. */
const nz=x=>x.toLowerCase().normalize("NFC").replace(/[^\p{L}\p{N}$%.]/gu,"").replace(/\.+$/,"");
const WN=WORDS.map(w=>nz(w[0]));
(()=>{
 if(!SH.length)throw Error("shots.js has no shots yet. Add one with shot({say:..., draw(s,w,e){...}})");
 let i=0;
 SH.forEach((q,n)=>{
  if(!q.a||typeof q.draw!=="function")throw Error(`shot ${n+1} needs both "say" and "draw"`);
  const a=q.a.split(" ").map(nz);let k=-1;
  for(let j=i;j<WN.length;j++)if(a.every((x,m)=>WN[j+m]===x)){k=j;break}
  if(k<0)throw Error(`shot ${n+1}: the script does not say "${q.a}" after the shot before it. Copy the words exactly from "text" in scenes.json`);
  q.i=k;i=k+1});
 SH.forEach((q,n)=>{q.s=n?Math.max(WORDS[q.i][1]-.16,WORDS[q.i-1][2]-.05):0;q.j=n+1<SH.length?SH[n+1].i:WORDS.length});
 SH.forEach((q,n)=>{
  q.e=n+1<SH.length?SH[n+1].s:END;
  /* w(word, offset, nth): when a word inside this shot is spoken; nth = 2 for its second use */
  q.w=(x,d=0,nth=1)=>{const z=nz(x);for(let j=q.i;j<q.j;j++)if((WN[j]===z||WN[j].startsWith(z)&&z.length>1)&&!--nth)return WORDS[j][1]+d;
   throw Error(`shot ${n+1} ("${q.a}"): the word "${x}" is not spoken in this shot. Words here: ${WORDS.slice(q.i,q.j).map(w=>w[0]).join(" ")}`)};
  q.H=q.h.map(([a,t])=>[a?q.w(a,-.12):q.s,t]);q.C=q.cues?q.cues(q.s,q.w,q.e):[]});
 /* slow camera push so the picture is never still; shots joined by "cut" share one move */
 let gs=0,n=0;for(let i=0;i<SH.length;i++){if(i&&SH[i].tr!=="cut"){gs=i;n++}let j=gs;while(j+1<SH.length&&SH[j+1].tr==="cut")j++;SH[i].z=[SH[gs].s,SH[j].e,n%2]}
})();
/* the headline showing now: [time it appeared, text, is it the opening one] */
const headNow=q=>{const l=q.H.filter(h=>T>=h[0]-1e-6),h=l[l.length-1];return h&&h[1]?[h[0],h[1],q===SH[0]&&l.length===1]:null};
const shotAt=t=>{let n=0;while(n+1<SH.length&&SH[n+1].s<=t)n++;return n};
let SC=1,OX=0,OY=0;
