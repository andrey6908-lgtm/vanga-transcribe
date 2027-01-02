// ПЕТУХ ДЛЯ БОРИСА — рендер первой минуты в стиле «Белая глазурь». node kod/minuta.js  (из папки petuh; нужны minuta_run.json, fr/, kod/L, kod/geo/adm0.json, fonts)
const fs=require('fs');const {chromium}=require('playwright');const D='.';
const J=JSON.parse(fs.readFileSync(D+'/minuta_run.json','utf8'));const FPS=J.fps,N=Math.round(J.konec*FPS);
const {crack}=JSON.parse(fs.readFileSync(D+'/kod/L/data.json'));
const b64=(p,m)=>`data:${m};base64,`+fs.readFileSync(p).toString('base64');
const font=(fam,w,pref)=>['cyrillic','latin'].map(s=>`@font-face{font-family:${fam};font-weight:${w};src:url(${b64(`${D}/fonts/${pref}-${s}-${w}-normal.woff2`,'font/woff2')});unicode-range:${s=='latin'?'U+0000-00FF,U+2000-206F,U+2212':'U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116'}}`).join('');
const css=font('Onest',800,'onest')+font('Golos',500,'golos-text');
// ---- география
const ua=JSON.parse(fs.readFileSync(D+'/kod/ua.json'));const a0=JSON.parse(fs.readFileSync(D+'/kod/geo/adm0.json'));
const K=Math.cos(48.5*Math.PI/180),S=86,X=x=>1275+(x-31.2)*K*S*1.02,Y=y=>505-(y-48.5)*S*1.02;
function geo(g,px,py,jit){const polys=g.type=='Polygon'?[g.coordinates]:g.coordinates;let i=0;return polys.map(p=>p.map(r=>'M'+r.map(c=>{i++;const x=px(c[0]),y=py(c[1]);const jx=jit?Math.sin(i*1.7+y*.05)*jit:0,jy=jit?Math.cos(i*2.3+x*.04)*jit:0;return (x+jx).toFixed(1)+' '+(y+jy).toFixed(1)}).join('L')+'Z').join('')).join('')}
const P=(codes,jit)=>ua.features.filter(f=>codes.includes(f.properties.iso_3166_2)).map(f=>geo(f.geometry,X,Y,jit)).join('');
function bbox(codes){let b=[1e9,1e9,-1e9,-1e9];ua.features.filter(f=>codes.includes(f.properties.iso_3166_2)).forEach(f=>{const polys=f.geometry.type=='Polygon'?[f.geometry.coordinates]:f.geometry.coordinates;polys.forEach(p=>p[0].forEach(c=>{const x=X(c[0]),y=Y(c[1]);b=[Math.min(b[0],x),Math.min(b[1],y),Math.max(b[2],x),Math.max(b[3],y)]}))});return b}
const KRYM=['UA-43','UA-40'],DON=['UA-09','UA-14'];
const KE=Math.cos(50.5*Math.PI/180),SE=27,XE=x=>1180+(x-18)*KE*SE,YE=y=>520-(y-50.5)*SE;
const a3=f=>f.properties.ADM0_A3||f.properties.adm0_a3||f.properties.ISO_A3;
const NATO=['ALB','BEL','BGR','HRV','CZE','DNK','EST','FRA','DEU','GRC','HUN','ISL','ITA','LVA','LTU','LUX','MNE','NLD','MKD','NOR','POL','PRT','ROU','SVK','SVN','ESP','TUR','GBR'];
const OTH=['RUS','BLR','MDA','SRB','BIH','CHE','AUT','IRL','SWE','FIN','GEO','ARM','AZE','KAZ','KOS','CYP','MLT','TUN','DZA','MAR','LBY','EGY','SYR','IRQ','IRN','LBN','ISR','JOR','SAU'];
const GEO={krym:P(KRYM,2.5),don:P(DON,2.5),bbK:bbox(KRYM),bbD:bbox(DON),
 nato:a0.features.filter(f=>NATO.includes(a3(f))).map(f=>geo(f.geometry,XE,YE,1.5)).join(''),
 oth:a0.features.filter(f=>OTH.includes(a3(f))).map(f=>geo(f.geometry,XE,YE,0)).join(''),
 ukr:a0.features.filter(f=>a3(f)=='UKR').map(f=>geo(f.geometry,XE,YE,1.5)).join(''),
 ukrWest:XE(22.14),kiev:[XE(30.52),YE(50.45)],stambul:[XE(28.97),YE(41.01)]};
