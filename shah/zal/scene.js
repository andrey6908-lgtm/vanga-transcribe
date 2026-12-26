// ШАХМАТНЫЙ СУД — Дело 1, КОНЦЕПЦИЯ А «ЗАЛ СУДА». Three.js, детерминированный renderFrame(n) → dataURL jpg.
// Зал: тёмное дерево, прожекторы, пыль в лучах; стол улик с доской и часами; судейская кафедра с судьёй-конём в парике и молотком.
// 2D-слой (надписи, штампы, Эло, секундомер) накладывается потом в Python (delo1_a_post.py) — здесь только мир и камера.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const FPS = 30, Wd = 1920, Hd = 1080;
const q = new URLSearchParams(location.search); const SUBS = Number(q.get('subs') || 1);
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setSize(Wd, Hd); renderer.setPixelRatio(1); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05; renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x070607); scene.fog = new THREE.FogExp2(0x0a0809, 0.075);
const pmrem = new THREE.PMREMGenerator(renderer); scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.25;
const camera = new THREE.PerspectiveCamera(32, Wd / Hd, 0.02, 60);

// ───────── материалы
const woodDark = new THREE.MeshStandardMaterial({ color: 0x3a2416, roughness: 0.55, metalness: 0.05 });
const woodMid = new THREE.MeshStandardMaterial({ color: 0x6b4426, roughness: 0.5, metalness: 0.04 });
const woodLight = new THREE.MeshStandardMaterial({ color: 0xa8743e, roughness: 0.45 });
const ivory = new THREE.MeshPhysicalMaterial({ color: 0xeadfc6, roughness: 0.32, clearcoat: 0.35, clearcoatRoughness: 0.3 });
const ebony = new THREE.MeshPhysicalMaterial({ color: 0x17131a, roughness: 0.28, clearcoat: 0.5, clearcoatRoughness: 0.25 });
const brass = new THREE.MeshStandardMaterial({ color: 0xc9a24a, roughness: 0.35, metalness: 0.9 });
const felt = new THREE.MeshStandardMaterial({ color: 0x1d3a2a, roughness: 0.95 });
const white = new THREE.MeshStandardMaterial({ color: 0xf4f1ea, roughness: 0.8 });
const redMat = new THREE.MeshStandardMaterial({ color: 0x8a1c16, roughness: 0.6 });

// ───────── зал
function box(w, h, d, mat, x, y, z, cast = true) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); m.castShadow = cast; m.receiveShadow = true; scene.add(m); return m; }
const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.MeshStandardMaterial({ color: 0x2a1a10, roughness: 0.6, metalness: 0.08 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
// паркет: светлые полосы
for (let i = -14; i <= 14; i++) { const s = new THREE.Mesh(new THREE.PlaneGeometry(0.02, 30), new THREE.MeshStandardMaterial({ color: 0x160d08, roughness: 0.9 })); s.rotation.x = -Math.PI / 2; s.position.set(i * 0.5, 0.001, 0); scene.add(s); }
// задняя стена с панелями
box(16, 7, 0.3, woodDark, 0, 3.5, -5.2, false);
for (let i = -7; i <= 7; i++) box(0.9, 4.2, 0.08, woodMid, i * 1.05, 2.3, -5.0, false);
box(16, 0.3, 0.4, woodLight, 0, 4.45, -5.0, false);
// кафедра судьи
const bench = new THREE.Group(); scene.add(bench); bench.position.set(0, 0, -3.2);
bench.add(Object.assign(new THREE.Mesh(new THREE.BoxGeometry(4.6, 1.35, 1.1), woodMid), { castShadow: true, receiveShadow: true, position: new THREE.Vector3(0, 0.675, 0) }));
bench.add(Object.assign(new THREE.Mesh(new THREE.BoxGeometry(4.8, 0.12, 1.3), woodLight), { castShadow: true, receiveShadow: true, position: new THREE.Vector3(0, 1.41, 0) }));
bench.add(Object.assign(new THREE.Mesh(new THREE.BoxGeometry(4.6, 0.35, 0.06), woodDark), { position: new THREE.Vector3(0, 1.2, 0.56) }));
// эмблема: латунный круг с ладьёй-пластиной
const emblem = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.04, 16, 64), brass); emblem.position.set(0, 2.9, -4.9); scene.add(emblem);
const emblemDisk = new THREE.Mesh(new THREE.CircleGeometry(0.4, 48), new THREE.MeshStandardMaterial({ color: 0x5a3a1c, roughness: 0.5 })); emblemDisk.position.set(0, 2.9, -4.92); scene.add(emblemDisk);
// лампы на кафедре (зелёные банкирские)
const lampPts = [];
for (const lx of [-1.7, 1.7]) {
  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.09, 0.04, 24), brass); base.position.set(lx, 1.49, -3.3); scene.add(base);
  const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.32, 12), brass); stem.position.set(lx, 1.66, -3.3); scene.add(stem);
  const shade = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.22, 0.14, 32, 1, true), new THREE.MeshStandardMaterial({ color: 0x1f5a3a, roughness: 0.4, metalness: 0.3, side: THREE.DoubleSide })); shade.position.set(lx, 1.84, -3.3); scene.add(shade);
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.035, 16, 16), new THREE.MeshBasicMaterial({ color: 0xffe2a8 })); bulb.position.set(lx, 1.8, -3.3); scene.add(bulb);
  const pl = new THREE.PointLight(0xffd79a, 2.2, 4.5, 2); pl.position.set(lx, 1.76, -3.2); scene.add(pl); lampPts.push(pl);
}
// стол улик
const table = new THREE.Group(); scene.add(table); table.position.set(0, 0, -0.2);
table.add(Object.assign(new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.07, 1.1), woodMid), { castShadow: true, receiveShadow: true, position: new THREE.Vector3(0, 0.76, 0) }));
table.add(Object.assign(new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.004, 0.8), felt), { receiveShadow: true, position: new THREE.Vector3(0, 0.797, 0) }));
for (const [x, z] of [[-0.85, -0.45], [0.85, -0.45], [-0.85, 0.45], [0.85, 0.45]]) table.add(Object.assign(new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.05, 0.73, 16), woodDark), { castShadow: true, position: new THREE.Vector3(x, 0.365, z) }));
const TY = 0.8; // поверхность стола

