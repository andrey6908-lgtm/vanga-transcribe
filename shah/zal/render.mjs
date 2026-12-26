// Рендер кадров зала без окна (Chrome + программный WebGL) → shah/zal/frames/NNNNN.jpg
import puppeteer from 'puppeteer';
import fs from 'node:fs';
const FRAMES = Number(process.env.FRAMES || 1e9), SUBS = Number(process.env.SUBS || 1), FROM = Number(process.env.FROM || 0), STEP = Number(process.env.STEP || 1);
const URL = process.env.URL || `http://localhost:8000/shah/zal/index.html?subs=${SUBS}`;
fs.mkdirSync('shah/zal/frames', { recursive: true });
const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--window-size=1920,1080', '--disable-gpu-vsync'] });
const page = await browser.newPage(); page.on('console', m => console.log('[page]', m.text())); page.on('pageerror', e => console.log('[pageerror]', e.message));
await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
await page.goto(URL, { waitUntil: 'load', timeout: 120000 }); await page.waitForFunction('window.READY === true', { timeout: 120000 });
await new Promise(r => setTimeout(r, 2500)); // текстуры фото
const total = Math.min(FRAMES, await page.evaluate('window.TOTAL_FRAMES')); console.log(`кадры ${FROM}…${total} шаг ${STEP}, подкадров ${SUBS}`);
const t0 = Date.now(); let cnt = 0;
for (let n = FROM; n < total; n += STEP) {
  const data = await page.evaluate(n => window.renderFrame(n), n);
  fs.writeFileSync(`shah/zal/frames/${String(n).padStart(5, '0')}.jpg`, Buffer.from(data.split(',')[1], 'base64')); cnt++;
  if (cnt % 20 === 1) console.log(`кадр ${n}: среднее ${((Date.now() - t0) / cnt / 1000).toFixed(2)} с, прошло ${((Date.now() - t0) / 1000).toFixed(0)} с`);
}
console.log('готово', cnt, 'кадров за', ((Date.now() - t0) / 1000).toFixed(0), 'с'); await browser.close();
