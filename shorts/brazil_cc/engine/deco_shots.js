// Стиль DECO — ар-деко, v2 (правки координатора: крупнее, живой фон, темп).
(function () {
  'use strict';
  var C = window.CC, W = C.W, H = C.H;
  var GOLD = '#F2C14E', GOLD2 = '#E0A82E', YELLOW = '#FFD54A', BLUE = '#1B3F8F',
      LIME = '#7ED957', RED = '#E3362B', CYAN = '#3BB3E6', BLACK = '#0B2A1A', INK = '#081A10', PAPER = '#F5F1E6';
  var TITLE_Y = 1560, LABEL_MIN = 58;

  function bg(ctx, t) {
    var g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, '#081A10'); g.addColorStop(0.55, '#0B2A1A'); g.addColorStop(1, '#0E3420');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    var breathe = 0.055 + 0.02 * Math.sin(t * 0.8);
    sunburst(ctx, W / 2, H * 0.42, 1500, 28, breathe, t * 0.035); // ~2°/с
    C.floatingParticles(ctx, t, 22, GOLD);
    C.lightSweep(ctx, t, 'rgba(255,214,110,0.10)', 7.5);
    var v = ctx.createRadialGradient(W / 2, H * 0.4, H * 0.1, W / 2, H * 0.4, H * 0.85);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.55)');
    ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  }

  function sunburst(ctx, cx, cy, r, n, alpha, rot) {
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot || 0);
    for (var i = 0; i < n; i++) {
      var a0 = (i / n) * Math.PI * 2, a1 = a0 + (Math.PI * 2 / n) * 0.5;
      ctx.beginPath(); ctx.moveTo(0, 0);
      ctx.arc(0, 0, r, a0, a1); ctx.closePath();
      ctx.fillStyle = 'rgba(242,193,78,' + (i % 2 ? alpha : alpha * 0.4) + ')';
      ctx.fill();
    }
    ctx.restore();
  }

  function gline(ctx, drawPath, lw) {
    lw = Math.max(lw || 8, 6);
    ctx.save();
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    ctx.strokeStyle = 'rgba(5,10,7,0.85)'; ctx.lineWidth = lw + 4; drawPath(ctx); ctx.stroke();
    var g = ctx.createLinearGradient(-200, -200, 200, 200);
    g.addColorStop(0, GOLD2); g.addColorStop(0.45, GOLD); g.addColorStop(0.55, YELLOW); g.addColorStop(1, GOLD2);
    ctx.strokeStyle = g; ctx.lineWidth = lw; drawPath(ctx); ctx.stroke();
    ctx.strokeStyle = 'rgba(255,255,255,0.35)'; ctx.lineWidth = Math.max(2, lw * 0.26); drawPath(ctx); ctx.stroke();
    ctx.restore();
  }

  function halo(ctx, cx, cy, r, alpha) {
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    var g = ctx.createRadialGradient(cx, cy, 0, cx, cy, r);
    g.addColorStop(0, 'rgba(255,214,74,0.45)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(cx, cy, r, 0, 7); ctx.fill();
    ctx.restore();
  }

  function steppedBar(ctx, cx, cy, w, h, e) {
    var ww = w * e;
    gline(ctx, function (c) {
      c.beginPath();
      c.moveTo(cx - ww / 2 - 30, cy + h / 2); c.lineTo(cx - ww / 2, cy + h / 2); c.lineTo(cx - ww / 2, cy - h / 2);
      c.lineTo(cx - ww / 2 - 30, cy - h / 2);
      c.moveTo(cx - ww / 2, cy - h / 2); c.lineTo(cx + ww / 2, cy - h / 2); c.lineTo(cx + ww / 2, cy + h / 2); c.lineTo(cx - ww / 2, cy + h / 2);
      c.moveTo(cx + ww / 2, cy - h / 2); c.lineTo(cx + ww / 2 + 30, cy - h / 2); c.lineTo(cx + ww / 2 + 30, cy + h / 2); c.lineTo(cx + ww / 2, cy + h / 2);
    }, 7);
    ctx.fillStyle = 'rgba(8,26,16,0.72)'; ctx.fillRect(cx - ww / 2, cy - h / 2, ww, h);
  }

  function title(ctx, text, y, size, alpha) {
    size = Math.max(size, LABEL_MIN);
    ctx.save(); ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.font = '800 ' + size + 'px BrazilSans, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.fillStyle = INK; ctx.fillText(text, W / 2 + 3, y + 3);
    var g = ctx.createLinearGradient(W / 2 - 300, y, W / 2 + 300, y);
    g.addColorStop(0, GOLD2); g.addColorStop(0.5, YELLOW); g.addColorStop(1, GOLD2);
    ctx.fillStyle = g; ctx.fillText(text, W / 2, y);
    ctx.restore();
  }

  function medallion(ctx, cx, cy, r, e) {
    gline(ctx, function (c) { c.beginPath(); c.arc(cx, cy, r * e, 0, 7); }, 8);
    gline(ctx, function (c) { c.beginPath(); c.arc(cx, cy, r * e * 0.84, 0, 7); }, 6);
  }

  function glowNumber(ctx, cx, cy, text, size, pulse) {
    halo(ctx, cx, cy, Math.max(380, size * 1.9) * (pulse || 1));
    ctx.save();
    ctx.font = '900 ' + size + 'px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(text, cx + 4, cy + 5);
    var g = ctx.createLinearGradient(cx - size, cy - size, cx + size, cy + size);
    g.addColorStop(0, YELLOW); g.addColorStop(0.5, GOLD); g.addColorStop(1, GOLD2);
    ctx.fillStyle = g; ctx.fillText(text, cx, cy);
    ctx.restore();
  }

  // Флаг-«геройский» размер — wPx задаёт ширину (требование: ≥ 420 px для одиночных флагов).
  function flagPlaque(ctx, cx, cy, code, wPx, label, lit) {
    var w = wPx, h = wPx * 0.75;
    halo(ctx, cx, cy, w * 0.7, 0.5);
    gline(ctx, function (c) { c.beginPath(); c.moveTo(cx, cy - h / 2 - 22); c.lineTo(cx + w / 2 + 14, cy - h / 2); c.lineTo(cx + w / 2 + 14, cy + h / 2); c.lineTo(cx - w / 2 - 14, cy + h / 2); c.lineTo(cx - w / 2 - 14, cy - h / 2); c.closePath(); }, 7);
    ctx.save();
    if (!lit) ctx.globalAlpha = 0.3;
    C.drawFlagShape(ctx, code, cx - w / 2, cy - h / 2 + 4, w, h - 8);
    ctx.restore();
    if (label) { ctx.font = '700 ' + LABEL_MIN + 'px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center'; ctx.fillText(label, cx, cy + h / 2 + 54); }
  }

  function rayArrow(ctx, x0, y0, x1, y1, t, lw) {
    gline(ctx, function (c) { c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); }, lw || 9);
    var ang = Math.atan2(y1 - y0, x1 - x0);
    ctx.save(); ctx.translate(x1, y1); ctx.rotate(ang);
    ctx.fillStyle = YELLOW; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-38, -20); ctx.lineTo(-38, 20); ctx.closePath(); ctx.fill();
    ctx.restore();
    var pr = (t * 0.6) % 1;
    ctx.save(); ctx.fillStyle = '#FFFFFF'; ctx.globalAlpha = 0.85;
    ctx.beginPath(); ctx.arc(C.lerp(x0, x1, pr), C.lerp(y0, y1, pr), 9, 0, 7); ctx.fill();
    ctx.restore();
  }

  function mapGold(ctx, codes, cx, cy, sizeW, sizeH, highlightCode, hiColor) {
    var bbox = C.unionBBox(codes);
    var proj = C.fitProjector(bbox, { x: cx - sizeW / 2, y: cy - sizeH / 2, w: sizeW, h: sizeH }, 10);
    for (var i = 0; i < codes.length; i++) {
      var ring = window.BRAZIL_DATA.geo[codes[i]]; if (!ring) continue;
      var hi = highlightCode === codes[i];
      if (hi && hiColor) { ctx.save(); C.ringPath(ctx, ring, proj); ctx.fillStyle = hiColor; ctx.globalAlpha = 0.35; ctx.fill(); ctx.restore(); }
      gline(ctx, function (c) { C.ringPath(c, ring, proj); }, hi ? 8 : 6);
    }
    return proj;
  }

  function dial(ctx, cx, cy, r, frac) {
    gline(ctx, function (c) { c.beginPath(); c.arc(cx, cy, r, Math.PI * 0.75, Math.PI * 2.25); }, 10);
    var a = Math.PI * 0.75 + frac * Math.PI * 1.5;
    ctx.save();
    ctx.strokeStyle = YELLOW; ctx.lineWidth = 8; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + Math.cos(a) * r * 0.82, cy + Math.sin(a) * r * 0.82); ctx.stroke();
    ctx.fillStyle = GOLD; ctx.beginPath(); ctx.arc(cx, cy, 13, 0, 7); ctx.fill();
    ctx.restore();
  }

  function bulbRow(ctx, cx, cy, n, lit, spacing) {
    spacing = spacing || 54;
    var x0 = cx - (n - 1) * spacing / 2;
    for (var i = 0; i < n; i++) {
      var on = i < lit;
      ctx.save();
      if (on) { ctx.shadowColor = YELLOW; ctx.shadowBlur = 22; }
      ctx.fillStyle = on ? YELLOW : 'rgba(242,193,78,0.18)';
      ctx.beginPath(); ctx.arc(x0 + i * spacing, cy, 11, 0, 7); ctx.fill();
      ctx.restore();
    }
  }

  // ------------------------- 19 kinds ---------------------------------
  function kBigNumber(ctx, s, lt, p) {
    steppedBar(ctx, W / 2, 940, 760, 480, Math.min(1, lt / 0.5));
    var pop = C.backOut(Math.min(1, lt / 0.5));
    ctx.save(); ctx.translate(W / 2, 860); ctx.scale(pop, pop);
    glowNumber(ctx, 0, 0, s.data.num, 300, 1 + 0.04 * Math.sin(lt * 3));
    ctx.restore();
    title(ctx, s.data.label, 1230, 64, Math.min(1, lt / 0.3));
    bulbRow(ctx, W / 2, 1300, 9, Math.floor(Math.min(1, lt / 0.6) * 9));
  }

  function kCounterSeats(ctx, s, lt, p) {
    var v = Math.round(s.data.value * C.easeOutCubic(Math.min(1, lt / 0.9)));
    medallion(ctx, W / 2, 860, 330, Math.min(1, lt / 0.5));
    ctx.save(); ctx.font = '800 250px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(C.fmtInt(v), W / 2 + 4, 865);
    ctx.fillStyle = RED; ctx.fillText(C.fmtInt(v), W / 2, 860);
    ctx.restore();
    ctx.font = '700 60px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center'; ctx.fillText('ИЗ ' + s.data.total, W / 2, 1060);
    title(ctx, s.data.label, TITLE_Y, 62);
  }

  function kDebtArrow(ctx, s, lt, p) {
    dial(ctx, W / 2, 960, 430, C.easeOutCubic(Math.min(1, lt / 0.9)) * (s.data.pct / 100));
    ctx.save(); ctx.font = '800 250px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    var pctv = Math.round(s.data.pct * C.easeOutCubic(Math.min(1, lt / 0.9)));
    ctx.fillStyle = INK; ctx.fillText(pctv + '%', W / 2 + 4, 965);
    ctx.fillStyle = GOLD; ctx.fillText(pctv + '%', W / 2, 960);
    ctx.restore();
    title(ctx, s.data.label, TITLE_Y, 58);
  }

  function kBrazilFlare(ctx, s, lt, p) {
    sunburst(ctx, W / 2, 1000, 700, 20, Math.min(0.14, lt * 0.08), lt * 0.3);
    mapGold(ctx, ['BR'], W / 2, 980, 640, 760);
    title(ctx, 'ЦЕНТР СИЛЫ?', TITLE_Y, 68, Math.min(1, Math.max(0, (lt - 1.6) / 0.6)));
  }

  function kPortrait(ctx, s, lt, p) {
    var dur = s.t1 - s.t0;
    var img = window.LULA_IMG;
    var cx = W / 2, cy = 860, w = 1000, h = 1260;
    var zoom = 1.0 + 0.15 * C.easeOutCubic(Math.min(1, lt / dur));
    gline(ctx, function (c) { c.beginPath(); c.moveTo(cx, cy - h / 2 - 24); c.lineTo(cx + w / 2 + 16, cy - h / 2); c.lineTo(cx + w / 2 + 16, cy + h / 2); c.lineTo(cx - w / 2 - 16, cy + h / 2); c.lineTo(cx - w / 2 - 16, cy - h / 2); c.closePath(); }, 8);
    ctx.save();
    ctx.beginPath(); ctx.rect(cx - w / 2, cy - h / 2, w, h); ctx.clip();
    if (img && img.complete && img.naturalWidth) {
      var ir = img.naturalWidth / img.naturalHeight, tr = w / h, sw, sh, sx, sy;
      if (ir > tr) { sh = img.naturalHeight; sw = sh * tr; } else { sw = img.naturalWidth; sh = sw / tr; }
      sx = (img.naturalWidth - sw) / 2; sy = (img.naturalHeight - sh) * 0.14;
      ctx.translate(cx, cy); ctx.scale(zoom, zoom); ctx.translate(-cx, -cy);
      ctx.drawImage(img, sx, sy, sw, sh, cx - w / 2, cy - h / 2, w, h);
    } else {
      ctx.fillStyle = '#10241A'; ctx.fillRect(cx - w / 2, cy - h / 2, w, h);
    }
    var vg = ctx.createRadialGradient(cx, cy, h * 0.25, cx, cy, h * 0.62);
    vg.addColorStop(0, 'rgba(242,193,78,0)'); vg.addColorStop(1, 'rgba(8,26,16,0.88)');
    ctx.fillStyle = vg; ctx.fillRect(cx - w / 2, cy - h / 2, w, h);
    ctx.restore();
    var capA = Math.min(1, Math.max(0, (lt - 0.3) / 0.4));
    ctx.save(); ctx.globalAlpha = capA;
    var capFont = 54, plateW = 880, lineH = capFont * 1.25;
    ctx.font = '700 ' + capFont + 'px BrazilSans'; ctx.textAlign = 'center';
    var capLines = C.wrapLines(ctx, s.data.caption, plateW - 90);
    var plateH = capLines.length * lineH + 46;
    var plateCy = cy + h / 2 - 18 - plateH / 2;
    steppedBar(ctx, cx, plateCy, plateW, plateH, 1);
    ctx.fillStyle = PAPER;
    var topY = plateCy - plateH / 2;
    for (var li = 0; li < capLines.length; li++) ctx.fillText(capLines[li], cx, topY + 36 + (li + 1) * lineH - lineH * 0.3);
    ctx.restore();
  }

  function kSeatsGrid(ctx, s, lt, p) {
    var total = s.data.total, red = s.data.red;
    var cols = 30, cell = 28, gap = 5, pitch = cell + gap;
    var rows = Math.ceil(total / cols);
    var gridW = cols * pitch, gridH = rows * pitch;
    var ox = W / 2 - gridW / 2, oy = 720;
    var waveDur = 2.6;
    for (var i = 0; i < total; i++) {
      var delay = C.waveDelay(i, cols, total) * waveDur;
      var reveal = C.backOut(C.clamp((lt - delay) / 0.35, 0, 1));
      if (reveal <= 0.02) continue;
      var c = i % cols, r = Math.floor(i / cols);
      var cx2 = ox + c * pitch + cell / 2, cy2 = oy + r * pitch + cell / 2;
      var sz = cell * reveal;
      ctx.fillStyle = i < red ? RED : 'rgba(242,193,78,0.9)';
      ctx.fillRect(cx2 - sz / 2, cy2 - sz / 2, sz, sz);
    }
    var tallyV = Math.min(red, Math.round(C.clamp(lt / waveDur, 0, 1) * red));
    ctx.save();
    ctx.font = '900 86px BrazilSans'; ctx.textAlign = 'center';
    ctx.fillStyle = INK; ctx.fillText(C.fmtInt(tallyV) + ' ПРОТИВ', W / 2 + 3, oy + gridH + 84);
    ctx.fillStyle = RED; ctx.fillText(C.fmtInt(tallyV) + ' ПРОТИВ', W / 2, oy + gridH + 81);
    ctx.restore();
    title(ctx, 'КАЖДЫЙ БЮДЖЕТ — БОЙ', TITLE_Y, 50);
  }

  function kGauges(ctx, s, lt, p) {
    dial(ctx, W / 2 - 260, 1000, 290, C.easeOutCubic(Math.min(1, lt / 1.0)) * (s.data.growth / 6));
    dial(ctx, W / 2 + 260, 1000, 290, C.easeOutCubic(Math.min(1, Math.max(0, lt - 0.3) / 1.0)) * (s.data.debt / 100));
    ctx.font = '700 ' + LABEL_MIN + 'px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center';
    ctx.fillText('РОСТ', W / 2 - 260, 1380); ctx.fillText('ДОЛГ / ВВП', W / 2 + 260, 1380);
    title(ctx, 'НИЖЕ — ВЫШЕ', TITLE_Y, 56, Math.min(1, Math.max(0, (lt - 1.2) / 0.5)));
  }

  function kPullToGlobe(ctx, s, lt, p) {
    var e = C.easeInOutCubic(p);
    sunburst(ctx, W / 2, 1200, C.lerp(500, 960, e), 24, 0.09, lt * 0.15);
    var scale = C.lerp(1.0, 0.5, e);
    ctx.save(); ctx.translate(W / 2, C.lerp(1000, 700, e)); ctx.scale(scale, scale); ctx.translate(-W / 2, -1000);
    mapGold(ctx, ['BR'], W / 2, 1000, 620, 740);
    ctx.restore();
    title(ctx, 'В МИР', TITLE_Y, 56, e);
  }

  function kFlagArrowDuo(ctx, s, lt, p) {
    flagPlaque(ctx, W / 2, 600, 'BR', 440, 'БРАЗИЛИЯ', true);
    flagPlaque(ctx, W / 2, 1300, s.data.code, 440, 'ВАШИНГТОН', true);
    var swing = Math.sin(lt * 1.8);
    if (swing > 0) rayArrow(ctx, W / 2 - 80, 1160, W / 2 - 80, 760, lt, 9);
    else rayArrow(ctx, W / 2 + 80, 760, W / 2 + 80, 1160, lt, 9);
    title(ctx, 'НЕ ССОРИТСЯ — ТОРГУЕТСЯ', TITLE_Y, 52);
  }

  function kFlagArrowIn(ctx, s, lt, p) {
    flagPlaque(ctx, W / 2, 560, s.data.code, 460, 'ПЕКИН', true);
    flagPlaque(ctx, W / 2, 1280, 'BR', 460, 'БРАЗИЛИЯ', true);
    rayArrow(ctx, W / 2, 760, W / 2, 1110, lt, 11);
    var a = Math.min(1, Math.max(0, (lt - 0.6) / 0.5));
    ctx.save(); ctx.globalAlpha = a;
    var buyTxt = 'ПОКУПАТЕЛЬ С ' + s.data.since;
    ctx.textAlign = 'center';
    C.fitFontSize(ctx, buyTxt, 740, '800 {S}px BrazilSans', LABEL_MIN, 42);
    steppedBar(ctx, W / 2, 940, 820, 118, 1);
    ctx.fillStyle = GOLD; ctx.fillText(buyTxt, W / 2, 954);
    ctx.restore();
  }

  function kChain(ctx, s, lt, p) {
    var stages = ['СОЯ', 'КОНТЕЙНЕР', 'КНР'];
    var n = Math.min(stages.length, 1 + Math.floor(lt / 0.8));
    for (var i = 0; i < 3; i++) {
      var cx = 190 + i * 350, cy = 1000, active = i < n;
      ctx.save(); if (!active) ctx.globalAlpha = 0.25;
      medallion(ctx, cx, cy, 170, 1);
      if (i === 0) { ctx.fillStyle = GOLD2; ctx.beginPath(); ctx.ellipse(cx, cy, 86, 72, 0, 0, 7); ctx.fill(); }
      else if (i === 1) { ctx.strokeStyle = GOLD; ctx.lineWidth = 7; ctx.strokeRect(cx - 90, cy - 60, 180, 120); }
      else { C.drawFlagShape(ctx, 'CN', cx - 90, cy - 66, 180, 132); }
      ctx.font = '700 ' + LABEL_MIN + 'px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center'; ctx.fillText(stages[i], cx, cy + 220);
      ctx.restore();
      if (i < 2) rayArrow(ctx, cx + 175, cy, cx + 240, cy, lt, 6);
    }
    title(ctx, 'ДАЖЕ ПРАВЫЕ ФЕРМЕРЫ — ЗА КИТАЙ', TITLE_Y, 46);
  }

  function kBricsArc(ctx, s, lt, p) {
    var codes = s.data.codes, n = codes.length;
    medallion(ctx, W / 2, 1220, 230, Math.min(1, lt / 0.6));
    for (var i = 0; i < n; i++) {
      var a = Math.PI * (0.12 + 0.76 * (i / (n - 1)));
      var tx = W / 2 - Math.cos(a) * 460, ty = 1220 - Math.sin(a) * 600 * 0.72 - 120;
      var reveal = C.backOut(Math.min(1, Math.max(0, (lt - i * 0.28) / 0.5)));
      if (reveal <= 0) continue;
      ctx.save(); ctx.translate(tx, ty); ctx.scale(reveal, reveal); ctx.translate(-tx, -ty);
      flagPlaque(ctx, tx, ty, codes[i], 300, codes[i], true);
      ctx.restore();
    }
    title(ctx, 'БРИКС — СВОИ ВАЛЮТЫ', TITLE_Y, 50, Math.min(1, Math.max(0, (lt - 1.6) / 0.5)));
  }

  function kLever(ctx, s, lt, p) {
    var cx = W / 2, fy = 1080;
    var tilt = Math.sin(Math.min(1, lt / 1.2) * Math.PI * 0.5) * 0.24 * C.easeOutCubic(Math.min(1, lt / 1.2));
    gline(ctx, function (c) { c.beginPath(); c.moveTo(cx - 40, fy + 90); c.lineTo(cx + 40, fy + 90); c.lineTo(cx, fy); c.closePath(); }, 7);
    ctx.save(); ctx.translate(cx, fy); ctx.rotate(tilt);
    gline(ctx, function (c) { c.beginPath(); c.moveTo(-460, 0); c.lineTo(460, 0); }, 12);
    plate(-460, -60, 'БРИКС-ПУЛ'); plate(460, 60, 'ЗАПАД');
    function plate(dx, dy, label) {
      ctx.save(); ctx.translate(dx, dy);
      gline(ctx, function (c) { c.beginPath(); c.rect(-200, -56, 400, 112); }, 6);
      ctx.font = '700 ' + LABEL_MIN + 'px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center'; ctx.fillText(label, 0, 12);
      ctx.restore();
    }
    ctx.restore();
    title(ctx, 'РЫЧАГ, НЕ ОКОП', TITLE_Y, 54);
  }

  function kRuAfrica(ctx, s, lt, p) {
    flagPlaque(ctx, 320, 560, 'RU', 420, 'РОССИЯ', true);
    rayArrow(ctx, 440, 700, 820, 1020, lt, 9);
    ctx.save(); ctx.globalAlpha = Math.min(1, Math.max(0, (lt - 0.6) / 0.4));
    medallion(ctx, 880, 1080, 80, 1);
    ctx.font = '700 52px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center'; ctx.fillText('УДОБРЕНИЯ', 880, 1108);
    ctx.restore();
    var a2 = Math.min(1, Math.max(0, (lt - 1.3) / 0.6));
    ctx.save(); ctx.globalAlpha = a2;
    mapGold(ctx, ['AO', 'MZ'], W / 2, 1270, 560, 520, (Math.floor(lt * 1.2) % 2 === 0) ? 'AO' : 'MZ', YELLOW);
    ctx.restore();
    title(ctx, 'АНГОЛА И МОЗАМБИК', TITLE_Y, 50, a2);
  }

  function kCrack(ctx, s, lt, p) {
    mapGold(ctx, ['BR', 'AR', 'UY'], W / 2, 1080, 880, 1080, (Math.floor(lt) % 2 === 0) ? 'AR' : 'UY', RED);
    var e = C.easeOutCubic(Math.min(1, lt / 1.0));
    var pts = [[W / 2 - 60, 660], [W / 2 + 50, 860], [W / 2 - 70, 1060], [W / 2 + 30, 1300], [W / 2 - 40, 1500]];
    gline(ctx, function (c) {
      c.beginPath(); c.moveTo(pts[0][0], pts[0][1]);
      for (var i = 1; i < pts.length; i++) {
        var tt = C.clamp((e * (pts.length - 1)) - (i - 1), 0, 1); if (tt <= 0) break;
        c.lineTo(C.lerp(pts[i - 1][0], pts[i][0], tt), C.lerp(pts[i - 1][1], pts[i][1], tt));
      }
    }, 9);
    title(ctx, 'ДОМА ТРЕЩИНА', TITLE_Y, 52);
  }

  function kTripleArrow(ctx, s, lt, p) {
    var codes = s.data.codes, labels = ['ЯПОНИЯ', 'КОРЕЯ', 'КАНАДА'];
    mapGold(ctx, ['BR'], W / 2, 1200, 420, 500);
    for (var i = 0; i < 3; i++) {
      var ang = -0.9 + i * 0.9;
      var ex = W / 2 + Math.sin(ang) * 400, ey = 740 + i * 10;
      var reveal = Math.min(1, Math.max(0, (lt - i * 0.5) / 0.5));
      if (reveal <= 0) continue;
      ctx.save(); ctx.globalAlpha = reveal;
      rayArrow(ctx, W / 2, 970, ex, ey + 130, lt, 8);
      flagPlaque(ctx, ex, ey, codes[i], 300, labels[i], true);
      ctx.restore();
    }
    title(ctx, 'ТОГДА И МЫ САМИ', TITLE_Y, 56);
  }

  function kFlagsFade(ctx, s, lt, p) {
    var codes = s.data.codes;
    var a = 1 - C.easeOutCubic(Math.min(1, lt / 1.4));
    ctx.save(); ctx.globalAlpha = Math.max(0.06, a);
    flagPlaque(ctx, W / 2 - 290, 950, codes[0], 380, 'ТРАМП', true);
    flagPlaque(ctx, W / 2 + 290, 950, codes[1], 380, 'ПЕКИН', true);
    ctx.restore();
    title(ctx, 'ГЛАВНАЯ УГРОЗА — НЕ ОНИ', 1340, 60, Math.min(1, Math.max(0, (lt - 0.7) / 0.5)));
  }

  function kYearCounter(ctx, s, lt, p) {
    var e = C.easeOutCubic(Math.min(1, lt / 2.2));
    var yr = Math.round(C.lerp(s.data.fro, s.data.to, e));
    medallion(ctx, W / 2, 760, 330, 1);
    glowNumber(ctx, W / 2, 760, String(yr), 260);
    title(ctx, 'ПАРЛАМЕНТ УЖЕ ЖДЁТ', 1040, 58, Math.min(1, lt / 0.6));
    var a2 = Math.min(1, Math.max(0, (lt - 2.3) / 0.6));
    if (a2 > 0) {
      ctx.save(); ctx.globalAlpha = a2; ctx.translate(W / 2, 1380);
      gline(ctx, function (c) {
        c.beginPath();
        c.moveTo(-260, 180); c.lineTo(-260, 20); c.lineTo(-170, -120); c.lineTo(0, -190);
        c.lineTo(170, -120); c.lineTo(260, 20); c.lineTo(260, 180); c.closePath();
      }, 6);
      ctx.strokeStyle = GOLD; ctx.lineWidth = 6;
      for (var col = -2; col <= 2; col++) { ctx.beginPath(); ctx.moveTo(col * 70, 170); ctx.lineTo(col * 70, -10); ctx.stroke(); }
      ctx.fillStyle = INK; ctx.fillRect(-70, 60, 140, 110); ctx.fillRect(-70, -10, 140, 70);
      var qPop = C.backOut(Math.min(1, (lt - 2.6) / 0.4));
      if (qPop > 0) {
        ctx.save(); ctx.scale(qPop, qPop);
        ctx.font = '900 110px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillStyle = YELLOW; ctx.fillText('?', 0, 40);
        ctx.restore();
      }
      ctx.restore();
    }
  }

  function kEnding(ctx, s, lt, p) {
    sunburst(ctx, W / 2, 820, 760, 24, 0.11, lt * 0.1);
    mapGold(ctx, ['BR'], W / 2, 840, 620, 760);
    var pop = C.backOut(Math.min(1, lt / 0.5));
    ctx.save(); ctx.translate(W / 2, 820); ctx.scale(pop, pop);
    halo(ctx, 0, 0, 420, 0.5);
    ctx.font = '900 250px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText('?', 5, 7);
    var g = ctx.createLinearGradient(-110, -110, 110, 110); g.addColorStop(0, YELLOW); g.addColorStop(1, GOLD2);
    ctx.fillStyle = g; ctx.fillText('?', 0, 0);
    ctx.restore();
    var a2 = Math.min(1, Math.max(0, (lt - 0.9) / 0.5));
    ctx.save(); ctx.globalAlpha = a2;
    steppedBar(ctx, W / 2, 1540, 640, 160, 1);
    ctx.font = '900 70px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center';
    ctx.fillText('ПОДПИШИСЬ', W / 2, 1564);
    ctx.restore();
  }

  var KIND = {
    bigNumber: kBigNumber, counterSeats: kCounterSeats, debtArrow: kDebtArrow, brazilFlare: kBrazilFlare,
    portrait: kPortrait, seatsGrid: kSeatsGrid, gauges: kGauges, pullToGlobe: kPullToGlobe,
    flagArrowDuo: kFlagArrowDuo, flagArrowIn: kFlagArrowIn, chain: kChain, bricsArc: kBricsArc,
    lever: kLever, ruAfrica: kRuAfrica, crack: kCrack, tripleArrow: kTripleArrow,
    flagsFade: kFlagsFade, yearCounter: kYearCounter, ending: kEnding
  };

  window.drawVariant = function (ctx, t) {
    bg(ctx, t);
    var hit = C.shotAt(t);
    var fn = KIND[hit.shot.kind];
    if (fn) fn(ctx, hit.shot, hit.localT, hit.p);
    C.drawCaption(ctx, C.captionAt(t), GOLD);
  };
})();