// ───────── доска
const SQ = 0.06; const boardG = new THREE.Group(); table.add(boardG); boardG.position.set(-0.18, TY, 0.0);
const lightSq = new THREE.MeshPhysicalMaterial({ color: 0xd9c39a, roughness: 0.25, clearcoat: 0.6 }); const darkSq = new THREE.MeshPhysicalMaterial({ color: 0x4a2e1c, roughness: 0.25, clearcoat: 0.6 });
for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) { const m = new THREE.Mesh(new THREE.BoxGeometry(SQ, 0.012, SQ), (r + c) % 2 ? darkSq : lightSq); m.position.set((c - 3.5) * SQ, 0.006, (3.5 - r) * SQ); m.receiveShadow = true; m.castShadow = true; boardG.add(m); }
const rim = new THREE.Mesh(new THREE.BoxGeometry(8 * SQ + 0.05, 0.014, 8 * SQ + 0.05), woodDark); rim.position.y = 0.004; rim.receiveShadow = true; boardG.add(rim);
function sqPos(s) { const c = 'abcdefgh'.indexOf(s[0]); const r = Number(s[1]) - 1; return new THREE.Vector3((c - 3.5) * SQ, 0.012, (3.5 - r) * SQ); }
const hlSq = new THREE.Mesh(new THREE.PlaneGeometry(SQ * 0.96, SQ * 0.96), new THREE.MeshBasicMaterial({ color: 0xff3b2e, transparent: true, opacity: 0.0, side: THREE.DoubleSide })); hlSq.rotation.x = -Math.PI / 2; hlSq.position.copy(sqPos('d1')).add(new THREE.Vector3(0, 0.002, 0)); boardG.add(hlSq);