const page=`<meta charset=utf8><style>${css}</style><canvas id=c width=1920 height=1080></canvas><span style="font:800 10px Onest">а</span><span style="font:500 10px Golos">а</span>`;
// ---- рисование (в браузере)
function setup(J,crack,G){
 const c=document.getElementById('c').getContext('2d');const I={};window.I=I;
 window.load=async(n,u)=>{const i=new Image();i.src=u;await i.decode();I[n]=i};
 const cl=x=>Math.max(0,Math.min(1,x)),e=x=>{x=cl(x);return 1-Math.pow(1-x,3)},io=x=>{x=cl(x);return x*x*(3-2*x)};
 const NB='#101B3A',CO='#1B3FA0',BG='#EEF2F1';
 function txt(s,x,y,sz,w,t,f='Onest',col=NB){if(t<=0)return;c.save();c.font=`${w} ${sz}px ${f}`;c.letterSpacing=f=='Onest'?'-3px':'0px';c.fillStyle=col;const W=c.measureText(s).width+20;c.beginPath();const k=e(t)*(W+40);c.moveTo(x-10,y-sz);c.lineTo(x-10+k,y-sz);c.lineTo(x-35+k,y+sz*.4);c.lineTo(x-10,y+sz*.4);c.clip();c.fillText(s,x,y);c.restore()}
 function src(s,a){if(a<=0||!s)return;c.save();c.globalAlpha=cl(a);c.font='500 38px Golos';const w=c.measureText(s).width;c.fillStyle=BG;c.fillRect(1824-w-48,990,w+48,54);c.fillStyle=NB;c.fillText(s,1824-w-24,1029);c.restore()}
 function rr(x,y,w,h,r){c.beginPath();c.roundRect(x,y,w,h,r)}
 function tile(x,y,w,h,r,t,inner){if(t<=0)return;const k=e(t),sc=1.12-.12*k,lift=(1-k);c.save();c.globalAlpha=cl(t*3);c.translate(x+w/2,y+h/2);c.scale(sc,sc);c.translate(-w/2,-h/2);
  c.fillStyle=`rgba(16,27,58,${.2-.1*lift})`;if(lift>.02)c.filter=`blur(${lift*18}px)`;rr(6+lift*40,8+lift*55,w,h,r);c.fill();c.filter='none';
  const g=c.createLinearGradient(0,0,w,h);g.addColorStop(0,'#fff');g.addColorStop(.5,'#F6F9F9');g.addColorStop(1,'#DFE6E7');c.fillStyle=g;rr(0,0,w,h,r);c.fill();c.strokeStyle='#fff';c.lineWidth=3;rr(2,2,w-4,h-4,r-2);c.stroke();inner&&inner(w,h);c.restore()}
 const PC=new Path2D(crack[0]),PB=new Path2D(crack[1]);
 function rim(L){c.drawImage(I.rim,0,0);c.save();c.beginPath();c.rect(0,850,1920*L,230);c.clip();c.strokeStyle='rgba(16,27,58,.75)';c.lineWidth=2.6;c.stroke(PC);c.strokeStyle='rgba(16,27,58,.5)';c.lineWidth=1.5;c.stroke(PB);c.restore()}
 function punktir(L,x1){c.save();c.beginPath();c.rect(1920*L,850,Math.max(0,x1-1920*L),230);c.clip();c.setLineDash([7,11]);c.strokeStyle='rgba(27,63,160,.7)';c.lineWidth=2.4;c.stroke(PC);c.restore()}
 function zoom(k,f,cx=1190,cy=540){c.save();c.translate(cx,cy);c.scale(k,k);c.translate(-cx,-cy);f();c.restore()}
 function treshchina(t){const T=J.treshchina;let L=T.baza+T.rost*t/J.konec;for(const s of T.shagi)L+=s.d*e((t-s.t)/.15);return L}
 // хроника в плитке
 function hrTile(img,tt,rost,obzhig){const w=1216,h=706,x=640,y=155;const g=1+(rost||0);c.save();if(obzhig<1){c.beginPath();const k=e(obzhig),xe=x+k*(w+60);c.moveTo(0,0);c.lineTo(xe,0);for(let yy=0;yy<=1080;yy+=16)c.lineTo(xe+Math.sin(yy*.05)*14+Math.sin(yy*.013+1)*20,yy);c.lineTo(0,1080);c.clip()}
  c.translate(x+w/2,y+h/2);c.scale(g,g);c.translate(-(x+w/2),-(y+h/2));
  tile(x,y,w,h,44,tt,(W,H)=>{c.save();rr(24,24,W-48,H-48,28);c.clip();c.filter='saturate(.85)';if(img)c.drawImage(img,24,24,W-48,H-48);c.restore();c.strokeStyle=CO;c.lineWidth=5;rr(24,24,W-48,H-48,28);c.stroke()});c.restore()}
 function fotoTile(img,tt){tile(1150,155,706,706,44,tt,(W,H)=>{c.save();rr(24,24,W-48,H-48,28);c.clip();c.filter='saturate(.85)';if(img)c.drawImage(img,24,24,W-48,H-48);c.restore();c.strokeStyle=CO;c.lineWidth=5;rr(24,24,W-48,H-48,28);c.stroke()})}
 function stol(zk){zoom(zk,()=>{c.drawImage(I.sheet,0,0);c.drawImage(I.ring,0,0)})}
 function stolPetuh(s){zoom(1+.02*s/1.6,()=>{c.drawImage(I.sheet,0,0);c.globalAlpha=io((s-.55)/.45);c.drawImage(I.ring,0,0);c.globalAlpha=1;const u=io((s-.15)/1.15);if(u<1){c.save();c.globalAlpha=.30*(1-u*u);c.filter=`blur(${7+u*34}px)`;c.translate(1240+u*330,520+u*130);c.scale(1+u*.35,1+u*.35);c.translate(-1060,-440);c.drawImage(I.shadow,0,0);c.restore()}})}
 function list(s){zoom(2.3,()=>{c.save();c.translate(1200,500);c.rotate(-3*Math.PI/180);c.translate(-1200,-500);c.fillStyle='rgba(16,27,58,.2)';c.fillRect(836,122,724,818);c.fillStyle='#fff';c.fillRect(828,112,724,818);
  const W=[520,585,560,590,430,0,575,590,540,588,300,0,410];c.fillStyle='rgba(142,157,184,.5)';W.forEach((w,i)=>{const k=cl((s-.05-i*.14)/.3);if(w&&k>0){rr(900,205+i*46,w*k,11,5);c.fill()}});c.restore()},1190,470)}
 function kartaBase(){c.drawImage(I.near,0,0);c.drawImage(I.map,0,0);c.drawImage(I.cities,0,0)}
 function strokeDash(d,frac,w,col){const p=new Path2D(d);c.save();c.setLineDash([6000*frac,1e5]);c.strokeStyle=col;c.lineWidth=w;c.lineJoin='round';c.stroke(p);c.restore()}
 function kartaKontur(s){kartaBase();const k=io((s-.1)/1.3);strokeDash(G.krym,k,6,CO);strokeDash(G.don,k,6,CO)}
 function kartaPlitki(s){const pieces=[[G.krym,G.bbK,.3],[G.don,G.bbD,.9]];c.drawImage(I.near,0,0);c.drawImage(I.map,0,0);
  for(const [d,bb,dl] of pieces){const u=io((s-dl)/1.0);const p=new Path2D(d);c.save();c.fillStyle=BG;c.fill(p);c.strokeStyle='rgba(27,63,160,.35)';c.lineWidth=2;c.stroke(p);c.restore();
   const dx=u*(1830-bb[2]),pad=26,lift=Math.sin(u*Math.PI);c.save();c.translate(dx,0);
   c.fillStyle=`rgba(16,27,58,${.16+.1*lift})`;c.filter=lift>.02?`blur(${lift*12}px)`:'none';rr(bb[0]-pad+6+lift*22,bb[1]-pad+8+lift*30,bb[2]-bb[0]+2*pad,bb[3]-bb[1]+2*pad,30);c.fill();c.filter='none';
   const g=c.createLinearGradient(bb[0],bb[1],bb[2],bb[3]);g.addColorStop(0,'#fff');g.addColorStop(1,'#DFE6E7');c.fillStyle=g;rr(bb[0]-pad,bb[1]-pad,bb[2]-bb[0]+2*pad,bb[3]-bb[1]+2*pad,30);c.fill();
   c.save();c.clip(p);c.drawImage(I.map,0,0);c.restore();c.strokeStyle=CO;c.lineWidth=5;c.stroke(p);c.restore()}
  c.drawImage(I.cities,0,0)}
 function kartaNato(s){c.save();c.beginPath();c.rect(0,0,1920,955);c.clip();const po=new Path2D(G.oth),pn=new Path2D(G.nato),pu=new Path2D(G.ukr);
  c.strokeStyle='rgba(27,63,160,.22)';c.lineWidth=3;c.stroke(po);c.fillStyle='#F7FAFA';c.fill(pu);
  const xr=200+(G.ukrWest-200)*io((s-.3)/2.4);c.save();c.beginPath();c.rect(0,0,xr,1080);c.clip();c.fillStyle='rgba(27,63,160,.62)';c.fill(pn);c.strokeStyle='rgba(27,63,160,.75)';c.lineWidth=3.5;c.stroke(pn);c.restore();
  c.strokeStyle='rgba(27,63,160,.22)';c.lineWidth=3;c.stroke(pn);c.strokeStyle=CO;c.lineWidth=4;c.stroke(pu);c.restore()}
 function kartaPut(s){c.save();c.beginPath();c.rect(0,0,1920,955);c.clip();const po=new Path2D(G.oth+G.nato),pu=new Path2D(G.ukr);c.strokeStyle='rgba(27,63,160,.22)';c.lineWidth=3;c.stroke(po);
  c.fillStyle='rgba(27,63,160,.35)';c.fill(pu);c.strokeStyle=CO;c.lineWidth=3.5;c.stroke(pu);
  const [kx,ky]=G.kiev,[sx,sy]=G.stambul,k=io((s-.3)/1.2);c.save();c.setLineDash([10,14]);c.strokeStyle=CO;c.lineWidth=4;c.beginPath();c.moveTo(kx,ky);c.quadraticCurveTo(kx-60,(ky+sy)/2,kx+(sx-kx)*k,ky+(sy-ky)*k);c.stroke();c.restore();
  const dot=(x,y,n,dx,dy,a)=>{if(a<=0)return;c.globalAlpha=cl(a);c.beginPath();c.arc(x,y,9,0,7);c.fillStyle=CO;c.fill();c.lineWidth=3;c.strokeStyle='#fff';c.stroke();c.font='500 42px Golos';c.lineWidth=9;c.strokeStyle='#F4F7F7';c.strokeText(n,x+dx,y+dy);c.fillStyle=NB;c.fillText(n,x+dx,y+dy);c.globalAlpha=1};
  dot(kx,ky,'Киев',18,14,(s-.1)*3);dot(sx,sy,'Стамбул',18,48,(s-1.4)*3);c.restore()}
 function ryad(t,k){(k.plitki||[]).forEach((p,i)=>tile(660+i*410,700,380,150,26,(t-p.t)/.35,(W,H)=>{c.fillStyle=CO;c.font='500 46px Golos';c.textAlign='center';c.fillText(p.s,W/2,H/2+16);c.textAlign='left'}))}
 window.draw=(t,k,prevVid)=>{c.globalAlpha=1;c.filter='none';c.setLineDash([]);c.drawImage(I.bg,0,0);const s=t-k.t0,dur=k.t1-k.t0;
  if(k.vid=='hr'){hrTile(I.v,1,(k.rost||0)*s/dur,k.rozhd?s/.5:1)}
  else if(k.vid=='foto'){fotoTile(I.v,s/.4)}
  else if(k.vid=='stol'){stol(1+(k.zoom||0)*s/dur)}
  else if(k.vid=='stol_petuh'){stolPetuh(s)}
  else if(k.vid=='list'){list(s)}
  else if(k.vid=='titr'){c.drawImage(I.sheet,0,0);c.drawImage(I.ring,0,0)}
  else if(k.vid=='karta_kontur'){kartaKontur(s)}
  else if(k.vid=='karta_plitki'){kartaPlitki(s)}
  else if(k.vid=='karta_nato'){kartaNato(s)}
  else if(k.vid=='karta_put'){kartaPut(s)}
  else if(k.vid=='ryad'){ryad(t,k)}
  const L=treshchina(t);rim(L);
  if(k.punktir){const u=s<1.5?e(s/1.5):1-io((s-1.5)/.8);punktir(L,1920*L+(1920-1920*L)*u)}
  if(k.podpis)txt(k.podpis,96,560,46,500,(s-.15)/.4,'Golos',CO);
  (k.tekst||[]).forEach(x=>txt(x.s,x.x,x.y,x.sz,x.f=='Onest'?800:500,(t-x.t)/.5,x.f,x.col||NB));
  src(k.src,(s-.3)*3)};
}
(async()=>{const W=4;const b=await chromium.launch();fs.mkdirSync(D+'/out',{recursive:true});
const cnt={};for(const k of J.kadry)if(k.klip&&k.vid!='foto')cnt[k.id]=fs.readdirSync(`${D}/fr/${k.id}`).length;
const one=async(w)=>{const p=await b.newPage({viewport:{width:1920,height:1080}});await p.setContent(page);await p.evaluate(()=>Promise.all(['800 50px Onest','500 50px Golos'].map(f=>document.fonts.load(f,'аЯ2022 C-SPAN'))));await p.evaluate(([J,crack,G])=>setup(J,crack,G),[J,crack,GEO]);
 for(const n of ['bg','rim','near','map','cities','sheet','ring','shadow'])await p.evaluate(([n,x])=>load(n,x),[n,b64(`${D}/kod/L/${n}.png`,'image/png')]);
 let lastImg='';
 for(let i=w;i<N;i+=W){const t=i/FPS;const k=J.kadry.find(k=>t>=k.t0&&t<k.t1)||J.kadry[J.kadry.length-1];
  let img=null;if(k.klip){if(k.vid=='foto')img=`${D}/fr/${k.id}.jpg`;else{let f=Math.floor((t-k.t0)*FPS)+1;const mx=Math.max(1,cnt[k.id]-(k.stop?Math.round(k.stop*FPS):0));f=Math.min(f,mx);img=`${D}/fr/${k.id}/${String(f).padStart(4,'0')}.jpg`}}
  if(img&&img!=lastImg){await p.evaluate(([n,x])=>load(n,x),['v',b64(img,'image/jpeg')]);lastImg=img}
  const d=await p.evaluate(([t,k])=>{draw(t,k);return document.getElementById('c').toDataURL('image/jpeg',.94)},[t,k]);
  fs.writeFileSync(`${D}/out/${String(i).padStart(5,'0')}.jpg`,Buffer.from(d.split(',')[1],'base64'))}};
await Promise.all(Array.from({length:W},(_,k)=>one(k)));await b.close();console.log('кадров',N)})();
