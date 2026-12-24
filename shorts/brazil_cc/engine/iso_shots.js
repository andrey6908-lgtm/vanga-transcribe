// Стиль ISO — изометрическая инфографика, v2 (правки координатора: крупнее, живой фон, темп).
(function () {
  'use strict';
  var C = window.CC, W = C.W, H = C.H;
  var GOLD = '#F2C14E', GOLD2 = '#E0A82E', YELLOW = '#FFD54A', BLUE = '#1B3F8F',
      LIME = '#7ED957', RED = '#E3362B', CYAN = '#3BB3E6', INK = '#0E2416', PAPER = '#F5F1E6';
  var TITLE_Y = 1560, LABEL_MIN = 58;

  function bg(ctx, t) {
    var g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, '#0B2A1A'); g.addColorStop(1, '#163F23');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);

    // изометрическая сетка пола, две глубины — параллакс
    ctx.save(); ctx.globalAlpha = 0.09; ctx.fillStyle = PAPER;
    var step1 = 64, off1 = (t * 9) % step1;
    for (var y = -step1; y < H + step1; y += step1) {
      for (var x = -step1; x < W + step1; x += step1) {
        var xx = x + (((y / step1) % 2) ? step1 / 2 : 0) + off1;
        ctx.beginPath(); ctx.arc(xx, y, 2.1, 0, 7); ctx.fill();
      }
    }
    ctx.restore();
    ctx.save(); ctx.globalAlpha = 0.07; ctx.fillStyle = GOLD;
    var step2 = 128, off2 = (t * 22) % step2;
    for (var y2 = -step2; y2 < H + step2; y2 += step2) {
      for (var x2 = -step2; x2 < W + step2; x2 += step2) {
        var xx2 = x2 + (((y2 / step2) % 2) ? step2 / 2 : 0) + off2;
        ctx.beginPath(); ctx.arc(xx2, y2, 3.4, 0, 7); ctx.fill();
      }
    }
    ctx.restore();

    C.floatingParticles(ctx, t, 26, GOLD);
    C.lightSweep(ctx, t, 'rgba(255,230,160,0.09)', 8);

    var v = ctx.createRadialGradient(W / 2, H * 0.42, H * 0.25, W / 2, H * 0.42, H * 0.75);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.45)');
    ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  }

  function title(ctx, text, y, size, color, alpha) {
    size = Math.max(size, LABEL_MIN);
    ctx.save(); ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.font = '800 ' + size + 'px BrazilSans, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.fillStyle = INK; ctx.save(); ctx.translate(0, 3); ctx.globalAlpha *= 0.5;
    ctx.fillText(text, W / 2, y); ctx.restore();
    ctx.fillStyle = color || PAPER;
    ctx.fillText(text, W / 2, y);
    ctx.restore();
  }

  function halo(ctx, cx, cy, r, color, alpha) {
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    var g = ctx.createRadialGradient(cx, cy, 0, cx, cy, r);
    g.addColorStop(0, color); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(cx, cy, r, 0, 7); ctx.fill();
    ctx.restore();
  }

  function glowNumber(ctx, cx, cy, text, size, color, pulse) {
    var r = Math.max(360, size * 1.9) * (pulse || 1);
    halo(ctx, cx, cy, r, 'rgba(242,193,78,0.45)');
    ctx.save();
    ctx.font = '900 ' + size + 'px BrazilSans, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(text, cx + 5, cy + 7);
    var g = ctx.createLinearGradient(cx - size, cy - size, cx + size, cy + size);
    g.addColorStop(0, YELLOW); g.addColorStop(0.5, color || GOLD); g.addColorStop(1, GOLD2);
    ctx.fillStyle = g; ctx.fillText(text, cx, cy);
    ctx.restore();
  }

  function plinth(ctx, cx, cy, w, h, shade) {
    var hw = w / 2, hh = h / 2;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(cx, cy - hh); ctx.lineTo(cx + hw, cy - hh * 0.42);
    ctx.lineTo(cx, cy); ctx.lineTo(cx - hw, cy - hh * 0.42); ctx.closePath();
    ctx.fillStyle = shade || 'rgba(245,241,230,0.08)'; ctx.fill();
    ctx.strokeStyle = 'rgba(242,193,78,0.55)'; ctx.lineWidth = 2; ctx.stroke();
    ctx.restore();
  }

  // Флаг-«геройский» размер — wPx задаёт ширину в px (требование: ≥ 420 px для одиночных флагов).
  function flagHero(ctx, cx, cy, code, wPx, label, lit) {
    var w = wPx, h = wPx * 0.667;
    halo(ctx, cx, cy, w * 0.75, 'rgba(242,193,78,0.22)');
    plinth(ctx, cx, cy + h * 0.56, w * 1.22, h * 0.95);
    ctx.save();
    if (!lit) { ctx.globalAlpha = 0.35; ctx.filter = 'grayscale(1)'; }
    C.drawFlagShape(ctx, code, cx - w / 2, cy - h / 2, w, h);
    ctx.restore();
    ctx.strokeStyle = GOLD; ctx.lineWidth = 5; ctx.strokeRect(cx - w / 2, cy - h / 2, w, h);
    if (label) {
      ctx.font = '700 ' + LABEL_MIN + 'px BrazilSans, sans-serif'; ctx.textAlign = 'center'; ctx.fillStyle = PAPER;
      ctx.fillText(label, cx, cy + h / 2 + 56);
    }
  }

  function flowArrow(ctx, x0, y0, x1, y1, color, t, lw) {
    var dx = x1 - x0, dy = y1 - y0;
    var mx = (x0 + x1) / 2 + dy * 0.18, my = (y0 + y1) / 2 - dx * 0.18;
    ctx.save();
    ctx.strokeStyle = color; ctx.lineWidth = lw || 20; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.quadraticCurveTo(mx, my, x1, y1); ctx.stroke();
    var p = (t * 0.6) % 1;
    function q(tt) { var a = 1 - tt; return [a * a * x0 + 2 * a * tt * mx + tt * tt * x1, a * a * y0 + 2 * a * tt * my + tt * tt * y1]; }
    var pt = q(p);
    ctx.fillStyle = '#FFFFFF'; ctx.globalAlpha = 0.9;
    ctx.beginPath(); ctx.arc(pt[0], pt[1], (lw || 20) * 0.6, 0, 7); ctx.fill();
    var tip = q(0.98), back = q(0.9);
    var ang = Math.atan2(tip[1] - back[1], tip[0] - back[0]);
    ctx.globalAlpha = 1; ctx.fillStyle = color;
    ctx.save(); ctx.translate(x1, y1); ctx.rotate(ang);
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-34, -18); ctx.lineTo(-34, 18); ctx.closePath(); ctx.fill();
    ctx.restore();
    ctx.restore();
  }

  function mapSilhouette(ctx, codes, cx, cy, sizeW, sizeH, fillStyle, glow, highlightCode) {
    var bbox = C.unionBBox(codes);
    var proj = C.fitProjector(bbox, { x: cx - sizeW / 2, y: cy - sizeH / 2, w: sizeW, h: sizeH }, 10);
    ctx.save();
    if (glow) { ctx.shadowColor = glow; ctx.shadowBlur = 50; }
    for (var i = 0; i < codes.length; i++) {
      var ring = window.BRAZIL_DATA.geo[codes[i]]; if (!ring) continue;
      C.ringPath(ctx, ring, proj);
      ctx.fillStyle = (highlightCode === codes[i]) ? (fillStyle.hi || fillStyle) : (fillStyle.base || fillStyle);
      ctx.fill();
      ctx.lineWidth = 3.5; ctx.strokeStyle = GOLD; ctx.stroke();
    }
    ctx.restore();
    return proj;
  }

  function globe(ctx, cx, cy, r, t) {
    ctx.save();
    ctx.strokeStyle = 'rgba(123,217,230,0.55)'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(cx, cy, r, 0, 7); ctx.strokeStyle = 'rgba(242,193,78,0.5)'; ctx.stroke();
    var rot = t * 0.4;
    for (var m = 0; m < 6; m++) {
      var a = rot + m * Math.PI / 6;
      ctx.beginPath();
      ctx.ellipse(cx, cy, r * Math.abs(Math.cos(a)) + 2, r, 0, 0, 7);
      ctx.strokeStyle = 'rgba(123,217,230,0.35)'; ctx.stroke();
    }
    for (var p = 1; p < 4; p++) {
      var yy = cy - r + (r * 2 / 4) * p;
      var rr = Math.sqrt(Math.max(0, r * r - (yy - cy) * (yy - cy)));
      ctx.beginPath(); ctx.ellipse(cx, yy, rr, rr * 0.22, 0, 0, 7); ctx.strokeStyle = 'rgba(123,217,230,0.3)'; ctx.stroke();
    }
    var nodes = [[-0.5, -0.1], [0.3, 0.2], [0.55, -0.3], [-0.2, 0.35]];
    for (var n = 0; n < nodes.length; n++) {
      var ang2 = rot * 1.3 + n * 1.7;
      var nx = cx + Math.cos(ang2) * r * 0.75, ny = cy + nodes[n][1] * r * 0.9;
      var pulse = 4 + 3 * Math.sin(t * 4 + n);
      ctx.beginPath(); ctx.arc(nx, ny, pulse, 0, 7); ctx.fillStyle = YELLOW; ctx.fill();
    }
    ctx.restore();
  }

  function countUpText(ctx, cx, cy, val, size, color, suffix) {
    glowNumber(ctx, cx, cy, C.fmtInt(val) + (suffix || ''), size, color);
  }

  // ---------------- 19 kinds -----------------------------------------
  function kBigNumber(ctx, s, lt, p) {
    var pop = C.backOut(Math.min(1, lt / 0.45));
    ctx.save(); ctx.translate(W / 2, 860); ctx.scale(pop, pop);
    glowNumber(ctx, 0, 0, s.data.num, 300, GOLD, 1 + 0.04 * Math.sin(lt * 3));
    ctx.restore();
    title(ctx, s.data.label, 1230, 64, PAPER, Math.min(1, lt / 0.3));
    var dotN = Math.floor(C.clamp(lt / 0.12, 0, 8));
    for (var i = 0; i < dotN; i++) {
      ctx.fillStyle = GOLD; ctx.globalAlpha = 0.8;
      ctx.beginPath(); ctx.arc(W / 2 - 140 + i * 40, 1320, 7, 0, 7); ctx.fill(); ctx.globalAlpha = 1;
    }
  }

  function kCounterSeats(ctx, s, lt, p) {
    var v = Math.round(s.data.value * C.easeOutCubic(Math.min(1, lt / 0.9)));
    countUpText(ctx, W / 2, 820, v, 280, RED);
    ctx.save(); ctx.font = '700 72px BrazilSans, sans-serif'; ctx.textAlign = 'center'; ctx.fillStyle = PAPER;
    ctx.fillText('ИЗ ' + s.data.total, W / 2, 1010); ctx.restore();
    title(ctx, s.data.label, TITLE_Y, 62, PAPER);
    var n = Math.floor(C.clamp(lt / 0.09, 0, 13));
    var rowY = 1150, cell = 58, gap = 10, x0 = W / 2 - (13 * (cell + gap)) / 2;
    for (var i = 0; i < n; i++) {
      ctx.fillStyle = RED; ctx.fillRect(x0 + i * (cell + gap), rowY, cell, cell);
    }
  }

  function kDebtArrow(ctx, s, lt, p) {
    var bx = W / 2 - 230, baseY = 1380, topY = 680;
    var h = C.easeOutCubic(Math.min(1, lt / 0.8)) * (baseY - topY);
    var g = ctx.createLinearGradient(0, baseY, 0, baseY - h);
    g.addColorStop(0, RED); g.addColorStop(1, YELLOW);
    ctx.fillStyle = g; ctx.fillRect(bx - 115, baseY - h, 230, h);
    ctx.strokeStyle = GOLD; ctx.lineWidth = 3; ctx.strokeRect(bx - 115, topY, 230, baseY - topY);
    ctx.save(); ctx.translate(bx, baseY - h);
    ctx.fillStyle = YELLOW;
    ctx.beginPath(); ctx.moveTo(-140, 0); ctx.lineTo(140, 0); ctx.lineTo(0, -130); ctx.closePath(); ctx.fill();
    ctx.restore();
    countUpText(ctx, W / 2 + 270, 960, Math.round(s.data.pct * C.easeOutCubic(Math.min(1, lt / 0.8))), 260, GOLD, '%');
    title(ctx, s.data.label, TITLE_Y, 58, PAPER);
  }

  function kBrazilFlare(ctx, s, lt, p) {
    globe(ctx, W / 2, 980, 520, lt);
    var glowA = 0.3 + Math.min(1, lt / 2) * 0.5;
    mapSilhouette(ctx, ['BR'], W / 2, 1020, 700, 840, { base: 'rgba(46,155,79,0.9)' }, 'rgba(242,193,78,' + Math.min(0.9, glowA) + ')');
    title(ctx, 'ЦЕНТР СИЛЫ?', TITLE_Y, 70, GOLD, Math.min(1, Math.max(0, (lt - 1.6) / 0.6)));
  }

  function kPortrait(ctx, s, lt, p) {
    var dur = s.t1 - s.t0;
    var img = window.LULA_IMG;
    var zoom = 1.0 + 0.15 * C.easeOutCubic(Math.min(1, lt / dur));
    var cx = W / 2, cy = 860, w = 1000, h = 1260;
    ctx.save();
    ctx.beginPath(); ctx.rect(cx - w / 2, cy - h / 2, w, h); ctx.clip();
    if (img && img.complete && img.naturalWidth) {
      var ir = img.naturalWidth / img.naturalHeight, tr = w / h, sw, sh, sx, sy;
      if (ir > tr) { sh = img.naturalHeight; sw = sh * tr; } else { sw = img.naturalWidth; sh = sw / tr; }
      sx = (img.naturalWidth - sw) / 2; sy = (img.naturalHeight - sh) * 0.14; // лицо/торс, не середина
      ctx.translate(cx, cy); ctx.scale(zoom, zoom); ctx.translate(-cx, -cy);
      ctx.drawImage(img, sx, sy, sw, sh, cx - w / 2, cy - h / 2, w, h);
    } else {
      ctx.fillStyle = '#20331F'; ctx.fillRect(cx - w / 2, cy - h / 2, w, h);
      ctx.fillStyle = GOLD; ctx.font = '800 64px BrazilSans'; ctx.textAlign = 'center';
      ctx.fillText('ЛУЛА ДА СИЛВА', cx, cy);
    }
    // золотая виньетка по краям портрета
    var vg = ctx.createRadialGradient(cx, cy, h * 0.25, cx, cy, h * 0.62);
    vg.addColorStop(0, 'rgba(242,193,78,0)'); vg.addColorStop(1, 'rgba(11,42,26,0.85)');
    ctx.fillStyle = vg; ctx.fillRect(cx - w / 2, cy - h / 2, w, h);
    ctx.restore();
    ctx.strokeStyle = GOLD; ctx.lineWidth = 7; ctx.strokeRect(cx - w / 2, cy - h / 2, w, h);
    var capA = Math.min(1, Math.max(0, (lt - 0.3) / 0.4));
    ctx.save(); ctx.globalAlpha = capA;
    var capFont = 54, plateW = 880, lineH = capFont * 1.25;
    ctx.font = '700 ' + capFont + 'px BrazilSans'; ctx.textAlign = 'center';
    var capLines = C.wrapLines(ctx, s.data.caption, plateW - 90);
    var plateH = capLines.length * lineH + 46;
    var by = cy + h / 2 - 18 - plateH;
    ctx.fillStyle = 'rgba(14,36,22,0.88)'; C.roundRect(ctx, cx - plateW / 2, by, plateW, plateH, 16); ctx.fill();
    ctx.strokeStyle = GOLD; ctx.lineWidth = 3; C.roundRect(ctx, cx - plateW / 2, by, plateW, plateH, 16); ctx.stroke();
    ctx.fillStyle = PAPER;
    for (var li = 0; li < capLines.length; li++) ctx.fillText(capLines[li], cx, by + 46 + (li + 1) * lineH - lineH * 0.3);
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
      ctx.fillStyle = i < red ? RED : LIME;
      ctx.fillRect(cx2 - sz / 2, cy2 - sz / 2, sz, sz);
    }
    var tallyV = Math.min(red, Math.round(C.clamp(lt / waveDur, 0, 1) * red));
    ctx.save();
    ctx.font = '900 86px BrazilSans, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.fillStyle = INK; ctx.fillText(C.fmtInt(tallyV) + ' ПРОТИВ', W / 2 + 3, oy + gridH + 84);
    ctx.fillStyle = RED; ctx.fillText(C.fmtInt(tallyV) + ' ПРОТИВ', W / 2, oy + gridH + 81);
    ctx.restore();
    title(ctx, 'ПАРЛАМЕНТ: КАЖДЫЙ БЮДЖЕТ — БОЙ', TITLE_Y, 50, PAPER);
  }

  function kGauges(ctx, s, lt, p) {
    var labels = ['РОСТ, %', 'ДОЛГ / ВВП, %'];
    var vals = [s.data.growth, s.data.debt], maxv = [6, 100], cols = [LIME, RED];
    for (var i = 0; i < 2; i++) {
      var cx = W / 2 + (i === 0 ? -260 : 260), baseY = 1380, topY = 700;
      var frac = C.clamp(vals[i] / maxv[i], 0, 1);
      var grow = C.easeOutCubic(Math.min(1, Math.max(0, lt - i * 0.3) / 1.0));
      var h = (baseY - topY) * frac * grow;
      ctx.fillStyle = 'rgba(245,241,230,0.10)'; ctx.fillRect(cx - 120, topY, 240, baseY - topY);
      ctx.fillStyle = cols[i]; ctx.fillRect(cx - 120, baseY - h, 240, h);
      ctx.strokeStyle = GOLD; ctx.lineWidth = 3; ctx.strokeRect(cx - 120, topY, 240, baseY - topY);
      ctx.font = '700 ' + LABEL_MIN + 'px BrazilSans'; ctx.textAlign = 'center'; ctx.fillStyle = PAPER;
      ctx.fillText(labels[i], cx, baseY + 70);
      countUpText(ctx, cx, topY - 90, vals[i] * grow, 100, cols[i]);
    }
    var arrowA = Math.min(1, Math.max(0, (lt - 1.2) / 0.6));
    ctx.save(); ctx.globalAlpha = arrowA; ctx.strokeStyle = RED; ctx.lineWidth = 12; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(W / 2 + 330, 1160); ctx.lineTo(W / 2 + 420, 1040); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(W / 2 + 420, 1040); ctx.lineTo(W / 2 + 376, 1050); ctx.moveTo(W / 2 + 420, 1040); ctx.lineTo(W / 2 + 408, 1082); ctx.stroke();
    ctx.restore();
    title(ctx, 'НИЖЕ — ВЫШЕ', TITLE_Y, 56, GOLD, Math.min(1, Math.max(0, (lt - 2.4) / 0.5)));
  }

  function kPullToGlobe(ctx, s, lt, p) {
    var e = C.easeInOutCubic(p);
    var scale = C.lerp(1.0, 0.55, e), by = C.lerp(1000, 680, e);
    globe(ctx, W / 2, 1300, C.lerp(340, 640, e), lt);
    ctx.save(); ctx.translate(W / 2, by); ctx.scale(scale, scale); ctx.translate(-W / 2, -by);
    mapSilhouette(ctx, ['BR'], W / 2, by, 620, 740, { base: 'rgba(46,155,79,0.95)' }, 'rgba(242,193,78,0.6)');
    ctx.restore();
    title(ctx, 'ТЕСНО ДОМА — В МИР', TITLE_Y, 58, GOLD, e);
  }

  function kFlagArrowDuo(ctx, s, lt, p) {
    flagHero(ctx, W / 2, 600, 'BR', 440, 'БРАЗИЛИЯ', true);
    flagHero(ctx, W / 2, 1300, s.data.code, 440, 'ВАШИНГТОН', true);
    var swing = Math.sin(lt * 1.8);
    if (swing > 0) flowArrow(ctx, W / 2 - 90, 1180, W / 2 - 90, 760, s.data.color, lt, 18);
    else flowArrow(ctx, W / 2 + 90, 760, W / 2 + 90, 1180, LIME, lt, 18);
    var ore = Math.min(1, Math.max(0, (lt - 1.2) / 0.5));
    ctx.save(); ctx.globalAlpha = ore;
    ctx.fillStyle = CYAN; ctx.beginPath(); ctx.arc(W / 2 + 300, 1000, 70, 0, 7); ctx.fill();
    ctx.font = '700 32px BrazilSans'; ctx.fillStyle = INK; ctx.textAlign = 'center'; ctx.fillText('РУДА', W / 2 + 300, 1012);
    ctx.restore();
    title(ctx, 'НЕ ССОРИТСЯ — ТОРГУЕТСЯ', TITLE_Y, 54, PAPER);
  }

  function kFlagArrowIn(ctx, s, lt, p) {
    flagHero(ctx, W / 2, 560, s.data.code, 460, 'ПЕКИН', true);
    flagHero(ctx, W / 2, 1280, 'BR', 460, 'БРАЗИЛИЯ', true);
    flowArrow(ctx, W / 2, 750, W / 2, 1120, s.data.color, lt, 24);
    var a = Math.min(1, Math.max(0, (lt - 0.6) / 0.5));
    ctx.save(); ctx.globalAlpha = a;
    ctx.fillStyle = 'rgba(14,36,22,0.85)'; C.roundRect(ctx, W / 2 - 260, 940, 520, 110, 16); ctx.fill();
    ctx.strokeStyle = GOLD; ctx.lineWidth = 3; C.roundRect(ctx, W / 2 - 260, 940, 520, 110, 16); ctx.stroke();
    ctx.font = '800 ' + LABEL_MIN + 'px BrazilSans'; ctx.fillStyle = GOLD; ctx.textAlign = 'center';
    ctx.fillText('ПОКУПАТЕЛЬ С ' + s.data.since, W / 2, 1004);
    ctx.restore();
  }

  function kChain(ctx, s, lt, p) {
    var stages = ['СОЯ', 'КОНТЕЙНЕР', 'КНР'];
    var n = Math.min(stages.length, 1 + Math.floor(lt / 0.8));
    for (var i = 0; i < 3; i++) {
      var cx = 190 + i * 350, cy = 1000, active = i < n;
      ctx.save(); if (!active) ctx.globalAlpha = 0.25;
      plinth(ctx, cx, cy + 150, 320, 220);
      if (i === 0) { ctx.fillStyle = '#C9A227'; ctx.beginPath(); ctx.ellipse(cx, cy, 110, 92, 0, 0, 7); ctx.fill(); }
      else if (i === 1) { ctx.fillStyle = CYAN; ctx.fillRect(cx - 120, cy - 70, 240, 140); ctx.strokeStyle = INK; ctx.lineWidth = 3; ctx.strokeRect(cx - 120, cy - 70, 240, 140); }
      else { C.drawFlagShape(ctx, 'CN', cx - 120, cy - 76, 240, 152); ctx.strokeStyle = GOLD; ctx.lineWidth = 4; ctx.strokeRect(cx - 120, cy - 76, 240, 152); }
      ctx.font = '700 ' + LABEL_MIN + 'px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center';
      ctx.fillText(stages[i], cx, cy + 210);
      ctx.restore();
      if (i < 2) flowArrow(ctx, cx + 170, cy, cx + 240, cy, LIME, lt, 10);
    }
    title(ctx, 'ДАЖЕ ПРАВЫЕ ФЕРМЕРЫ — ЗА КИТАЙ', TITLE_Y, 50, PAPER);
  }

  function kBricsArc(ctx, s, lt, p) {
    globe(ctx, W / 2, 1220, 280, lt);
    var codes = s.data.codes, n = codes.length;
    for (var i = 0; i < n; i++) {
      var a = Math.PI * (0.12 + 0.76 * (i / (n - 1)));
      var rx = 460, ry = 600;
      var tx = W / 2 - Math.cos(a) * rx, ty = 1220 - Math.sin(a) * ry * 0.72 - 120;
      var reveal = C.backOut(Math.min(1, Math.max(0, (lt - i * 0.28) / 0.5)));
      if (reveal <= 0) continue;
      ctx.save(); ctx.translate(tx, ty); ctx.scale(reveal, reveal); ctx.translate(-tx, -ty);
      flagHero(ctx, tx, ty, codes[i], 300, codes[i], true);
      ctx.restore();
    }
    title(ctx, 'БРИКС — СВОИ ВАЛЮТЫ, СВОЙ БАНК', TITLE_Y, 50, PAPER, Math.min(1, Math.max(0, (lt - 1.6) / 0.5)));
  }

  function kLever(ctx, s, lt, p) {
    var cx = W / 2, fy = 1080;
    var tilt = Math.sin(Math.min(1, lt / 1.2) * Math.PI * 0.5) * 0.26 * C.easeOutCubic(Math.min(1, lt / 1.2));
    ctx.save(); ctx.translate(cx, fy);
    ctx.fillStyle = GOLD2; ctx.beginPath(); ctx.moveTo(-40, 90); ctx.lineTo(40, 90); ctx.lineTo(0, 0); ctx.closePath(); ctx.fill();
    ctx.rotate(tilt);
    ctx.strokeStyle = GOLD; ctx.lineWidth = 22; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(-460, 0); ctx.lineTo(460, 0); ctx.stroke();
    plate(-460, -60, 'БРИКС-ПУЛ'); plate(460, 60, 'ЗАПАД');
    function plate(dx, dy, label) {
      ctx.save(); ctx.translate(dx, dy);
      ctx.fillStyle = 'rgba(245,241,230,0.14)'; C.roundRect(ctx, -200, -58, 400, 116, 16); ctx.fill();
      ctx.strokeStyle = GOLD; ctx.lineWidth = 3; C.roundRect(ctx, -200, -58, 400, 116, 16); ctx.stroke();
      ctx.font = '700 ' + LABEL_MIN + 'px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center';
      ctx.fillText(label, 0, 12);
      ctx.restore();
    }
    ctx.restore();
    title(ctx, 'РЫЧАГ НА ПЕРЕГОВОРАХ, НЕ ОКОП', TITLE_Y, 50, PAPER);
  }

  function kRuAfrica(ctx, s, lt, p) {
    flagHero(ctx, 320, 560, 'RU', 420, 'РОССИЯ', true);
    flowArrow(ctx, 440, 700, 820, 1020, CYAN, lt, 18);
    ctx.save(); ctx.globalAlpha = Math.min(1, Math.max(0, (lt - 0.6) / 0.4));
    ctx.fillStyle = '#C9A227'; ctx.beginPath(); ctx.ellipse(880, 1080, 70, 60, 0.3, 0, 7); ctx.fill();
    ctx.font = '700 32px BrazilSans'; ctx.fillStyle = INK; ctx.textAlign = 'center'; ctx.fillText('УДОБРЕНИЯ', 880, 1092);
    ctx.restore();
    var a2 = Math.min(1, Math.max(0, (lt - 1.3) / 0.6));
    ctx.save(); ctx.globalAlpha = a2;
    mapSilhouette(ctx, ['AO', 'MZ'], W / 2, 1270, 560, 520, { base: 'rgba(245,241,230,0.14)', hi: GOLD }, null, (Math.floor(lt * 1.2) % 2 === 0) ? 'AO' : 'MZ');
    ctx.restore();
    title(ctx, 'АФРИКА: АНГОЛА И МОЗАМБИК', TITLE_Y, 48, PAPER, a2);
  }

  function kCrack(ctx, s, lt, p) {
    mapSilhouette(ctx, ['BR', 'AR', 'UY'], W / 2, 1080, 880, 1080, { base: 'rgba(46,155,79,0.85)', hi: 'rgba(227,54,43,0.55)' }, 'rgba(242,193,78,0.4)', (Math.floor(lt) % 2 === 0) ? 'AR' : 'UY');
    var e = C.easeOutCubic(Math.min(1, lt / 1.0));
    ctx.save(); ctx.strokeStyle = YELLOW; ctx.lineWidth = 11; ctx.lineCap = 'round';
    ctx.beginPath();
    var pts = [[W / 2 - 60, 660], [W / 2 + 50, 860], [W / 2 - 70, 1060], [W / 2 + 30, 1300], [W / 2 - 40, 1500]];
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (var i = 1; i < pts.length; i++) {
      var tt = C.clamp((e * (pts.length - 1)) - (i - 1), 0, 1);
      if (tt <= 0) break;
      var x = C.lerp(pts[i - 1][0], pts[i][0], tt), y = C.lerp(pts[i - 1][1], pts[i][1], tt);
      ctx.lineTo(x, y);
    }
    ctx.shadowColor = YELLOW; ctx.shadowBlur = 24; ctx.stroke();
    ctx.restore();
    title(ctx, 'ДОМА ТРЕЩИНА: АРГЕНТИНА И УРУГВАЙ', TITLE_Y, 42, PAPER);
  }

  function kTripleArrow(ctx, s, lt, p) {
    var codes = s.data.codes, labels = ['ЯПОНИЯ', 'КОРЕЯ', 'КАНАДА'];
    mapSilhouette(ctx, ['BR'], W / 2, 1200, 440, 540, { base: 'rgba(46,155,79,0.85)' }, 'rgba(242,193,78,0.5)');
    for (var i = 0; i < 3; i++) {
      var ang = -0.9 + i * 0.9;
      var ex = W / 2 + Math.sin(ang) * 400, ey = 760 + i * 10;
      var reveal = Math.min(1, Math.max(0, (lt - i * 0.5) / 0.5));
      if (reveal <= 0) continue;
      ctx.save(); ctx.globalAlpha = reveal;
      flowArrow(ctx, W / 2, 980, ex, ey + 140, LIME, lt, 14);
      flagHero(ctx, ex, ey, codes[i], 300, labels[i], true);
      ctx.restore();
    }
    title(ctx, 'ТОГДА И МЫ САМИ', TITLE_Y, 58, GOLD);
  }

  function kFlagsFade(ctx, s, lt, p) {
    var codes = s.data.codes;
    var a = 1 - C.easeOutCubic(Math.min(1, lt / 1.4));
    ctx.save(); ctx.globalAlpha = Math.max(0.08, a);
    flagHero(ctx, W / 2 - 290, 950, codes[0], 380, 'ТРАМП', true);
    flagHero(ctx, W / 2 + 290, 950, codes[1], 380, 'ПЕКИН', true);
    ctx.restore();
    title(ctx, 'ГЛАВНАЯ УГРОЗА — НЕ ОНИ', 1340, 62, GOLD, Math.min(1, Math.max(0, (lt - 0.7) / 0.5)));
  }

  function kYearCounter(ctx, s, lt, p) {
    var e = C.easeOutCubic(Math.min(1, lt / 2.2));
    var yr = Math.round(C.lerp(s.data.fro, s.data.to, e));
    glowNumber(ctx, W / 2, 760, String(yr), 280, GOLD);
    title(ctx, 'ПАРЛАМЕНТ УЖЕ ЖДЁТ', 1040, 60, PAPER, Math.min(1, lt / 0.6));
    // второй бит (после 2.3с): силуэт дворца с пустым креслом и золотым вопросом — держит темп
    var a2 = Math.min(1, Math.max(0, (lt - 2.3) / 0.6));
    if (a2 > 0) {
      ctx.save(); ctx.globalAlpha = a2; ctx.translate(W / 2, 1360);
      ctx.strokeStyle = GOLD; ctx.lineWidth = 5; ctx.fillStyle = 'rgba(245,241,230,0.06)';
      ctx.beginPath();
      ctx.moveTo(-260, 180); ctx.lineTo(-260, 20); ctx.lineTo(-170, -120); ctx.lineTo(0, -190);
      ctx.lineTo(170, -120); ctx.lineTo(260, 20); ctx.lineTo(260, 180); ctx.closePath();
      ctx.fill(); ctx.stroke();
      for (var col = -2; col <= 2; col++) { ctx.beginPath(); ctx.moveTo(col * 70, 170); ctx.lineTo(col * 70, -10); ctx.stroke(); }
      // кресло
      ctx.fillStyle = INK; ctx.fillRect(-70, 60, 140, 110);
      ctx.fillRect(-70, -10, 140, 70);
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
    mapSilhouette(ctx, ['BR'], W / 2, 860, 680, 820, { base: 'rgba(46,155,79,0.9)' }, 'rgba(242,193,78,0.7)');
    var pop = C.backOut(Math.min(1, lt / 0.5));
    ctx.save(); ctx.translate(W / 2, 840); ctx.scale(pop, pop);
    halo(ctx, 0, 0, 420, 'rgba(255,213,74,0.4)');
    ctx.font = '900 260px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText('?', 6, 9);
    ctx.fillStyle = YELLOW; ctx.fillText('?', 0, 0);
    ctx.restore();
    var a2 = Math.min(1, Math.max(0, (lt - 0.9) / 0.5));
    ctx.save(); ctx.globalAlpha = a2;
    ctx.fillStyle = RED; C.roundRect(ctx, W / 2 - 300, 1460, 600, 150, 26); ctx.fill();
    ctx.strokeStyle = GOLD; ctx.lineWidth = 5; C.roundRect(ctx, W / 2 - 300, 1460, 600, 150, 26); ctx.stroke();
    ctx.font = '900 68px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center';
    ctx.fillText('ПОДПИШИСЬ', W / 2, 1556);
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