// ───────── фигуры (тела вращения + конь выдавливанием)
const PH = 0.085; // высота пешки
function lathe(pts, mat, h) { const g = new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r * h * 0.55, y * h)), 48); g.computeVertexNormals(); const m = new THREE.Mesh(g, mat); m.castShadow = true; m.receiveShadow = true; return m; }
const PROF = {
  P: [[0, 0], [0.5, 0], [0.5, 0.08], [0.38, 0.14], [0.26, 0.26], [0.2, 0.42], [0.28, 0.5], [0.3, 0.56], [0.18, 0.6], [0.3, 0.72], [0.36, 0.82], [0.3, 0.92], [0.16, 0.98], [0, 1]],
  R: [[0, 0], [0.5, 0], [0.5, 0.1], [0.36, 0.16], [0.3, 0.3], [0.28, 0.7], [0.36, 0.76], [0.4, 0.8], [0.4, 1.0], [0.3, 1.0], [0.3, 0.92], [0, 0.92]],
  B: [[0, 0], [0.5, 0], [0.5, 0.08], [0.36, 0.14], [0.24, 0.3], [0.18, 0.5], [0.28, 0.58], [0.2, 0.64], [0.3, 0.76], [0.26, 0.9], [0.14, 0.96], [0.1, 1.0], [0.0, 1.08]],
  Q: [[0, 0], [0.54, 0], [0.54, 0.08], [0.4, 0.14], [0.26, 0.3], [0.2, 0.55], [0.3, 0.64], [0.22, 0.7], [0.38, 0.86], [0.42, 0.96], [0.3, 1.0], [0.3, 1.06], [0.0, 1.1]],
  K: [[0, 0], [0.54, 0], [0.54, 0.08], [0.4, 0.14], [0.26, 0.3], [0.2, 0.58], [0.32, 0.66], [0.24, 0.72], [0.4, 0.9], [0.4, 1.0], [0.24, 1.04], [0.08, 1.06], [0, 1.08]],
};
const PHI = { P: 1.0, R: 1.15, B: 1.4, Q: 1.75, K: 1.9, N: 1.35 };
const KNIGHT = [[0.3, 0], [0.74, 0], [0.74, 0.08], [0.64, 0.14], [0.6, 0.32], [0.68, 0.44], [0.8, 0.56], [0.84, 0.7], [0.74, 0.8], [0.6, 0.86], [0.52, 1.0], [0.44, 0.99], [0.4, 0.9], [0.26, 0.88], [0.14, 0.78], [0.08, 0.66], [0.14, 0.6], [0.24, 0.62], [0.26, 0.5], [0.2, 0.4], [0.26, 0.24], [0.34, 0.12], [0.3, 0.08]];
function knight(mat, h) {
  const sh = new THREE.Shape(KNIGHT.map(([x, y]) => new THREE.Vector2((x - 0.47) * h * 0.9, y * h)));
  const g = new THREE.ExtrudeGeometry(sh, { depth: h * 0.26, bevelEnabled: true, bevelThickness: h * 0.05, bevelSize: h * 0.04, bevelSegments: 4, curveSegments: 12 }); g.translate(0, 0, -h * 0.13);
  const m = new THREE.Mesh(g, mat); m.castShadow = true; m.receiveShadow = true;
  const base = new THREE.Mesh(new THREE.CylinderGeometry(h * 0.24, h * 0.28, h * 0.08, 32), mat); base.position.y = h * 0.04; base.castShadow = true;
  const grp = new THREE.Group(); grp.add(base); m.position.y = h * 0.06; grp.add(m); return grp;
}
function piece(kind, mat) {
  const h = PH * PHI[kind]; let m;
  if (kind === 'N') m = knight(mat, h);
  else { m = lathe(PROF[kind], mat, h); if (kind === 'K') { const c1 = new THREE.Mesh(new THREE.BoxGeometry(h * 0.05, h * 0.18, h * 0.05), mat); c1.position.y = h * 1.14; const c2 = new THREE.Mesh(new THREE.BoxGeometry(h * 0.14, h * 0.05, h * 0.05), mat); c2.position.y = h * 1.14; const g = new THREE.Group(); g.add(m, c1, c2); m = g; }
    if (kind === 'Q') { for (let i = 0; i < 6; i++) { const b = new THREE.Mesh(new THREE.SphereGeometry(h * 0.045, 12, 12), mat); b.position.set(Math.cos(i / 6 * Math.PI * 2) * h * 0.2, h * 1.0, Math.sin(i / 6 * Math.PI * 2) * h * 0.2); b.castShadow = true; (m.isGroup ? m : (m = groupOf(m))).add(b); } } }
  m.userData.h = h; return m;
}
function groupOf(mesh) { const g = new THREE.Group(); g.add(mesh); return g; }
const pieces = {};
function put(name, kind, mat, sq) { const p = piece(kind, mat); p.position.copy(sqPos(sq)); boardG.add(p); pieces[name] = p; p.userData.sq = sq; return p; }
// позиция дела: белые K e1, R a1, P d2 f2 g2 h2; чёрные k e8, r a8, p g7 h7, b b5, n c6
put('wK', 'K', ivory, 'e1'); put('wR', 'R', ivory, 'a1'); put('wPd', 'P', ivory, 'd2'); put('wPf', 'P', ivory, 'f2'); put('wPg', 'P', ivory, 'g2'); put('wPh', 'P', ivory, 'h2');
put('bK', 'K', ebony, 'e8'); put('bR', 'R', ebony, 'a8'); put('bPg', 'P', ebony, 'g7'); put('bPh', 'P', ebony, 'h7'); put('bB', 'B', ebony, 'b5'); put('bN', 'N', ebony, 'c6');
// снятая белая ладья — лежит у края стола; потом взлетит и перевернётся на d1
const flipRook = piece('R', ivory); flipRook.position.set(0.33, 0.0, 0.35); flipRook.rotation.z = Math.PI / 2; flipRook.position.y = PH * 1.15 * 0.5 * 0.55; boardG.add(flipRook);
// снятые фигуры кучкой
for (const [k, mat, x, z, rz] of [['P', ebony, 0.36, 0.28, 1.4], ['P', ivory, 0.4, 0.42, -1.5], ['B', ivory, 0.46, 0.3, 1.6], ['N', ebony, 0.43, 0.2, 0]]) { const p = piece(k, mat); p.position.set(x, 0.02, z); p.rotation.z = rz; boardG.add(p); }
// чёрный ферзь — лежит у чёрного края под тёмной тканью (в «кулаке»)
const bQ = piece('Q', ebony); bQ.position.set(-0.05, 0.03, -0.46); bQ.rotation.z = Math.PI / 2; bQ.rotation.y = 0.6; boardG.add(bQ);
const cloth = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.05, 0.14), new THREE.MeshStandardMaterial({ color: 0x14121a, roughness: 1 })); cloth.position.set(-0.02, TY + 0.03, -0.66); cloth.castShadow = true; table.add(cloth);
// призрачные варианты превращения над d1 (ферзь, ладья, слон, конь)
const ghosts = []; const ghostMat = new THREE.MeshStandardMaterial({ color: 0xffe9b0, transparent: true, opacity: 0.0, emissive: 0xffc46a, emissiveIntensity: 0.6 });
['Q', 'R', 'B', 'N'].forEach((k, i) => { const g = piece(k, ghostMat); g.position.copy(sqPos('d1')).add(new THREE.Vector3((i - 1.5) * 0.075, 0.12, -0.05)); g.visible = false; boardG.add(g); ghosts.push(g); });

