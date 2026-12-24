// Общий слой движка cinecode для «Бразилия — ШОРТС» (оба стиля: iso / deco).
// Канвас 2D, без модулей и без внешних либ — страница читается напрямую (file:// или http://).
// window.READY / window.renderFrame / window.captureFrame — контракт capture.mjs (engine.md §1).

(function (global) {
  'use strict';

  var D = global.BRAZIL_DATA;
  var FPS = D.fps, W = D.w, H = D.h, DUR = D.dur;

  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function easeOutCubic(t) { t = clamp(t, 0, 1); return 1 - Math.pow(1 - t, 3); }
  function easeInOutCubic(t) { t = clamp(t, 0, 1); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function backOut(t, s) { s = s || 1.70158; t = clamp(t, 0, 1) - 1; return 1 + (s + 1) * t * t * t + s * t * t; }
  function smooth01(t0, t1, t) { if (t1 <= t0) return t >= t1 ? 1 : 0; return clamp((t - t0) / (t1 - t0), 0, 1); }

  function shotAt(t) {
    var shots = D.shots;
    for (var i = 0; i < shots.length; i++) {
      var s = shots[i];
      if (t >= s.t0 && t < s.t1) return { shot: s, localT: t - s.t0, dur: s.t1 - s.t0, p: (t - s.t0) / (s.t1 - s.t0) };
    }
    var last = shots[shots.length - 1];
    return { shot: last, localT: t - last.t0, dur: last.t1 - last.t0, p: 1 };
  }

  function captionAt(t) {
    var caps = D.caps;
    for (var i = 0; i < caps.length; i++) {
      var c = caps[i];
      if (t >= c.t0 && t < c.t1) return c;
    }
    return null;
  }

  // ---- geo projection -------------------------------------------------
  function ringBBox(ring) {
    var minLon = 1e9, maxLon = -1e9, minLat = 1e9, maxLat = -1e9;
    for (var i = 0; i < ring.length; i++) {
      var lon = ring[i][0], lat = ring[i][1];
      if (lon < minLon) minLon = lon; if (lon > maxLon) maxLon = lon;
      if (lat < minLat) minLat = lat; if (lat > maxLat) maxLat = lat;
    }
    return { minLon: minLon, maxLon: maxLon, minLat: minLat, maxLat: maxLat };
  }

  function unionBBox(codes) {
    var b = null;
    for (var i = 0; i < codes.length; i++) {
      var ring = D.geo[codes[i]]; if (!ring) continue;
      var rb = ringBBox(ring);
      if (!b) b = rb; else {
        b.minLon = Math.min(b.minLon, rb.minLon); b.maxLon = Math.max(b.maxLon, rb.maxLon);
        b.minLat = Math.min(b.minLat, rb.minLat); b.maxLat = Math.max(b.maxLat, rb.maxLat);
      }
    }
    return b;
  }

  // projects a ring into a target rect {x,y,w,h}, preserving aspect, centred, with padding.
  function fitProjector(bbox, rect, pad) {
    pad = pad || 0;
    var latMid = (bbox.minLat + bbox.maxLat) / 2;
    var cos = Math.max(0.15, Math.cos(latMid * Math.PI / 180));
    var spanX = (bbox.maxLon - bbox.minLon) * cos;
    var spanY = (bbox.maxLat - bbox.minLat);
    var availW = rect.w - pad * 2, availH = rect.h - pad * 2;
    var scale = Math.min(availW / Math.max(spanX, 1e-6), availH / Math.max(spanY, 1e-6));
    var drawW = spanX * scale, drawH = spanY * scale;
    var ox = rect.x + pad + (availW - drawW) / 2;
    var oy = rect.y + pad + (availH - drawH) / 2;
    return function (lon, lat) {
      var x = ox + (lon - bbox.minLon) * cos * scale;
      var y = oy + (bbox.maxLat - lat) * scale;
      return [x, y];
    };
  }

  function ringPath(ctx, ring, proj) {
    ctx.beginPath();
    for (var i = 0; i < ring.length; i++) {
      var p = proj(ring[i][0], ring[i][1]);
      if (i === 0) ctx.moveTo(p[0], p[1]); else ctx.lineTo(p[0], p[1]);
    }
    ctx.closePath();
  }

  function ringCentroid(ring, proj) {
    var sx = 0, sy = 0;
    for (var i = 0; i < ring.length; i++) { var p = proj(ring[i][0], ring[i][1]); sx += p[0]; sy += p[1]; }
    return [sx / ring.length, sy / ring.length];
  }

  // ---- misc --------------------------------------------------------
  function fmtInt(n) { return Math.round(n).toLocaleString('ru-RU'); }

  function roundRect(ctx, x, y, w, h, r) {
    if (typeof r === 'number') r = { tl: r, tr: r, br: r, bl: r };
    ctx.beginPath();
    ctx.moveTo(x + r.tl, y);
    ctx.lineTo(x + w - r.tr, y);
    ctx.arcTo(x + w, y, x + w, y + r.tr, r.tr);
    ctx.lineTo(x + w, y + h - r.br);
    ctx.arcTo(x + w, y + h, x + w - r.br, y + h, r.br);
    ctx.lineTo(x + r.bl, y + h);
    ctx.arcTo(x, y + h, x, y + h - r.bl, r.bl);
    ctx.lineTo(x, y + r.tl);
    ctx.arcTo(x, y, x + r.tl, y, r.tl);
    ctx.closePath();
  }

  // Подбирает наибольший размер шрифта (кратно font-weight/family строке) от startSize до minSize,
  // при котором однострочный text помещается в maxW. Возвращает размер (px); ставит ctx.font перед возвратом.
  function fitFontSize(ctx, text, maxW, fontTemplate, startSize, minSize) {
    var size = startSize;
    while (size > minSize) {
      ctx.font = fontTemplate.replace('{S}', size);
      if (ctx.measureText(text).width <= maxW) break;
      size -= 2;
    }
    ctx.font = fontTemplate.replace('{S}', size);
    return size;
  }

  function wrapLines(ctx, text, maxWidth) {
    var words = text.split(' '), lines = [], cur = '';
    for (var i = 0; i < words.length; i++) {
      var test = cur ? cur + ' ' + words[i] : words[i];
      if (ctx.measureText(test).width > maxWidth && cur) { lines.push(cur); cur = words[i]; }
      else cur = test;
    }
    if (cur) lines.push(cur);
    return lines;
  }

  // Субтитр: крупно, нижняя треть, белый с обводкой (его слово по брифу) + тонкая акцентная линия сверху.
  function drawCaption(ctx, cap, accent) {
    if (!cap) return;
    var cx = W / 2, maxW = 940, fontPx = 58;
    ctx.save();
    ctx.font = '800 ' + fontPx + 'px BrazilSans, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    var lines = wrapLines(ctx, cap.text.toUpperCase(), maxW);
    if (lines.length > 2) { fontPx = 46; ctx.font = '800 ' + fontPx + 'px BrazilSans, sans-serif'; lines = wrapLines(ctx, cap.text.toUpperCase(), maxW); }
    var lineH = fontPx * 1.28;
    var baseY = H - 150 - (lines.length - 1) * lineH;
    ctx.fillStyle = accent || '#F2C14E';
    ctx.fillRect(cx - 60, baseY - fontPx - 26, 120, 5);
    for (var i = 0; i < lines.length; i++) {
      var y = baseY + i * lineH;
      ctx.lineJoin = 'round'; ctx.miterLimit = 2;
      ctx.lineWidth = 11; ctx.strokeStyle = 'rgba(10,18,12,0.92)';
      ctx.strokeText(lines[i], cx, y);
      ctx.fillStyle = '#F5F1E6';
      ctx.fillText(lines[i], cx, y);
    }
    ctx.restore();
  }

  // Детерминированный псевдослучайный хэш от целого seed — НЕ Math.random() (кадр обязан быть
  // чистой функцией времени: captures.mjs сверяет детерминизм между воркерами).
  function rnd(seed) {
    var x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
    return x - Math.floor(x);
  }

  // Медленный диагональный световой блик поверх кадра (оба стиля, фон «живой» даже без контента).
  function lightSweep(ctx, t, color, period) {
    period = period || 7;
    var ph = (t % period) / period; // 0..1
    var cx = -W * 0.3 + (W * 1.6) * ph, cy = H * 0.3;
    var g = ctx.createRadialGradient(cx, cy, 0, cx, cy, W * 0.55);
    g.addColorStop(0, color || 'rgba(255,230,160,0.10)');
    g.addColorStop(1, 'rgba(255,230,160,0)');
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    ctx.restore();
  }

  // Плавающие золотые частицы трёх калибров — детерминированные позиции (rnd(i)), дрейф по t.
  function floatingParticles(ctx, t, n, color) {
    ctx.save();
    for (var i = 0; i < n; i++) {
      var baseX = rnd(i * 3.1) * W, baseY = rnd(i * 7.7 + 1) * H;
      var speed = 10 + rnd(i * 5.3 + 2) * 18;
      var sway = 18 + rnd(i * 9.1 + 3) * 26;
      var size = [2.2, 3.6, 5.2][i % 3];
      var y = ((baseY - t * speed) % (H + 40) + (H + 40)) % (H + 40) - 20;
      var x = baseX + Math.sin(t * 0.4 + i) * sway;
      var tw = 0.35 + 0.35 * Math.sin(t * 1.3 + i * 2.1);
      ctx.globalAlpha = tw;
      ctx.fillStyle = color || '#F2C14E';
      ctx.beginPath(); ctx.arc(x, y, size, 0, 7); ctx.fill();
    }
    ctx.restore();
  }

  // Порядок «волны» для сетки N ячеек (cols в ряд): задержка растёт по диагонали row+col,
  // с лёгким синусоидальным дрожанием, чтобы заливка читалась как бегущая волна, а не просто
  // построчно. Возвращает задержку 0..1 (умножить на желаемую длительность волны).
  function waveDelay(index, cols, totalCells) {
    var row = Math.floor(index / cols), col = index % cols;
    var rows = Math.ceil(totalCells / cols);
    var diag = row + col * 0.55;
    var maxDiag = rows + cols * 0.55;
    return clamp(diag / maxDiag, 0, 1);
  }

  // ---- READY / renderFrame / captureFrame boilerplate ----------------
  function boot(canvas, drawFn) {
    var ctx = canvas.getContext('2d', { alpha: false });
    canvas.width = W; canvas.height = H;

    function renderFrame(i) {
      var t = i / FPS;
      ctx.save();
      drawFn(ctx, t, i);
      ctx.restore();
    }

    global.renderFrame = renderFrame;
    global.captureFrame = function (i, type, quality) {
      renderFrame(i);
      return canvas.toDataURL(type === 'jpeg' ? 'image/jpeg' : 'image/png', quality || 0.95);
    };

    var fontSpecs = [
      '700 10px BrazilSans', '800 10px BrazilSans', '400 10px BrazilSans', '900 10px BrazilDisplay'
    ];
    var fontsReady = Promise.all(fontSpecs.map(function (f) {
      return document.fonts.load(f).catch(function () { return null; });
    }));

    global.READY = fontsReady.then(function () {
      return { frames: Math.round(DUR * FPS), fps: FPS, width: W, height: H, renderer: 'canvas2d' };
    });
  }

  // Упрощённые, но узнаваемые флаги геометрией (прямоугольник x,y,w,h). Не фотореалистичные — чтение издали.
  function drawFlagShape(ctx, code, x, y, w, h) {
    ctx.save();
    ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    switch (code) {
      case 'BR':
        ctx.fillStyle = '#2E9B4F'; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = '#F2C14E';
        ctx.beginPath(); ctx.moveTo(x + w * 0.5, y + h * 0.12); ctx.lineTo(x + w * 0.92, y + h * 0.5);
        ctx.lineTo(x + w * 0.5, y + h * 0.88); ctx.lineTo(x + w * 0.08, y + h * 0.5); ctx.closePath(); ctx.fill();
        ctx.fillStyle = '#1B3F8F'; ctx.beginPath(); ctx.arc(x + w * 0.5, y + h * 0.5, h * 0.22, 0, 7); ctx.fill();
        break;
      case 'US':
        for (var i = 0; i < 7; i++) { ctx.fillStyle = i % 2 ? '#FFFFFF' : '#E3362B'; ctx.fillRect(x, y + (h / 7) * i, w, h / 7 + 1); }
        ctx.fillStyle = '#1B3F8F'; ctx.fillRect(x, y, w * 0.42, h * 0.52);
        break;
      case 'CN':
        ctx.fillStyle = '#E3362B'; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = '#F2C14E';
        ctx.beginPath(); ctx.arc(x + w * 0.22, y + h * 0.28, h * 0.14, 0, 7); ctx.fill();
        for (var s = 0; s < 4; s++) { ctx.beginPath(); ctx.arc(x + w * (0.4 + s * 0.14), y + h * (0.12 + s * 0.12), h * 0.045, 0, 7); ctx.fill(); }
        break;
      case 'RU':
        ctx.fillStyle = '#FFFFFF'; ctx.fillRect(x, y, w, h / 3);
        ctx.fillStyle = '#3BB3E6'; ctx.fillRect(x, y + h / 3, w, h / 3);
        ctx.fillStyle = '#E3362B'; ctx.fillRect(x, y + 2 * h / 3, w, h / 3 + 1);
        break;
      case 'IN':
        ctx.fillStyle = '#F2A33E'; ctx.fillRect(x, y, w, h / 3);
        ctx.fillStyle = '#FFFFFF'; ctx.fillRect(x, y + h / 3, w, h / 3);
        ctx.fillStyle = '#2E9B4F'; ctx.fillRect(x, y + 2 * h / 3, w, h / 3 + 1);
        ctx.strokeStyle = '#1B3F8F'; ctx.lineWidth = Math.max(1, h * 0.02);
        ctx.beginPath(); ctx.arc(x + w / 2, y + h / 2, h * 0.14, 0, 7); ctx.stroke();
        break;
      case 'ZA':
        ctx.fillStyle = '#2E9B4F'; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = '#F2C14E'; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + w * 0.4, y + h * 0.5); ctx.lineTo(x, y + h); ctx.closePath(); ctx.fill();
        ctx.fillStyle = '#E3362B'; ctx.fillRect(x, y, w * 0.4, h * 0.42);
        ctx.fillStyle = '#1B3F8F'; ctx.fillRect(x, y + h * 0.58, w * 0.4, h * 0.42);
        break;
      case 'JP':
        ctx.fillStyle = '#F5F1E6'; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = '#E3362B'; ctx.beginPath(); ctx.arc(x + w / 2, y + h / 2, h * 0.28, 0, 7); ctx.fill();
        break;
      case 'KR':
        ctx.fillStyle = '#F5F1E6'; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = '#E3362B'; ctx.beginPath(); ctx.arc(x + w / 2, y + h / 2, h * 0.2, 0, Math.PI, false); ctx.fill();
        ctx.fillStyle = '#1B3F8F'; ctx.beginPath(); ctx.arc(x + w / 2, y + h / 2, h * 0.2, Math.PI, 0, false); ctx.fill();
        break;
      case 'CA':
        ctx.fillStyle = '#E3362B'; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = '#F5F1E6'; ctx.fillRect(x + w * 0.25, y, w * 0.5, h);
        ctx.fillStyle = '#E3362B';
        ctx.beginPath(); ctx.moveTo(x + w * 0.5, y + h * 0.22); ctx.lineTo(x + w * 0.58, y + h * 0.5);
        ctx.lineTo(x + w * 0.42, y + h * 0.5); ctx.closePath(); ctx.fill();
        break;
      case 'AR':
        ctx.fillStyle = '#3BB3E6'; ctx.fillRect(x, y, w, h / 3);
        ctx.fillStyle = '#FFFFFF'; ctx.fillRect(x, y + h / 3, w, h / 3);
        ctx.fillStyle = '#3BB3E6'; ctx.fillRect(x, y + 2 * h / 3, w, h / 3 + 1);
        ctx.fillStyle = '#F2C14E'; ctx.beginPath(); ctx.arc(x + w / 2, y + h / 2, h * 0.1, 0, 7); ctx.fill();
        break;
      case 'UY':
        ctx.fillStyle = '#FFFFFF'; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = '#3BB3E6';
        for (var k = 0; k < 4; k++) ctx.fillRect(x, y + h * (0.12 + k * 0.22), w, h * 0.1);
        ctx.fillStyle = '#F2C14E'; ctx.fillRect(x, y, w * 0.4, h * 0.42);
        break;
      case 'AO':
        ctx.fillStyle = '#E3362B'; ctx.fillRect(x, y, w, h / 2);
        ctx.fillStyle = '#1B1B1B'; ctx.fillRect(x, y + h / 2, w, h / 2 + 1);
        ctx.fillStyle = '#F2C14E'; ctx.beginPath(); ctx.arc(x + w / 2, y + h / 2, h * 0.14, 0, 7); ctx.fill();
        break;
      case 'MZ':
        ctx.fillStyle = '#2E9B4F'; ctx.fillRect(x, y, w, h / 3);
        ctx.fillStyle = '#F5F1E6'; ctx.fillRect(x, y + h / 3, w, h / 3);
        ctx.fillStyle = '#1B1B1B'; ctx.fillRect(x, y + 2 * h / 3, w, h / 3 + 1);
        ctx.fillStyle = '#F2C14E'; ctx.beginPath(); ctx.arc(x + w * 0.22, y + h / 2, h * 0.12, 0, 7); ctx.fill();
        break;
      default:
        ctx.fillStyle = '#888'; ctx.fillRect(x, y, w, h);
    }
    ctx.restore();
  }

  global.CC = {
    FPS: FPS, W: W, H: H, DUR: DUR, D: D,
    clamp: clamp, lerp: lerp, easeOutCubic: easeOutCubic, easeInOutCubic: easeInOutCubic,
    backOut: backOut, smooth01: smooth01, shotAt: shotAt, captionAt: captionAt,
    unionBBox: unionBBox, fitProjector: fitProjector, ringPath: ringPath, ringCentroid: ringCentroid,
    fmtInt: fmtInt, roundRect: roundRect, wrapLines: wrapLines, boot: boot, drawFlagShape: drawFlagShape,
    drawCaption: drawCaption, rnd: rnd, lightSweep: lightSweep, floatingParticles: floatingParticles,
    waveDelay: waveDelay, fitFontSize: fitFontSize
  };
})(window);
