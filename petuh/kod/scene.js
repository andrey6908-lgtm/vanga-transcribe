const fs=require('fs');const {chromium}=require('playwright');const D='/home/user/matrica/probe/';
const {crack,css}=JSON.parse(fs.readFileSync(D+'L/data.json'));
const page=`<meta charset=utf8><style>${css}</style><canvas id=c width=1920 height=1080></canvas><span style="font:800 10px Onest">а</span><span style="font:500 10px Golos">а</span>`;
function setup(crack){
 const c=document.getElementById('c').getContext('2d');const I={};
 window.load=async(n,u)=>{const i=new Image();i.src=u;await i.decode();I[n]=i};
 const cl=(x)=>Math.max(0,Math.min(1,x)),e=x=>{x=cl(x);return 1-Math.pow(1-x,3)},io=x=>{x=cl(x);return x*x*(3-2*x)};
 const NB='#101B3A',CO='#1B3FA0';
 function txt(s,x,y,sz,w,t,f='Onest'){if(t<=0)return;c.save();c.font=`${w} ${sz}px ${f}`;c.letterSpacing=f=='Onest'?'-3px':'0px';c.fillStyle=NB;const W=c.measureText(s).width+20;c.beginPath();const k=e(t)*(W+40);c.moveTo(x-10,y-sz);c.lineTo(x-10+k,y-sz);c.lineTo(x-35+k,y+sz*.4);c.lineTo(x-10,y+sz*.4);c.clip();c.fillText(s,x,y);c.restore()}
 function src(s,a){if(a<=0)return;c.save();c.globalAlpha=cl(a);c.font='500 38px Golos';const w=c.measureText(s).width;c.fillStyle='#EEF2F1';c.fillRect(1824-w-48,990,w+48,54);c.fillStyle=NB;c.fillText(s,1824-w-24,1029);c.restore()}
 function rr(x,y,w,h,r){c.beginPath();c.roundRect(x,y,w,h,r)}
 function tile(x,y,w,h,r,t,inner){if(t<=0)return;const k=e(t),sc=1.12-.12*k,lift=(1-k);c.save();c.globalAlpha=cl(t*3);c.translate(x+w/2,y+h/2);c.scale(sc,sc);c.translate(-w/2,-h/2);
  c.fillStyle=`rgba(16,27,58,${.2-.1*lift})`;if(lift>.02)c.filter=`blur(${lift*18}px)`;rr(6+lift*40,8+lift*55,w,h,r);c.fill();c.filter='none';
  const g=c.createLinearGradient(0,0,w,h);g.addColorStop(0,'#fff');g.addColorStop(.5,'#F6F9F9');g.addColorStop(1,'#DFE6E7');c.fillStyle=g;rr(0,0,w,h,r);c.fill();c.strokeStyle='#fff';c.lineWidth=3;rr(2,2,w-4,h-4,r-2);c.stroke();inner&&inner(w,h);c.restore()}
 const P=new Path2D(crack[0]),B=new Path2D(crack[1]);
 function rim(len){c.drawImage(I.rim,0,0);c.save();c.beginPath();c.rect(0,850,1920*len,230);c.clip();c.strokeStyle='rgba(16,27,58,.75)';c.lineWidth=2.6;c.stroke(P);c.strokeStyle='rgba(16,27,58,.5)';c.lineWidth=1.5;c.stroke(B);c.restore()}
 function zoom(k,f){c.save();c.translate(1190,540);c.scale(k,k);c.translate(-1190,-540);f();c.restore()}
 const nums=[6,0,0,0];
 window.draw=(t,vf)=>{c.globalAlpha=1;c.filter='none';c.drawImage(I.bg,0,0);let L;
 if(t<7){ zoom(1+.04*t/7,()=>{c.drawImage(I.sheet,0,0);
   // кольцо открывается, когда тень уходит
   c.globalAlpha=io((t-1.9)/.5);c.drawImage(I.ring,0,0);c.globalAlpha=1;
   const u=io((t-1.6)/1.7);if(u<1){c.save();c.globalAlpha=.30*(1-u*u);c.filter=`blur(${7+u*34}px)`;c.translate(1240+u*330,520+u*130);c.scale(1+u*.35,1+u*.35);c.translate(-1060,-440);c.drawImage(I.shadow,0,0);c.restore()}});
   txt('мир',96,420,112,800,(t-3.2)/.5);txt('лежал',96,537,112,800,(t-3.6)/.5);txt('на столе',96,654,112,800,(t-4)/.5);
   L=.06+.05*e((t-5.4)/.25);rim(L);src('апрель 2022',(t-.4)*3)}
 else if(t<14.5){const s=t-7;c.globalAlpha=cl(s*3);c.drawImage(I.near,0,0);c.globalAlpha=1;
   zoom(1+.03*s/7.5,()=>{const w=io(s/1.9);c.save();c.beginPath();const x=640+w*1400;c.moveTo(0,0);c.lineTo(x,0);for(let y=0;y<=1080;y+=18)c.lineTo(x+Math.sin(y*.05)*26+Math.sin(y*.017+2)*34,y);c.lineTo(0,1080);c.clip();c.drawImage(I.map,0,0);c.restore();
    const h=s-3.6;if(h>0){c.drawImage(I.clay,0,0);const u=Math.max(0,h-.42);const sh=h<.42?Math.sin(h*95)*2.5:0;if(u<1.5){c.save();const k=u*u;c.translate(1710+sh+u*55,560+k*640);c.rotate(u*.55);c.scale(1-u*.12,1-u*.12);c.translate(-1710,-560);if(u>0){c.shadowColor='rgba(16,27,58,.3)';c.shadowBlur=14;c.shadowOffsetX=10+u*20;c.shadowOffsetY=12+u*26}c.drawImage(I.piece,0,0);c.restore()}}
    c.globalAlpha=cl((s-1.9)*2.5);c.drawImage(I.cities,0,0);c.globalAlpha=1});
   txt('Донбасс',96,330,104,800,(s-4.3)/.5);['весь торг сжался','до одного','куска карты'].forEach((q,i)=>txt(q,100,420+i*58,46,500,(s-4.8-i*.25)/.4,'Golos'));
   L=.5+.09*e((s-3.6)/.2);rim(L);src('карта схематичная',(s-.4)*3)}
 else if(t<20){const s=t-14.5;txt('Стамбул',96,440,112,800,(s-.2)/.5);txt('2025',100,530,46,500,(s-.5)/.4,'Golos');
   nums.forEach((n,k)=>tile(800+k*250+(k?30:0),250,226,290,26,(s-1-k*.42)/.32,(w,h)=>{c.fillStyle=CO;c.font='800 215px Onest';c.textAlign='center';c.fillText(n,w/2,h/2+76);c.textAlign='left'}));
   txt('мёртвых',800,720,112,800,(s-3.1)/.6);L=.52;rim(L);src('по договорённости сторон',(s-.4)*3)}
 else{const s=t-20;tile(640,155,1216,706,44,(s-.05)/.4,(w,h)=>{c.save();rr(24,24,w-48,h-48,28);c.clip();c.filter='saturate(.85)';c.drawImage(I.v,24,24,w-48,h-48);c.restore();c.strokeStyle=CO;c.lineWidth=5;rr(24,24,w-48,h-48,28);c.stroke()});
   txt('Аляска',96,350,112,800,(s-.6)/.5);txt('август 2025',100,440,46,500,(s-1)/.4,'Golos');rim(.56);src('C-SPAN',(s-.5)*3)}};
}
(async()=>{const W=4,N=650,only=process.argv[2];const b=await chromium.launch();const u=(p,m='png')=>`data:image/${m};base64,`+fs.readFileSync(p).toString('base64');
fs.mkdirSync(D+'fr',{recursive:true});
const one=async(k)=>{const p=await b.newPage({viewport:{width:1920,height:1080}});await p.setContent(page);await p.evaluate(()=>Promise.all(['800 50px Onest','500 50px Golos'].map(f=>document.fonts.load(f,'аЯ2022 C-SPAN'))));await p.evaluate(setup,crack);
 for(const n of ['bg','rim','near','map','piece','clay','cities','sheet','ring','shadow'])await p.evaluate(([n,x])=>load(n,x),[n,u(D+`L/${n}.png`)]);
 const list=only?only.split(',').map(Number).filter((_,i)=>i%W==k):Array.from({length:N},(_,i)=>i).filter(i=>i%W==k);
 for(const i of list){const t=i/25;if(t>=20)await p.evaluate(([n,x])=>load(n,x),['v',u(D+`vid/${String(Math.min(150,i-499)).padStart(3,'0')}.jpg`,'jpeg')]);
  const d=await p.evaluate(t=>{draw(t);return document.getElementById('c').toDataURL('image/jpeg',.95)},t);fs.writeFileSync(D+`fr/${String(i).padStart(4,'0')}.jpg`,Buffer.from(d.split(',')[1],'base64'))}};
await Promise.all(Array.from({length:W},(_,k)=>one(k)));await b.close()})();