// ───────── коробка фигур (пустая ячейка ферзя)
const boxG = new THREE.Group(); table.add(boxG); boxG.position.set(0.55, TY, -0.12);
boxG.add(Object.assign(new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.05, 0.22), woodMid), { castShadow: true, receiveShadow: true, position: new THREE.Vector3(0, 0.025, 0) }));
const slotMat = new THREE.MeshStandardMaterial({ color: 0x2a0f0a, roughness: 1 }); const emptySlot = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.012, 0.09), new THREE.MeshStandardMaterial({ color: 0x4a0d0a, emissive: 0xff2a1a, emissiveIntensity: 0.0, roughness: 1 }));
for (let i = 0; i < 6; i++) { const s = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.012, 0.09), slotMat); s.position.set((i - 2.5) * 0.056, 0.05, 0.05); boxG.add(s); if (i === 1) { emptySlot.position.copy(s.position); boxG.add(emptySlot); } else { const p = piece(['K', 'Q', 'R', 'B', 'N', 'P'][i], ebony); p.scale.setScalar(0.9); p.rotation.z = Math.PI / 2; p.position.set(s.position.x, 0.08, 0.05); boxG.add(p); } }

// ───────── часы
const clockG = new THREE.Group(); table.add(clockG); clockG.position.set(0.5, TY, 0.3);
clockG.add(Object.assign(new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.1, 0.08), new THREE.MeshStandardMaterial({ color: 0xe8dcc0, roughness: 0.5 })), { castShadow: true, position: new THREE.Vector3(0, 0.05, 0) }));
function digitsTexture(txt, red) { const c = document.createElement('canvas'); c.width = 256; c.height = 128; const g = c.getContext('2d'); g.fillStyle = '#121014'; g.fillRect(0, 0, 256, 128); g.fillStyle = red ? '#ff4a3a' : '#e8e8e0'; g.font = 'bold 96px DejaVu Sans, Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 128, 70); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
const dispL = new THREE.Mesh(new THREE.PlaneGeometry(0.1, 0.05), new THREE.MeshBasicMaterial({ map: digitsTexture('0:31', false) })); dispL.position.set(-0.062, 0.05, 0.041); clockG.add(dispL);
const dispR = new THREE.Mesh(new THREE.PlaneGeometry(0.1, 0.05), new THREE.MeshBasicMaterial({ map: digitsTexture('0:06', true) })); dispR.position.set(0.062, 0.05, 0.041); clockG.add(dispR);
const btnL = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.03, 24), new THREE.MeshStandardMaterial({ color: 0x333038, roughness: 0.5 })); btnL.position.set(-0.062, 0.115, 0); clockG.add(btnL);
const btnR = btnL.clone(); btnR.position.x = 0.062; clockG.add(btnR);
const clockLight = new THREE.PointLight(0xff5a40, 0.0, 0.5, 2); clockLight.position.set(0.062, 0.08, 0.12); clockG.add(clockLight);
let curDigits = '0:06'; function setDigits(txt) { if (txt !== curDigits) { curDigits = txt; dispR.material.map = digitsTexture(txt, true); dispR.material.needsUpdate = true; } }

// ───────── судья-конь на кафедре: большой конь, парик из белых сфер, воротник, молоток
const judge = new THREE.Group(); bench.add(judge); judge.position.set(0, 1.47, -0.15);
const jBody = knight(new THREE.MeshPhysicalMaterial({ color: 0x1a1216, roughness: 0.3, clearcoat: 0.6 }), 0.95); jBody.rotation.y = Math.PI * 0.55; judge.add(jBody);
const wig = new THREE.Group(); judge.add(wig);
for (let i = 0; i < 14; i++) { const a = (i / 14) * Math.PI * 1.1 - Math.PI * 0.05; const s = new THREE.Mesh(new THREE.SphereGeometry(0.075 - (i % 2) * 0.012, 18, 18), white); s.position.set(Math.cos(a) * 0.26, 0.86 - Math.abs(Math.sin(a)) * 0.08 - (i % 2) * 0.06, Math.sin(a) * 0.2 - 0.02); s.castShadow = true; wig.add(s); }
const wigTop = new THREE.Mesh(new THREE.SphereGeometry(0.2, 24, 24), white); wigTop.scale.set(1.3, 0.6, 1.1); wigTop.position.set(0, 0.98, -0.02); wigTop.castShadow = true; wig.add(wigTop);
const jabot = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.22, 0.03), white); jabot.position.set(0.08, 0.2, 0.17); judge.add(jabot);
const gavel = new THREE.Group(); bench.add(gavel); gavel.position.set(0.95, 1.47, 0.2);
const gHandle = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.018, 0.42, 16), woodLight); gHandle.rotation.z = Math.PI / 2; gHandle.position.x = 0.2; gHandle.castShadow = true; gavel.add(gHandle);
const gHead = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.2, 24), woodDark); gHead.rotation.x = Math.PI / 2; gHead.position.x = 0.42; gHead.castShadow = true; gavel.add(gHead);
const gBlock = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.11, 0.03, 32), woodDark); gBlock.position.set(1.4, 1.485, 0.2); bench.add(gBlock);
// табличка «ДЕЛО № 1» на кафедре
function labelTexture(txt, sub) { const c = document.createElement('canvas'); c.width = 1024; c.height = 256; const g = c.getContext('2d'); g.fillStyle = '#2b1a10'; g.fillRect(0, 0, 1024, 256); g.strokeStyle = '#c9a24a'; g.lineWidth = 10; g.strokeRect(14, 14, 996, 228); g.fillStyle = '#e8d7a8'; g.font = 'bold 110px DejaVu Sans, Arial'; g.textAlign = 'center'; g.fillText(txt, 512, sub ? 120 : 160); if (sub) { g.font = '54px DejaVu Sans, Arial'; g.fillText(sub, 512, 205); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
const plate = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.2), new THREE.MeshStandardMaterial({ map: labelTexture('ДЕЛО № 1', 'ПЕРЕВЁРНУТАЯ ЛАДЬЯ'), roughness: 0.6 })); plate.position.set(-1.0, 1.25, 0.6); bench.add(plate);

