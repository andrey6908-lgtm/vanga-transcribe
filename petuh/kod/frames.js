// Пробные кадры стиля «Белая глазурь». node frames.js
const {chromium}=require('playwright');const fs=require('fs');
const R='/home/user/matrica/';
const b64=(p,m)=>`data:${m};base64,`+fs.readFileSync(R+p).toString('base64');
const font=(fam,w,dir,name)=>['cyrillic','latin'].map(s=>`@font-face{font-family:${fam};font-weight:${w};src:url(${b64(`fonts/${dir}/files/${name}-${s}-${w}-normal.woff2`,'font/woff2')});unicode-range:${s=='latin'?'U+0000-00FF,U+2000-206F,U+2212':'U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116'}}`).join('');
const css=font('Onest',800,'onest','onest')+font('Golos',500,'golos-text','golos-text')+`
*{margin:0;box-sizing:border-box}body{width:1920px;height:1080px;overflow:hidden;background:#EEF2F1;position:relative;color:#101B3A;font-family:Golos;font-weight:500}
.bg{position:absolute;inset:0}.h{position:absolute;left:96px;width:640px;font:800 112px/1.04 Onest;letter-spacing:-3px}
.s{position:absolute;left:100px;width:590px;font-size:46px;line-height:1.25}
.src{position:absolute;right:96px;top:990px;font-size:38px;line-height:54px;background:#EEF2F1;padding:0 24px;border-radius:8px}
.tile{position:absolute;padding:24px;border-radius:44px;background:linear-gradient(135deg,#fff,#F6F9F9 45%,#E3E9E9);box-shadow:6px 8px 0 #101B3A2e,inset 3px 3px 0 #fff,inset -3px -3px 3px #c9d2d4}
.tile>div{width:100%;height:100%;border-radius:28px;border:5px solid #1B3FA0;background-size:cover;filter:saturate(.85)}
.num{position:absolute;width:190px;height:240px;border-radius:26px;background:linear-gradient(135deg,#fff,#F7FAFA 50%,#E1E8E8);box-shadow:6px 8px 0 #101B3A2e,inset 3px 3px 0 #fff,inset -4px -4px 4px #c9d2d4;font:800 180px/232px Onest;text-align:center;color:#1B3FA0}
svg{position:absolute;left:0;top:0}`;
let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
function crack(x0,y0,x1,step=14,amp=7){let p=`M${x0} ${y0}`,y=y0,br='';for(let x=x0+step;x<x1;x+=step*(.5+rnd())){y+=(rnd()-.5)*amp*2;y=Math.max(y0-16,Math.min(y0+16,y));p+=`L${x.toFixed(1)} ${y.toFixed(1)}`;if(rnd()<.09){let bx=x,by=y,d=rnd()<.7?-1:1;br+=`M${bx} ${by}`;for(let i=0;i<4+rnd()*4;i++){bx+=8+rnd()*12;by+=d*(5+rnd()*11);br+=`L${bx.toFixed(1)} ${by.toFixed(1)}`}}}return [p,br]}
const defs=`<defs>
<filter id="brush" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="3" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="9" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".012 .05" numOctaves="3" seed="9"/><feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1.5 .28" result="a"/><feComposite in="d" in2="a" operator="in"/></filter>
<filter id="line"><feTurbulence type="fractalNoise" baseFrequency=".04" numOctaves="2" seed="2"/><feDisplacementMap in="SourceGraphic" scale="5"/></filter>
<filter id="glaze" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".0035" numOctaves="3" seed="11" result="t"/><feDiffuseLighting in="t" surfaceScale="9" lighting-color="#fff" diffuseConstant="1.06"><feDistantLight azimuth="225" elevation="68"/></feDiffuseLighting></filter>
<filter id="clay" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves="4" seed="3" result="t"/><feDiffuseLighting in="t" surfaceScale="5" lighting-color="#C9744B" result="l"><feDistantLight azimuth="225" elevation="52"/></feDiffuseLighting><feTurbulence type="fractalNoise" baseFrequency=".05" numOctaves="3" seed="8" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="20" result="s"/><feComposite in="l" in2="s" operator="in"/></filter>
<filter id="chipedge" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".05" numOctaves="3" seed="8" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="20"/></filter>
<radialGradient id="win" cx=".12" cy=".05" r=".75"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>`;
const rim=(t)=>{const [p,b]=crack(0,972,1920*t);return `<g filter="url(#line)"><path d="M0 1018H1920" stroke="#1B3FA0" stroke-width="10"/><path d="M0 1036H1920" stroke="#1B3FA0" stroke-width="3"/></g><path d="${p}" fill="none" stroke="#101B3A" stroke-opacity=".75" stroke-width="2.6"/><path d="${b}" fill="none" stroke="#101B3A" stroke-opacity=".5" stroke-width="1.5"/>`};
const page=(svg,html,t,src)=>`<meta charset=utf8><style>${css}</style><svg width=1920 height=1080>${defs}<rect width=1920 height=1080 fill="#EEF2F1"/><g style="mix-blend-mode:multiply" opacity=".5"><rect width=1920 height=1080 filter="url(#glaze)"/></g><rect width=1920 height=1080 fill="url(#win)"/>${svg}${rim(t)}</svg>${html}<div class=src>${src}</div>`;
// карта
const ua=JSON.parse(fs.readFileSync(R+'geo/ua.json')),a0=JSON.parse(fs.readFileSync(R+'geo/adm0.json'));
const K=Math.cos(48.5*Math.PI/180),S=86,X=x=>1275+(x-31.2)*K*S*1.02,Y=y=>505-(y-48.5)*S*1.02;
const geo=g=>(g.type=='Polygon'?[g.coordinates]:g.coordinates).map(p=>p.map(r=>'M'+r.map(c=>X(c[0]).toFixed(1)+' '+Y(c[1]).toFixed(1)).join('L')+'Z').join('')).join('');
const P=c=>ua.features.filter(f=>c.includes(f.properties.iso_3166_2)).map(f=>geo(f.geometry)).join('');
const all=P(ua.features.map(f=>f.properties.iso_3166_2)),don=P(['UA-09','UA-14']);
const near=a0.features.filter(f=>['RUS','BLR','POL','SVK','HUN','ROU','MDA','BGR','TUR','GEO','LTU','LVA'].includes(f.properties.ADM0_A3)).map(f=>geo(f.geometry)).join('');
const city=(n,x,y,dx=18,dy=14,c='#101B3A')=>`<circle cx=${X(x)} cy=${Y(y)} r=9 fill="#1B3FA0" stroke="#fff" stroke-width=3 /><text x=${X(x)+dx} y=${Y(y)+dy} font-family=Golos font-size=42 fill="${c}" stroke="#F4F7F7" stroke-width=9 paint-order=stroke>${n}</text>`;
const map=`<g clip-path="inset(0 0 120 0)"><path d="${near}" fill="none" stroke="#1B3FA0" stroke-opacity=".22" stroke-width=3 filter="url(#line)"/></g><path d="${all}" fill="#F7FAFA"/><path d="${all}" fill="#1B3FA0" fill-opacity=".62" filter="url(#brush)"/><path d="${all}" fill="none" stroke="#1B3FA0" stroke-width=3.5 stroke-opacity=.75 filter="url(#line)"/>
<g transform="translate(-5 -5)"><path d="${don}" fill="#fff" stroke="#fff" stroke-width=16 filter="url(#chipedge)"/></g><path d="${don}" fill="#101B3A" fill-opacity=.35 transform="translate(3 3)" filter="url(#chipedge)"/><path d="${don}" fill="#B4623F" filter="url(#clay)"/>
${city('Киев',30.52,50.45)}${city('Харьков',36.23,49.99,-182,-22)}${city('Херсон',32.61,46.64,-172,2)}`;
// стол: лист и кольцо
const lines=Array.from({length:13},(_,i)=>`<rect x=900 y=${205+i*46} width=${[520,585,560,590,430,0,575,590,540,588,300,0,410][i]} height=11 rx=5 fill="#8E9DB8" opacity=.5 />`).join('');
const sheet=`<g transform="rotate(-3 1200 500)"><path d="M828 112H1552V930H828Z" fill="#101B3A" opacity=.2 transform="translate(8 10)"/><path d="M828 112H1552V930H828Z" fill="#fff"/>${lines}<g filter="url(#brush)"><circle cx=1330 cy=700 r=128 fill="none" stroke="#1B3FA0" stroke-width=24 /><circle cx=1330 cy=700 r=101 fill="none" stroke="#1B3FA0" stroke-width=5 /></g></g>`;
const photo=(f,pos)=>`<div style="background-image:url(${b64('photo/'+f,'image/jpeg')});background-position:${pos}"></div>`;
const F={
'1_hronika':()=>page('',`<div class=h style="top:250px">Аляска</div><div class=s style="top:395px">август 2025</div><div class=tile style="left:640px;top:155px;width:1216px;height:706px">${photo('../probe/al.jpg','center')}</div>`,.56,'C-SPAN'),
'2_stol':()=>page(sheet,`<div class=h style="top:330px">мир<br>лежал<br>на столе</div>`,.12,'апрель 2022'),
'3_karta':()=>page(map,`<div class=h style="top:230px;width:560px;font-size:104px">Донбасс</div><div class=s style="top:370px;width:470px">весь торг сжался<br>до одного<br>куска карты</div>`,.62,'карта схематичная'),
'4_chislo':()=>page('',[6,0,0,0].map((n,k)=>`<div class=num style="left:${800+k*250+(k?30:0)}px;top:250px;width:226px;height:290px;font-size:215px;line-height:278px">${n}</div>`).join('')+`<div class=h style="top:330px">Стамбул</div><div class=s style="top:475px">2025</div><div class=h style="left:800px;top:600px;width:1000px">мёртвых</div>`,.5,'по договорённости сторон')};
(async()=>{const b=await chromium.launch();await Promise.all(Object.entries(F).map(async([n,f])=>{let h;try{h=f()}catch(e){console.log(n,'пропуск',e.message);return}const p=await b.newPage({viewport:{width:1920,height:1080}});await p.setContent(h);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:R+`probe/${n}.png`});console.log(n)}));await b.close()})();
