// слои для движения: прозрачные PNG
const fs=require('fs');const {chromium}=require('playwright');
let s=fs.readFileSync('/home/user/matrica/probe/frames.js','utf8');s=s.slice(s.indexOf("const R="),s.indexOf("(async()=>"));
s=s.replace(/^const photo[\s\S]*$/m,'');eval(s.replace(/\bconst /g,'var ').replace(/\blet /g,'var '));
const svg=(x)=>`<meta charset=utf8><style>${css}body{background:transparent}</style><svg width=1920 height=1080>${defs}${x}</svg>`;
const base=`<path d="${all}" fill="#F7FAFA"/><path d="${all}" fill="#1B3FA0" fill-opacity=".62" filter="url(#brush)"/><path d="${all}" fill="none" stroke="#1B3FA0" stroke-width=3.5 stroke-opacity=.75 filter="url(#line)"/>`;
const clip=`<defs><mask id="dm"><path d="${don}" fill="#fff" filter="url(#chipedge)"/></mask></defs>`;
const rooster='M300 620C240 600 205 540 200 470C150 470 95 420 92 350C88 270 130 205 195 190C170 235 180 290 225 320C275 350 335 330 365 285C385 250 385 215 372 180C350 176 332 190 318 184C330 166 346 158 360 156C352 130 362 108 380 104C384 88 398 82 406 92C416 78 432 82 434 96C450 92 460 106 454 120C474 132 482 152 478 172L512 186L480 196C486 212 484 232 472 240C470 300 478 350 462 410C446 470 420 510 404 540C400 580 410 605 430 620Z';
const sheetS=sheet.replace(/<g filter="url\(#brush\)"><circle[\s\S]*?<\/g>/,'');
const ring=`<g transform="rotate(-3 1200 500)" filter="url(#brush)"><circle cx=1330 cy=700 r=128 fill="none" stroke="#1B3FA0" stroke-width=24 /><circle cx=1330 cy=700 r=101 fill="none" stroke="#1B3FA0" stroke-width=5 /></g>`;
const X0={bg:`<rect width=1920 height=1080 fill="#EEF2F1"/><g style="mix-blend-mode:multiply" opacity=".5"><rect width=1920 height=1080 filter="url(#glaze)"/></g><rect width=1920 height=1080 fill="url(#win)"/>`,
rim:`<g filter="url(#line)"><path d="M0 1018H1920" stroke="#1B3FA0" stroke-width="10"/><path d="M0 1036H1920" stroke="#1B3FA0" stroke-width="3"/></g>`,
near:`<g clip-path="inset(0 0 120 0)"><path d="${near}" fill="none" stroke="#1B3FA0" stroke-opacity=".22" stroke-width=3 filter="url(#line)"/></g>`,
map:base,piece:clip+`<g mask="url(#dm)">${base}</g>`,
clay:`<g transform="translate(-5 -5)"><path d="${don}" fill="#fff" stroke="#fff" stroke-width=16 filter="url(#chipedge)"/></g><path d="${don}" fill="#101B3A" fill-opacity=.35 transform="translate(3 3)" filter="url(#chipedge)"/><path d="${don}" fill="#B4623F" filter="url(#clay)"/>`,
cities:city('Киев',30.52,50.45)+city('Харьков',36.23,49.99,-182,-22)+city('Херсон',32.61,46.64,-172,2),sheet:sheetS,ring,
shadow:`<g transform="translate(760 75) scale(1.02)"><path d="${rooster}" fill="#101B3A"/></g>`};
seed=7;const cr=crack(0,972,1920);
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
for(const k in X0){await p.setContent(svg(X0[k]));await p.screenshot({path:`/home/user/matrica/probe/L/${k}.png`,omitBackground:true})}
fs.writeFileSync('/home/user/matrica/probe/L/data.json',JSON.stringify({crack:cr,css}));await b.close();console.log('слои готовы')})();