// ───────── фото-улики (рамки на столе, поднимаются)
const texLoader = new THREE.TextureLoader(); const photos = {};
function photoFrame(name, url, w) {
  const g = new THREE.Group(); const fr = new THREE.Mesh(new THREE.BoxGeometry(w + 0.03, w * 0.72 + 0.03, 0.012), woodDark); fr.castShadow = true; g.add(fr);
  const pl = new THREE.Mesh(new THREE.PlaneGeometry(w, w * 0.72), new THREE.MeshStandardMaterial({ color: 0x888888, roughness: 0.7 })); pl.position.z = 0.007; g.add(pl);
  texLoader.load(url, t => { t.colorSpace = THREE.SRGBColorSpace; pl.material.map = t; pl.material.color.set(0xffffff); pl.material.needsUpdate = true; });
  g.visible = false; table.add(g); photos[name] = g; return g;
}
photoFrame('nor', '../sbor_out_delo1/noritsyn/noritsyn_06.jpg', 0.3); photoFrame('sam', '../sbor_out_delo1/sambuev/sambuev_02.jpg', 0.3); photoFrame('clk', '../sbor_out_delo1/blitz_clock/blitz_clock_01.jpg', 0.42);

// ───────── свет
scene.add(new THREE.HemisphereLight(0x3a2f3a, 0x120a08, 0.35));
const key = new THREE.SpotLight(0xffd9a8, 90, 9, Math.PI / 7, 0.45, 1.6); key.position.set(0.8, 3.6, 1.6); key.target = table; key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0004; key.shadow.radius = 3; scene.add(key);
const judgeSpot = new THREE.SpotLight(0xfff0d0, 0, 10, Math.PI / 8, 0.5, 1.5); judgeSpot.position.set(-1.2, 4.2, -0.6); judgeSpot.target = judge; judgeSpot.castShadow = true; judgeSpot.shadow.mapSize.set(1024, 1024); scene.add(judgeSpot);
const rimL = new THREE.DirectionalLight(0x6a86b8, 0.9); rimL.position.set(-3, 2.5, -4); scene.add(rimL);
const redFlash = new THREE.PointLight(0xff2a1a, 0, 6, 2); redFlash.position.set(0, 2.2, -1.5); scene.add(redFlash);
// пыль в лучах
const dustN = 2200; const dustPos = new Float32Array(dustN * 3); const dustSeed = [];
for (let i = 0; i < dustN; i++) { dustPos[i * 3] = (Math.random() - 0.5) * 6; dustPos[i * 3 + 1] = Math.random() * 3.5; dustPos[i * 3 + 2] = (Math.random() - 0.5) * 6 - 1; dustSeed.push(Math.random() * 6.28); }
const dustGeo = new THREE.BufferGeometry(); dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3));
const dust = new THREE.Points(dustGeo, new THREE.PointsMaterial({ color: 0xffe6c0, size: 0.012, transparent: true, opacity: 0.55, sizeAttenuation: true, depthWrite: false })); scene.add(dust);
// лучи: конусы с лёгкой прозрачностью
function beam(x, y, z, tx, tz, r, op) { const g = new THREE.ConeGeometry(r, y, 32, 1, true); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: 0xffd9a0, transparent: true, opacity: op, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })); m.position.set((x + tx) / 2, y / 2, (z + tz) / 2); m.lookAt(tx, 0, tz); m.rotateX(Math.PI / 2); m.rotateX(Math.PI); scene.add(m); return m; }
const beam1 = beam(0.8, 3.6, 1.6, 0, -0.2, 0.9, 0.035); const beam2 = beam(-1.2, 4.2, -0.6, 0, -3.3, 0.7, 0.0);

