// Стиль DECO — ар-деко: золотая линия на тёмно-зелёном лаке, симметрия по центральной оси.
(function () {
  'use strict';
  var C = window.CC, W = C.W, H = C.H;
  var GOLD = '#F2C14E', GOLD2 = '#E0A82E', YELLOW = '#FFD54A', BLUE = '#1B3F8F',
      LIME = '#7ED957', RED = '#E3362B', CYAN = '#3BB3E6', BLACK = '#0B2A1A', INK = '#081A10', PAPER = '#F5F1E6';

  function bg(ctx, t) {
    var g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, '#081A10'); g.addColorStop(0.55, '#0B2A1A'); g.addColorStop(1, '#0E3420');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    sunburst(ctx, W / 2, H * 0.42, 1500, 28, 0.06, t * 0.02);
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
    lw = lw || 6;
    ctx.save();
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    ctx.strokeStyle = 'rgba(5,10,7,0.85)'; ctx.lineWidth = lw + 3; drawPath(ctx); ctx.stroke();
    var g = ctx.createLinearGradient(-200, -200, 200, 200);
    g.addColorStop(0, GOLD2); g.addColorStop(0.45, GOLD); g.addColorStop(0.55, YELLOW); g.addColorStop(1, GOLD2);
    ctx.strokeStyle = g; ctx.lineWidth = lw; drawPath(ctx); ctx.stroke();
    ctx.strokeStyle = 'rgba(255,255,255,0.35)'; ctx.lineWidth = Math.max(1, lw * 0.22); drawPath(ctx); ctx.stroke();
    ctx.restore();
  }

  function steppedBar(ctx, cx, cy, w, h, e) {
    var ww = w * e;
    ctx.save();
    gline(ctx, function (c) {
      c.beginPath();
      c.moveTo(cx - ww / 2 - 26, cy + h / 2); c.lineTo(cx - ww / 2, cy + h / 2); c.lineTo(cx - ww / 2, cy - h / 2);
      c.lineTo(cx - ww / 2 - 26, cy - h / 2);
      c.moveTo(cx - ww / 2, cy - h / 2); c.lineTo(cx + ww / 2, cy - h / 2); c.lineTo(cx + ww / 2, cy + h / 2); c.lineTo(cx - ww / 2, cy + h / 2);
      c.moveTo(cx + ww / 2, cy - h / 2); c.lineTo(cx + ww / 2 + 26, cy - h / 2); c.lineTo(cx + ww / 2 + 26, cy + h / 2); c.lineTo(cx + ww / 2, cy + h / 2);
    }, 5);
    ctx.fillStyle = 'rgba(8,26,16,0.72)'; ctx.fillRect(cx - ww / 2, cy - h / 2, ww, h);
    ctx.restore();
  }

  function title(ctx, text, y, size, alpha) {
    ctx.save(); ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.font = '800 ' + size + 'px BrazilSans, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.fillStyle = INK; ctx.fillText(text, W / 2 + 3, y + 3);
    var g = ctx.createLinearGradient(W / 2 - 300, y, W / 2 + 300, y);
    g.addColorStop(0, GOLD2); g.addColorStop(0.5, YELLOW); g.addColorStop(1, GOLD2);
    ctx.fillStyle = g; ctx.fillText(text, W / 2, y);
    ctx.restore();
  }

  function medallion(ctx, cx, cy, r, e) {
    gline(ctx, function (c) { c.beginPath(); c.arc(cx, cy, r * e, 0, 7); }, 6);
    gline(ctx, function (c) { c.beginPath(); c.arc(cx, cy, r * e * 0.84, 0, 7); }, 3);
  }

  function flagPlaque(ctx, cx, cy, code, scale, label, lit, e) {
    scale = scale || 1; e = e == null ? 1 : e;
    var w = 150 * scale * e, h = 118 * scale * e;
    gline(ctx, function (c) { c.beginPath(); c.moveTo(cx, cy - h / 2 - 16); c.lineTo(cx + w / 2 + 10, cy - h / 2); c.lineTo(cx + w / 2 + 10, cy + h / 2); c.lineTo(cx - w / 2 - 10, cy + h / 2); c.lineTo(cx - w / 2 - 10, cy - h / 2); c.closePath(); }, 5);
    ctx.save();
    if (!lit) ctx.globalAlpha = 0.3;
    C.drawFlagShape(ctx, code, cx - w / 2, cy - h / 2 + 4, w, h - 6);
    ctx.restore();
    if (label) { ctx.font = '700 24px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center'; ctx.fillText(label, cx, cy + h / 2 + 38); }
  }

  function rayArrow(ctx, x0, y0, x1, y1, t, lw) {
    gline(ctx, function (c) { c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); }, lw || 7);
    var ang = Math.atan2(y1 - y0, x1 - x0);
    ctx.save(); ctx.translate(x1, y1); ctx.rotate(ang);
    ctx.fillStyle = YELLOW; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-30, -16); ctx.lineTo(-30, 16); ctx.closePath(); ctx.fill();
    ctx.restore();
    var pr = (t * 0.6) % 1;
    ctx.save(); ctx.fillStyle = '#FFFFFF'; ctx.globalAlpha = 0.85;
    ctx.beginPath(); ctx.arc(C.lerp(x0, x1, pr), C.lerp(y0, y1, pr), 8, 0, 7); ctx.fill();
    ctx.restore();
  }

  function mapGold(ctx, codes, cx, cy, sizeW, sizeH, highlightCode, hiColor) {
    var bbox = C.unionBBox(codes);
    var proj = C.fitProjector(bbox, { x: cx - sizeW / 2, y: cy - sizeH / 2, w: sizeW, h: sizeH }, 10);
    for (var i = 0; i < codes.length; i++) {
      var ring = window.BRAZIL_DATA.geo[codes[i]]; if (!ring) continue;
      var hi = highlightCode === codes[i];
      ctx.save();
      if (hi && hiColor) { C.ringPath(ctx, ring, proj); ctx.fillStyle = hiColor; ctx.globalAlpha = 0.35; ctx.fill(); }
      ctx.restore();
      gline(ctx, function (c) { C.ringPath(c, ring, proj); }, hi ? 6 : 4);
    }
    return proj;
  }

  function dial(ctx, cx, cy, r, frac) {
    gline(ctx, function (c) { c.beginPath(); c.arc(cx, cy, r, Math.PI * 0.75, Math.PI * 2.25); }, 8);
    var a = Math.PI * 0.75 + frac * Math.PI * 1.5;
    ctx.save();
    ctx.strokeStyle = YELLOW; ctx.lineWidth = 6; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + Math.cos(a) * r * 0.82, cy + Math.sin(a) * r * 0.82); ctx.stroke();
    ctx.fillStyle = GOLD; ctx.beginPath(); ctx.arc(cx, cy, 10, 0, 7); ctx.fill();
    ctx.restore();
  }

  function bulbRow(ctx, cx, cy, n, lit, spacing) {
    spacing = spacing || 46;
    var x0 = cx - (n - 1) * spacing / 2;
    for (var i = 0; i < n; i++) {
      var on = i < lit;
      ctx.save();
      if (on) { ctx.shadowColor = YELLOW; ctx.shadowBlur = 18; }
      ctx.fillStyle = on ? YELLOW : 'rgba(242,193,78,0.18)';
      ctx.beginPath(); ctx.arc(x0 + i * spacing, cy, 9, 0, 7); ctx.fill();
      ctx.restore();
    }
  }

  // ------------------------- 19 kinds ---------------------------------
  function kBigNumber(ctx, s, lt, p) {
    steppedBar(ctx, W / 2, 980, 740, 460, Math.min(1, lt / 0.5));
    var pop = C.backOut(Math.min(1, lt / 0.5));
    ctx.save(); ctx.translate(W / 2, 900); ctx.scale(pop, pop);
    ctx.font = '900 320px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(s.data.num, 4, 6);
    var g = ctx.createLinearGradient(-140, -140, 140, 140); g.addColorStop(0, YELLOW); g.addColorStop(0.5, GOLD); g.addColorStop(1, GOLD2);
    ctx.fillStyle = g; ctx.fillText(s.data.num, 0, 0);
    ctx.restore();
    title(ctx, s.data.label, 1200, 52, Math.min(1, lt / 0.3));
    bulbRow(ctx, W / 2, 1250, 9, Math.floor(Math.min(1, lt / 0.6) * 9));
  }

  function kCounterSeats(ctx, s, lt, p) {
    medallion(ctx, W / 2, 940, 300, Math.min(1, lt / 0.5));
    var v = Math.round(s.data.value * C.easeOutCubic(Math.min(1, lt / 0.9)));
    ctx.save(); ctx.font = '800 170px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(C.fmtInt(v), W / 2 + 3, 943);
    ctx.fillStyle = RED; ctx.fillText(C.fmtInt(v), W / 2, 940);
    ctx.restore();
    ctx.font = '700 46px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center'; ctx.fillText('ИЗ ' + s.data.total, W / 2, 1080);
    title(ctx, s.data.label, 1180, 44);
  }

  function kDebtArrow(ctx, s, lt, p) {
    dial(ctx, W / 2, 960, 360, C.easeOutCubic(Math.min(1, lt / 0.9)) * (s.data.pct / 100));
    ctx.save(); ctx.font = '800 150px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    var pctv = Math.round(s.data.pct * C.easeOutCubic(Math.min(1, lt / 0.9)));
    ctx.fillStyle = INK; ctx.fillText(pctv + '%', W / 2 + 3, 963);
    ctx.fillStyle = GOLD; ctx.fillText(pctv + '%', W / 2, 960);
    ctx.restore();
    title(ctx, s.data.label, 1420, 46);
  }

  function kBrazilFlare(ctx, s, lt, p) {
    sunburst(ctx, W / 2, 1040, 700, 20, Math.min(0.14, lt * 0.08), lt * 0.3);
    mapGold(ctx, ['BR'], W / 2, 1000, 540, 660);
    title(ctx, 'ЦЕНТР СИЛЫ?', 1680, 58, Math.min(1, Math.max(0, (lt - 1.6) / 0.6)));
  }

  function kPortrait(ctx, s, lt, p) {
    var img = window.LULA_IMG;
    var cx = W / 2, cy = 900, w = 700, h = 980;
    var zoom = 1.06 + 0.10 * C.easeOutCubic(Math.min(1, lt / (s.t1 - s.t0)));
    gline(ctx, function (c) { c.beginPath(); c.moveTo(cx, cy - h / 2 - 20); c.lineTo(cx + w / 2 + 14, cy - h / 2); c.lineTo(cx + w / 2 + 14, cy + h / 2); c.lineTo(cx - w / 2 - 14, cy + h / 2); c.lineTo(cx - w / 2 - 14, cy - h / 2); c.closePath(); }, 6);
    ctx.save();
    ctx.beginPath(); ctx.rect(cx - w / 2, cy - h / 2, w, h); ctx.clip();
    if (img && img.complete && img.naturalWidth) {
      var ir = img.naturalWidth / img.naturalHeight, tr = w / h, sw, sh, sx, sy;
      if (ir > tr) { sh = img.naturalHeight; sw = sh * tr; } else { sw = img.naturalWidth; sh = sw / tr; }
      sx = (img.naturalWidth - sw) / 2; sy = (img.naturalHeight - sh) * 0.18;
      ctx.translate(cx, cy); ctx.scale(zoom, zoom); ctx.translate(-cx, -cy);
      ctx.drawImage(img, sx, sy, sw, sh, cx - w / 2, cy - h / 2, w, h);
      ctx.fillStyle = 'rgba(8,26,16,0.22)'; ctx.fillRect(cx - w / 2 - 100, cy - h / 2 - 100, w + 200, h + 200);
    } else {
      ctx.fillStyle = '#10241A'; ctx.fillRect(cx - w / 2, cy - h / 2, w, h);
    }
    ctx.restore();
    var capA = Math.min(1, Math.max(0, (lt - 0.3) / 0.4));
    ctx.save(); ctx.globalAlpha = capA;
    var by = cy + h / 2 + 6;
    steppedBar(ctx, cx, by + 50, 740, 96, 1);
    ctx.font = '700 32px BrazilSans'; ctx.textAlign = 'center'; ctx.fillStyle = PAPER;
    ctx.fillText(s.data.caption, cx, by + 62);
    ctx.restore();
  }

  function kSeatsGrid(ctx, s, lt, p) {
    var total = s.data.total, red = s.data.red;
    var cols = 27, rows = Math.ceil(total / cols), cw = 28, ch = 28, gx = 6, gy = 6;
    var gridW = cols * (cw + gx), gridH = rows * (ch + gy);
    var ox = W / 2 - gridW / 2, oy = 780;
    steppedBar(ctx, W / 2, oy + gridH / 2, gridW + 120, gridH + 170, 1);
    var n = Math.floor(C.easeOutCubic(Math.min(1, lt / 3.2)) * total);
    for (var i = 0; i < n; i++) {
      var c = i % cols, r = Math.floor(i / cols);
      ctx.fillStyle = i < red ? RED : 'rgba(242,193,78,0.9)';
      ctx.fillRect(ox + c * (cw + gx), oy + r * (ch + gy), cw, ch);
    }
    title(ctx, 'КАЖДЫЙ БЮДЖЕТ — БОЙ', oy + gridH + 80, 42);
  }

  function kGauges(ctx, s, lt, p) {
    dial(ctx, W / 2 - 220, 1020, 220, C.easeOutCubic(Math.min(1, lt / 1.0)) * (s.data.growth / 6));
    dial(ctx, W / 2 + 220, 1020, 220, C.easeOutCubic(Math.min(1, Math.max(0, lt - 0.3) / 1.0)) * (s.data.debt / 100));
    ctx.font = '700 28px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center';
    ctx.fillText('РОСТ', W / 2 - 220, 1300); ctx.fillText('ДОЛГ / ВВП', W / 2 + 220, 1300);
    title(ctx, 'НИЖЕ — ВЫШЕ', 1420, 46, Math.min(1, Math.max(0, (lt - 1.2) / 0.5)));
  }

  function kPullToGlobe(ctx, s, lt, p) {
    var e = C.easeInOutCubic(p);
    sunburst(ctx, W / 2, 1200, C.lerp(500, 900, e), 24, 0.08, lt * 0.15);
    var scale = C.lerp(1.0, 0.4, e);
    ctx.save(); ctx.translate(W / 2, C.lerp(1000, 680, e)); ctx.scale(scale, scale); ctx.translate(-W / 2, -1000);
    mapGold(ctx, ['BR'], W / 2, 1000, 460, 560);
    ctx.restore();
    title(ctx, 'В МИР', 1700, 56, e);
  }

  function kFlagArrowDuo(ctx, s, lt, p) {
    flagPlaque(ctx, W / 2, 600, 'BR', 1.0, 'БРАЗИЛИЯ', true, 1);
    flagPlaque(ctx, W / 2, 1420, s.data.code, 1.0, 'ВАШИНГТОН', true, 1);
    var swing = Math.sin(lt * 1.8);
    if (swing > 0) rayArrow(ctx, W / 2 - 70, 1340, W / 2 - 70, 720, lt, 8);
    else rayArrow(ctx, W / 2 + 70, 720, W / 2 + 70, 1340, lt, 8);
    title(ctx, 'НЕ ССОРИТСЯ — ТОРГУЕТСЯ', 1680, 44);
  }

  function kFlagArrowIn(ctx, s, lt, p) {
    flagPlaque(ctx, W / 2, 560, s.data.code, 1.2, 'ПЕКИН', true, 1);
    flagPlaque(ctx, W / 2, 1460, 'BR', 1.2, 'БРАЗИЛИЯ', true, 1);
    rayArrow(ctx, W / 2, 660, W / 2, 1340, lt, 10);
    var a = Math.min(1, Math.max(0, (lt - 0.6) / 0.5));
    ctx.save(); ctx.globalAlpha = a;
    steppedBar(ctx, W / 2, 1020, 560, 110, 1);
    ctx.font = '800 32px BrazilSans'; ctx.fillStyle = GOLD; ctx.textAlign = 'center';
    ctx.fillText('ПОКУПАТЕЛЬ С ' + s.data.since, W / 2, 1032);
    ctx.restore();
  }

  function kChain(ctx, s, lt, p) {
    var stages = ['СОЯ', 'КОНТЕЙНЕР', 'КНР'];
    var n = Math.min(stages.length, 1 + Math.floor(lt / 0.8));
    for (var i = 0; i < 3; i++) {
      var cx = 260 + i * 280, cy = 1000, active = i < n;
      ctx.save(); if (!active) ctx.globalAlpha = 0.25;
      medallion(ctx, cx, cy, 130, 1);
      if (i === 0) { ctx.fillStyle = GOLD2; ctx.beginPath(); ctx.ellipse(cx, cy, 58, 50, 0, 0, 7); ctx.fill(); }
      else if (i === 1) { ctx.strokeStyle = GOLD; ctx.lineWidth = 4; ctx.strokeRect(cx - 60, cy - 40, 120, 80); }
      else { C.drawFlagShape(ctx, 'CN', cx - 60, cy - 44, 120, 88); }
      ctx.font = '700 24px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center'; ctx.fillText(stages[i], cx, cy + 160);
      ctx.restore();
      if (i < 2) rayArrow(ctx, cx + 120, cy, cx + 160, cy, lt, 6);
    }
    title(ctx, 'ДАЖЕ ПРАВЫЕ ФЕРМЕРЫ — ЗА КИТАЙ', 1360, 40);
  }

  function kBricsArc(ctx, s, lt, p) {
    var codes = s.data.codes, n = codes.length;
    medallion(ctx, W / 2, 1200, 160, Math.min(1, lt / 0.6));
    for (var i = 0; i < n; i++) {
      var a = Math.PI * (0.18 + 0.64 * (i / (n - 1)));
      var tx = W / 2 - Math.cos(a) * 420, ty = 1200 - Math.sin(a) * 440 - 60;
      var reveal = C.backOut(Math.min(1, Math.max(0, (lt - i * 0.28) / 0.5)));
      if (reveal <= 0) continue;
      ctx.save(); ctx.translate(tx, ty); ctx.scale(reveal, reveal); ctx.translate(-tx, -ty);
      flagPlaque(ctx, tx, ty, codes[i], 0.6, codes[i], true, 1);
      ctx.restore();
    }
    title(ctx, 'БРИКС — СВОИ ВАЛЮТЫ', 1720, 42, Math.min(1, Math.max(0, (lt - 1.6) / 0.5)));
  }

  function kLever(ctx, s, lt, p) {
    var cx = W / 2, fy = 1120;
    var tilt = Math.sin(Math.min(1, lt / 1.2) * Math.PI * 0.5) * 0.24 * C.easeOutCubic(Math.min(1, lt / 1.2));
    gline(ctx, function (c) { c.beginPath(); c.moveTo(cx - 30, fy + 60); c.lineTo(cx + 30, fy + 60); c.lineTo(cx, fy); c.closePath(); }, 5);
    ctx.save(); ctx.translate(cx, fy); ctx.rotate(tilt);
    gline(ctx, function (c) { c.beginPath(); c.moveTo(-320, 0); c.lineTo(320, 0); }, 9);
    plaque(-320, -40, 'БРИКС-ПУЛ'); plaque(320, 40, 'ЗАПАД');
    function plaque(dx, dy, label) {
      ctx.save(); ctx.translate(dx, dy);
      gline(ctx, function (c) { c.beginPath(); c.rect(-140, -40, 280, 80); }, 4);
      ctx.font = '700 26px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center'; ctx.fillText(label, 0, 8);
      ctx.restore();
    }
    ctx.restore();
    title(ctx, 'РЫЧАГ, НЕ ОКОП', 1540, 46);
  }

  function kRuAfrica(ctx, s, lt, p) {
    flagPlaque(ctx, 300, 560, 'RU', 1.0, 'РОССИЯ', true, 1);
    rayArrow(ctx, 380, 660, 700, 980, lt, 8);
    ctx.save(); ctx.globalAlpha = Math.min(1, Math.max(0, (lt - 0.6) / 0.4));
    medallion(ctx, 760, 1020, 60, 1);
    ctx.font = '700 22px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center'; ctx.fillText('УДОБРЕНИЯ', 760, 1030);
    ctx.restore();
    var a2 = Math.min(1, Math.max(0, (lt - 1.3) / 0.6));
    ctx.save(); ctx.globalAlpha = a2;
    mapGold(ctx, ['AO', 'MZ'], W / 2, 1480, 500, 540, (Math.floor(lt * 1.2) % 2 === 0) ? 'AO' : 'MZ', YELLOW);
    ctx.restore();
    title(ctx, 'АНГОЛА И МОЗАМБИК — ОДИН ЯЗЫК', 1760, 36, a2);
  }

  function kCrack(ctx, s, lt, p) {
    mapGold(ctx, ['BR', 'AR', 'UY'], W / 2, 1100, 720, 940, (Math.floor(lt) % 2 === 0) ? 'AR' : 'UY', RED);
    var e = C.easeOutCubic(Math.min(1, lt / 1.0));
    var pts = [[W / 2 - 40, 720], [W / 2 + 30, 880], [W / 2 - 50, 1040], [W / 2 + 20, 1220], [W / 2 - 30, 1420]];
    gline(ctx, function (c) {
      c.beginPath(); c.moveTo(pts[0][0], pts[0][1]);
      for (var i = 1; i < pts.length; i++) {
        var tt = C.clamp((e * (pts.length - 1)) - (i - 1), 0, 1); if (tt <= 0) break;
        c.lineTo(C.lerp(pts[i - 1][0], pts[i][0], tt), C.lerp(pts[i - 1][1], pts[i][1], tt));
      }
    }, 7);
    title(ctx, 'ДОМА ТРЕЩИНА', 1760, 44);
  }

  function kTripleArrow(ctx, s, lt, p) {
    var codes = s.data.codes, labels = ['ЯПОНИЯ', 'КОРЕЯ', 'КАНАДА'];
    mapGold(ctx, ['BR'], W / 2, 1150, 320, 400);
    for (var i = 0; i < 3; i++) {
      var ang = -0.9 + i * 0.9;
      var ex = W / 2 + Math.sin(ang) * 420, ey = 1150 - 420 + i * 40;
      var reveal = Math.min(1, Math.max(0, (lt - i * 0.5) / 0.5));
      if (reveal <= 0) continue;
      ctx.save(); ctx.globalAlpha = reveal;
      rayArrow(ctx, W / 2, 950, ex, ey, lt, 7);
      flagPlaque(ctx, ex, ey - 70, codes[i], 0.5, labels[i], true, 1);
      ctx.restore();
    }
    title(ctx, 'ТОГДА И МЫ САМИ', 1760, 48);
  }

  function kFlagsFade(ctx, s, lt, p) {
    var codes = s.data.codes;
    var a = 1 - C.easeOutCubic(Math.min(1, lt / 1.4));
    ctx.save(); ctx.globalAlpha = Math.max(0.06, a);
    flagPlaque(ctx, W / 2 - 220, 900, codes[0], 1.0, 'ТРАМП', true, 1);
    flagPlaque(ctx, W / 2 + 220, 900, codes[1], 1.0, 'ПЕКИН', true, 1);
    ctx.restore();
    title(ctx, 'ГЛАВНАЯ УГРОЗА — НЕ ОНИ', 1280, 52, Math.min(1, Math.max(0, (lt - 0.7) / 0.5)));
  }

  function kYearCounter(ctx, s, lt, p) {
    var e = C.easeOutCubic(Math.min(1, lt / 2.6));
    var yr = Math.round(C.lerp(s.data.fro, s.data.to, e));
    medallion(ctx, W / 2, 940, 300, 1);
    ctx.save(); ctx.font = '800 150px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(String(yr), W / 2 + 3, 943);
    ctx.fillStyle = GOLD; ctx.fillText(String(yr), W / 2, 940);
    ctx.restore();
    bulbRow(ctx, W / 2, 1120, 10, Math.floor(e * 10));
    title(ctx, 'ПАРЛАМЕНТ УЖЕ ЖДЁТ', 1680, 46);
  }

  function kEnding(ctx, s, lt, p) {
    sunburst(ctx, W / 2, 820, 760, 24, 0.1, lt * 0.1);
    mapGold(ctx, ['BR'], W / 2, 860, 540, 680);
    var pop = C.backOut(Math.min(1, lt / 0.5));
    ctx.save(); ctx.translate(W / 2, 840); ctx.scale(pop, pop);
    ctx.font = '900 210px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText('?', 4, 6);
    var g = ctx.createLinearGradient(-100, -100, 100, 100); g.addColorStop(0, YELLOW); g.addColorStop(1, GOLD2);
    ctx.fillStyle = g; ctx.fillText('?', 0, 0);
    ctx.restore();
    var a2 = Math.min(1, Math.max(0, (lt - 0.9) / 0.5));
    ctx.save(); ctx.globalAlpha = a2;
    steppedBar(ctx, W / 2, 1550, 580, 150, 1);
    ctx.font = '900 62px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center';
    ctx.fillText('ПОДПИШИСЬ', W / 2, 1572);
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
