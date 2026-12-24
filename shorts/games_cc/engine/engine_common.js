// Общий слой движка cinecode для «Игры — ШОРТС» (клон engine_common.js из shorts/brazil_cc,
// геопроекция/флаги убраны — здесь не нужны; остальной контракт тот же).
// Канвас 2D, без модулей и без внешних либ. window.READY / window.renderFrame / window.captureFrame — contract capture.mjs.

(function (global) {
  'use strict';

  var D = global.GAMES_DATA;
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
    ctx.lineTo(x + r.tl, y);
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

  // Субтитр: крупно, нижняя треть, белый с тёмной обводкой, y~1560, ниже 1720 ничего (брифу).
  function drawCaption(ctx, cap, accent) {
    if (!cap) return;
    var cx = W / 2, maxW = 940, fontPx = 64;
    ctx.save();
    ctx.font = '800 ' + fontPx + 'px GamesSans, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    var lines = wrapLines(ctx, cap.text.toUpperCase(), maxW);
    if (lines.length > 2) { fontPx = 50; ctx.font = '800 ' + fontPx + 'px GamesSans, sans-serif'; lines = wrapLines(ctx, cap.text.toUpperCase(), maxW); }
    if (lines.length > 2) lines = lines.slice(0, 2);
    var lineH = fontPx * 1.22;
    var baseY = 1560 - (lines.length - 1) * lineH;
    ctx.fillStyle = accent || '#37B6FF';
    ctx.fillRect(cx - 60, baseY - fontPx - 24, 120, 5);
    for (var i = 0; i < lines.length; i++) {
      var y = baseY + i * lineH;
      ctx.lineJoin = 'round'; ctx.miterLimit = 2;
      ctx.lineWidth = 11; ctx.strokeStyle = 'rgba(5,4,20,0.92)';
      ctx.strokeText(lines[i], cx, y);
      ctx.fillStyle = '#FFFFFF';
      ctx.fillText(lines[i], cx, y);
    }
    ctx.restore();
  }

  // Детерминированный псевдослучайный хэш от целого seed — НЕ Math.random() (кадр обязан быть
  // чистой функцией времени: capture.mjs сверяет детерминизм между воркерами).
  function rnd(seed) {
    var x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
    return x - Math.floor(x);
  }

  // Медленный диагональный световой блик поверх кадра (фон «живой» даже без контента).
  function lightSweep(ctx, t, color, period) {
    period = period || 7;
    var ph = (t % period) / period;
    var cx = -W * 0.3 + (W * 1.6) * ph, cy = H * 0.3;
    var g = ctx.createRadialGradient(cx, cy, 0, cx, cy, W * 0.55);
    g.addColorStop(0, color || 'rgba(160,210,255,0.10)');
    g.addColorStop(1, 'rgba(160,210,255,0)');
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    ctx.restore();
  }

  // Звёздная пыль с параллаксом — три калибра, дрейф по t, детерминированные позиции (rnd(i)).
  function floatingParticles(ctx, t, n, color) {
    ctx.save();
    for (var i = 0; i < n; i++) {
      var baseX = rnd(i * 3.1) * W, baseY = rnd(i * 7.7 + 1) * H;
      var speed = 8 + rnd(i * 5.3 + 2) * 16;
      var sway = 14 + rnd(i * 9.1 + 3) * 22;
      var size = [1.6, 2.6, 4.0][i % 3];
      var y = ((baseY - t * speed) % (H + 40) + (H + 40)) % (H + 40) - 20;
      var x = baseX + Math.sin(t * 0.35 + i) * sway;
      var tw = 0.30 + 0.4 * Math.sin(t * 1.4 + i * 2.1);
      ctx.globalAlpha = Math.max(0.05, tw);
      ctx.fillStyle = color || '#CFE8FF';
      ctx.beginPath(); ctx.arc(x, y, size, 0, 7); ctx.fill();
    }
    ctx.restore();
  }

  // Порядок «волны» для сетки N ячеек (cols в ряд): задержка растёт по диагонали row+col.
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

    var fontSpecs = ['700 10px GamesSans', '800 10px GamesSans', '900 10px GamesSans'];
    var fontsReady = Promise.all(fontSpecs.map(function (f) {
      return document.fonts.load(f).catch(function () { return null; });
    }));

    global.READY = fontsReady.then(function () {
      return { frames: Math.round(DUR * FPS), fps: FPS, width: W, height: H, renderer: 'canvas2d' };
    });
  }

  global.CC = {
    FPS: FPS, W: W, H: H, DUR: DUR, D: D,
    clamp: clamp, lerp: lerp, easeOutCubic: easeOutCubic, easeInOutCubic: easeInOutCubic,
    backOut: backOut, smooth01: smooth01, shotAt: shotAt, captionAt: captionAt,
    fmtInt: fmtInt, roundRect: roundRect, wrapLines: wrapLines, boot: boot,
    drawCaption: drawCaption, rnd: rnd, lightSweep: lightSweep, floatingParticles: floatingParticles,
    waveDelay: waveDelay, fitFontSize: fitFontSize
  };
})(window);