// ───────── тайминг реплик и планы
let TL = null, SHOTS = [], TOTAL = 0;
const sm = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); }; const lerp = (a, b, t) => a + (b - a) * t;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
// позиции камеры: [from, to] и точка взгляда [from, to]
const CAM = {
  wide: [V(2.4, 1.6, 3.2), V(1.6, 1.3, 2.4), V(0, 0.9, -0.6), V(0, 0.95, -0.5)],
  boardLow: [V(-0.5, 1.0, 0.9), V(-0.1, 0.95, 0.75), V(-0.18, 0.82, -0.1), V(-0.18, 0.82, -0.2)],
  boardD: [V(-0.32, 1.02, 0.55), V(-0.3, 0.96, 0.45), V(-0.21, 0.81, 0.02), V(-0.21, 0.82, 0.0)],
  box: [V(0.75, 1.0, 0.45), V(0.6, 0.98, 0.3), V(0.55, 0.82, -0.3), V(0.55, 0.83, -0.32)],
  queen: [V(-0.4, 1.0, -0.5), V(-0.25, 0.95, -0.55), V(-0.2, 0.82, -0.7), V(-0.2, 0.82, -0.72)],
  rookFlip: [V(0.1, 0.98, 0.55), V(-0.45, 1.0, 0.35), V(-0.2, 0.84, -0.1), V(-0.2, 0.86, -0.1)],
  clock: [V(0.55, 0.95, 0.72), V(0.52, 0.92, 0.62), V(0.5, 0.84, 0.1), V(0.5, 0.85, 0.1)],
  toJudge: [V(0.9, 1.3, 1.2), V(0.2, 1.8, -0.6), V(0, 1.6, -3.0), V(0, 2.1, -3.3)],
  judgeFace: [V(0.9, 2.3, -1.8), V(0.6, 2.25, -2.0), V(0.1, 2.15, -3.3), V(0.1, 2.2, -3.3)],
  judgeLow: [V(0.4, 1.3, -1.2), V(0.2, 1.4, -1.4), V(0, 2.3, -3.4), V(0, 2.3, -3.4)],
  orbitA: [V(1.4, 1.4, 1.4), V(-1.4, 1.3, 1.5), V(-0.1, 0.85, -0.2), V(-0.1, 0.85, -0.2)],
  orbitB: [V(-1.5, 1.2, 0.9), V(-1.1, 1.0, -0.9), V(-0.2, 0.85, -0.2), V(-0.2, 0.85, -0.2)],
  plate: [V(-1.4, 1.5, -1.2), V(-1.1, 1.4, -1.6), V(-1.0, 1.25, -2.6), V(-1.0, 1.25, -2.6)],
  photos: [V(0.0, 1.25, 1.5), V(0.0, 1.15, 1.1), V(0.0, 1.05, -0.2), V(0.0, 1.05, -0.2)],
  ghosts: [V(-0.55, 1.05, 0.4), V(-0.4, 1.0, 0.35), V(-0.21, 0.9, 0.0), V(-0.21, 0.9, 0.0)],
  rookOrbit: [V(-0.5, 0.92, 0.2), V(0.05, 0.9, 0.35), V(-0.21, 0.84, 0.0), V(-0.21, 0.84, 0.0)],
  gavel: [V(1.7, 1.9, -1.6), V(1.5, 1.8, -1.9), V(1.2, 1.5, -3.0), V(1.2, 1.5, -3.0)],
  pullBack: [V(0.5, 1.4, 1.5), V(2.8, 1.9, 4.2), V(0, 1.1, -1.0), V(0, 1.2, -1.2)],
  result: [V(0.5, 1.1, 0.6), V(0.3, 1.0, 0.4), V(0.0, 0.85, -0.35), V(0.0, 0.85, -0.35)],
};
function camSet(name, k) { const [a, b, la, lb] = CAM[name]; camera.position.lerpVectors(a, b, sm(k)); const look = new THREE.Vector3().lerpVectors(la, lb, sm(k)); camera.lookAt(look); }

// план по репликам: массив [доля, камера, действие]
const PLAN = {
  1: [[0.55, 'wide', 'intro'], [0.45, 'clock', 'tick6']],
  2: [[0.4, 'boardD', 'pawnRun'], [0.3, 'box', 'emptySlot'], [0.3, 'queen', 'queenHidden']],
  3: [[0.6, 'rookFlip', 'flip'], [0.4, 'rookOrbit', 'flipped']],
  4: [[0.34, 'clock', 'press'], [0.33, 'boardLow', 'flipped'], [0.33, 'toJudge', 'judgeOn']],
  5: [[1.0, 'judgeLow', 'bang1']], 6: [[1.0, 'orbitA', 'flipped']], 7: [[1.0, 'orbitB', 'flipped']], 8: [[1.0, 'gavel', 'bang2']],
  9: [[1.0, 'plate', 'plate']], 10: [[1.0, 'photos', 'photos']],
  11: [[0.55, 'ghosts', 'ghostsIn'], [0.45, 'ghosts', 'ghostQueen']],
  12: [[0.45, 'box', 'emptySlot'], [0.55, 'clock', 'tick3']],
  13: [[1.0, 'rookOrbit', 'flipped']], 14: [[1.0, 'judgeFace', 'gavelUp']], 15: [[1.0, 'judgeLow', 'verdict']],
  16: [[1.0, 'orbitA', 'flipped']], 17: [[1.0, 'result', 'result']], 18: [[1.0, 'pullBack', 'end']],
};
function buildShots() {
  const ns = Object.keys(TL).map(Number).sort((a, b) => a - b); const end = TL[ns[ns.length - 1]].end + 1.0; SHOTS = [];
  ns.forEach((n, i) => {
    let t0 = TL[n].start, t1 = i + 1 < ns.length ? TL[ns[i + 1]].start : end;
    if (n === 14 && TL[15]) t1 = TL[15].start - 3.0;
    if (n === 15) SHOTS.push({ t0: t0 - 3.0, t1: t0, cam: 'judgeFace', act: 'pause' });
    const parts = PLAN[n] || [[1.0, 'wide', 'flipped']]; const tot = parts.reduce((s, p) => s + p[0], 0); let tt = t0;
    for (const [f, cam, act] of parts) { const d = (t1 - t0) * f / tot; SHOTS.push({ t0: tt, t1: tt + d, cam, act }); tt += d; }
  });
  TOTAL = end;
}
const pawnStart = sqPos('d2'), pawnEnd = sqPos('d1');
function applyState(t) {
  // состояние мира — функция абсолютного времени (детерминировано)
  const s = SHOTS.find(x => t >= x.t0 && t < x.t1) || SHOTS[SHOTS.length - 1]; const k = (t - s.t0) / Math.max(0.01, s.t1 - s.t0); const tl = t - s.t0;
  camSet(s.cam, k);
  // дрожь руки — микродвижение камеры
  camera.position.x += Math.sin(t * 1.7) * 0.004 + Math.sin(t * 4.3) * 0.002; camera.position.y += Math.cos(t * 2.1) * 0.003;
  // пыль
  const pa = dust.geometry.attributes.position.array; for (let i = 0; i < dustN; i++) { pa[i * 3] = dustPos[i * 3] + Math.sin(t * 0.3 + dustSeed[i]) * 0.15; pa[i * 3 + 1] = dustPos[i * 3 + 1] + Math.sin(t * 0.17 + dustSeed[i] * 2) * 0.1; } dust.geometry.attributes.position.needsUpdate = true;
  // по умолчанию
  const flipDone = t >= (SHOTS.find(x => x.act === 'flip') || { t1: 0 }).t1; const flipShot = SHOTS.find(x => x.act === 'flip');
  const pawnDone = t >= (SHOTS.find(x => x.act === 'pawnRun') || { t1: 0 }).t1; const runShot = SHOTS.find(x => x.act === 'pawnRun');
  // пешка d2 → d1
  if (runShot && t >= runShot.t0) { const kk = pawnDone ? 1 : sm(Math.min(1, (t - runShot.t0) / (runShot.t1 - runShot.t0) * 1.3)); pieces.wPd.position.lerpVectors(pawnStart, pawnEnd, kk); pieces.wPd.position.y = 0.012 + Math.sin(Math.min(1, kk) * Math.PI) * 0.03; pieces.wPd.visible = !flipDone && !(flipShot && t >= flipShot.t0 + 0.2); } else pieces.wPd.position.copy(pawnStart);
  hlSq.material.opacity = (runShot && t >= runShot.t0 && !flipDone) ? 0.35 + 0.25 * Math.sin(t * 6) : 0.0;
  // ладья: лежит → взлёт, кувырок, приземление вверх ногами на d1
  if (flipShot && t >= flipShot.t0) {
    const kk = Math.min(1, (t - flipShot.t0) / 1.1); const e = sm(kk); const p0 = new THREE.Vector3(0.33, PH * 1.15 * 0.5 * 0.55, 0.35); const p1 = pawnEnd.clone(); p1.y = PH * 1.15 + 0.012; // на зубцах
    flipRook.position.lerpVectors(p0, p1, e); flipRook.position.y += Math.sin(kk * Math.PI) * 0.22; flipRook.rotation.z = lerp(Math.PI / 2, Math.PI, e); flipRook.rotation.y = lerp(0, Math.PI * 1.5, e);
  } else { flipRook.position.set(0.33, PH * 1.15 * 0.5 * 0.55, 0.35); flipRook.rotation.set(0, 0, Math.PI / 2); }
  // часы
  let digits = '0:06'; let press = 0;
  if (s.act === 'tick6') digits = tl < (s.t1 - s.t0) / 2 ? '0:07' : '0:06';
  if (t >= (SHOTS.find(x => x.act === 'press') || { t0: 1e9 }).t0) { digits = '0:04'; const ps = SHOTS.find(x => x.act === 'press'); press = t - ps.t0 > 0.15 ? 1 : 0; }
  if (s.act === 'tick3') { const seq = ['0:06', '0:05', '0:04', '0:03']; digits = seq[Math.min(3, Math.floor(k * 4))]; }
  setDigits(digits); btnR.position.y = 0.115 - 0.02 * press; clockLight.intensity = 0.6 + 0.4 * Math.sin(t * 8);
  // коробка: пустая ячейка пульсирует красным
  emptySlot.material.emissiveIntensity = (s.act === 'emptySlot') ? 0.8 + 0.6 * Math.sin(t * 7) : 0.0;
  // ферзь «в кулаке»: под тканью, в плане queenHidden ткань приподнимается
  cloth.position.y = TY + 0.03 + ((s.act === 'queenHidden') ? 0.03 * sm(tl / 0.8) : 0); cloth.rotation.z = (s.act === 'queenHidden') ? -0.25 * sm(tl / 0.8) : 0;
  // призраки превращения
  ghosts.forEach((g, i) => { const on = s.act === 'ghostsIn' || s.act === 'ghostQueen'; g.visible = on; if (on) { const kk = sm((tl - i * 0.15) / 0.5); g.position.y = 0.06 + 0.08 * kk + Math.sin(t * 2 + i) * 0.006; g.rotation.y = t * 0.8 + i; g.material.opacity = (s.act === 'ghostQueen' && i !== 0) ? 0.18 : 0.55 * kk; } });
  ghostMat.opacity = ghosts[0].visible ? ghosts[0].material.opacity : 0;
  // судья: прожектор включается, молоток
  const judgeOnT = (SHOTS.find(x => x.act === 'judgeOn') || { t0: 1e9 }).t0; judgeSpot.intensity = t < judgeOnT ? 0 : 60 * sm((t - judgeOnT) / 0.8); beam2.material.opacity = t < judgeOnT ? 0 : 0.03 * sm((t - judgeOnT) / 0.8);
  let gav = -1.1; // поднят
  const bang = (t0, period = 0.45) => { const u = (t - t0) / period; return u < 0 ? -1.1 : u < 1 ? lerp(-1.1, 0.05, 1 - Math.pow(1 - u, 3)) : 0.05 + (u < 1.4 ? -0.2 * Math.sin((u - 1) / 0.4 * Math.PI) : 0); };
  if (s.act === 'bang1') gav = bang(s.t0 + 0.1); if (s.act === 'bang2') gav = Math.min(bang(s.t0 + 0.2), bang(s.t0 + 0.9)); if (s.act === 'verdict') gav = bang(s.t0 + 0.05); if (s.act === 'gavelUp' || s.act === 'pause') gav = -1.3 + 0.05 * Math.sin(t * 3);
  gavel.rotation.z = gav;
  // красная вспышка на вердикт, пульс ламп
  redFlash.intensity = s.act === 'verdict' ? 18 * Math.max(0, 1 - tl / 0.6) : 0; lampPts.forEach(p => p.intensity = 2.2 + 0.15 * Math.sin(t * 13 + p.position.x));
  // фото-улики
  const ps = SHOTS.find(x => x.act === 'photos'); const onPh = ps && t >= ps.t0 && t < ps.t1 + 0.5;
  [['nor', -0.35], ['sam', 0.35]].forEach(([nm, x], i) => { const g = photos[nm]; g.visible = !!onPh; if (onPh) { const kk = sm((t - ps.t0 - i * 0.35) / 0.6); g.position.set(x, TY + 0.12 + 0.2 * kk, -0.05); g.rotation.set(-0.15, (i ? -1 : 1) * 0.25, 0); } });
  const pc = SHOTS.find(x => x.act === 'press'); const onClk = pc && t >= pc.t0 && t < pc.t1; photos.clk.visible = false;
  // итог: чёрный король в центре, ладья лежит
  if (s.act === 'result' || s.act === 'end') { pieces.bK.position.copy(sqPos('d4')).add(new THREE.Vector3(0, 0, 0)); flipRook.rotation.z = Math.PI / 2 + 0.3; flipRook.position.copy(sqPos('d1')); flipRook.position.y = 0.03; flipRook.position.x += 0.02; } else pieces.bK.position.copy(sqPos('e8'));
  // финал: свет гаснет
  if (s.act === 'end') { const kk = sm((tl - (s.t1 - s.t0 - 1.5)) / 1.5); key.intensity = 90 * (1 - 0.85 * kk); judgeSpot.intensity *= (1 - 0.7 * kk); } else key.intensity = 90;
}

window.TOTAL_FRAMES = 0;
window.renderFrame = function (n) {
  const t = n / FPS;
  if (SUBS <= 1) { applyState(t); renderer.render(scene, camera); return renderer.domElement.toDataURL('image/jpeg', 0.92); }
  // подкадры — размытие движения усреднением
  const acc = document.createElement('canvas'); acc.width = Wd; acc.height = Hd; const g = acc.getContext('2d'); g.globalAlpha = 1 / SUBS;
  for (let i = 0; i < SUBS; i++) { applyState(t + (i / SUBS) / FPS); renderer.render(scene, camera); g.drawImage(renderer.domElement, 0, 0); }
  return acc.toDataURL('image/jpeg', 0.92);
};
fetch('../voice/timeline.json').then(r => r.json()).then(tl => { TL = {}; tl.forEach(s => TL[s.n] = s); buildShots(); window.TOTAL_FRAMES = Math.ceil(TOTAL * FPS); window.SHOTS = SHOTS; window.READY = true; console.log('готово: планов', SHOTS.length, 'кадров', window.TOTAL_FRAMES); }).catch(e => { console.log('timeline:', e.message); window.READY = true; });
