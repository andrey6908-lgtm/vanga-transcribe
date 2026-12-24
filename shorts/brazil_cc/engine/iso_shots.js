// Стиль ISO — изометрическая инфографика. Канвас 2D, свои три тона на «грань», свои подписи.
(function () {
  'use strict';
  var C = window.CC, W = C.W, H = C.H;
  var GOLD = '#F2C14E', GOLD2 = '#E0A82E', YELLOW = '#FFD54A', BLUE = '#1B3F8F',
      LIME = '#7ED957', RED = '#E3362B', CYAN = '#3BB3E6', INK = '#0E2416', PAPER = '#F5F1E6';

  function bg(ctx, t) {
    var g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, '#0B2A1A'); g.addColorStop(1, '#163F23');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // лёгкая изометрическая сетка точек фоном
    ctx.save(); ctx.globalAlpha = 0.10; ctx.fillStyle = PAPER;
    var step = 64, off = (t * 10) % step;
    for (var y = -step; y < H + step; y += step) {
      for (var x = -step; x < W + step; x += step) {
        var xx = x + (((y / step) % 2) ? step / 2 : 0) + off;
        ctx.beginPath(); ctx.arc(xx, y, 2.2, 0, 7); ctx.fill();
      }
    }
    ctx.restore();
    // виньетка
    var v = ctx.createRadialGradient(W / 2, H * 0.42, H * 0.25, W / 2, H * 0.42, H * 0.75);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.45)');
    ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  }

  function title(ctx, text, y, size, color, alpha) {
    ctx.save(); ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.font = '800 ' + size + 'px BrazilSans, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.fillStyle = INK; ctx.save(); ctx.translate(0, 3); ctx.globalAlpha *= 0.5;
    ctx.fillText(text, W / 2, y); ctx.restore();
    ctx.fillStyle = color || PAPER;
    ctx.fillText(text, W / 2, y);
    ctx.restore();
  }

  function plinth(ctx, cx, cy, w, h, shade) {
    // плоская изометрическая «плита»-подложка: ромб с тремя тонами
    var hw = w / 2, hh = h / 2;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(cx, cy - hh); ctx.lineTo(cx + hw, cy - hh * 0.42);
    ctx.lineTo(cx, cy); ctx.lineTo(cx - hw, cy - hh * 0.42); ctx.closePath();
    ctx.fillStyle = shade || 'rgba(245,241,230,0.08)'; ctx.fill();
    ctx.strokeStyle = 'rgba(242,193,78,0.55)'; ctx.lineWidth = 2; ctx.stroke();
    ctx.restore();
  }

  function pin(ctx, x, y, label, color) {
    ctx.save();
    ctx.strokeStyle = color || GOLD; ctx.lineWidth = 2.5;
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - 46); ctx.lineTo(x + 70, y - 46); ctx.stroke();
    ctx.beginPath(); ctx.arc(x, y, 6, 0, 7); ctx.fillStyle = color || GOLD; ctx.fill();
    ctx.strokeStyle = INK; ctx.lineWidth = 1.2; ctx.stroke();
    ctx.font = '700 28px BrazilSans, sans-serif'; ctx.textAlign = 'left'; ctx.textBaseline = 'bottom';
    ctx.fillStyle = PAPER; ctx.fillText(label, x + 10, y - 50);
    ctx.restore();
  }

  function flagPlinth(ctx, cx, cy, code, scale, label, lit) {
    scale = scale || 1;
    var w = 150 * scale, h = 100 * scale;
    plinth(ctx, cx, cy + h * 0.55, w * 1.35, h * 1.0);
    ctx.save();
    if (!lit) { ctx.globalAlpha = 0.35; ctx.filter = 'grayscale(1)'; }
    C.drawFlagShape(ctx, code, cx - w / 2, cy - h / 2, w, h);
    ctx.restore();
    ctx.strokeStyle = GOLD; ctx.lineWidth = 3; ctx.strokeRect(cx - w / 2, cy - h / 2, w, h);
    if (label) {
      ctx.font = '700 24px BrazilSans, sans-serif'; ctx.textAlign = 'center'; ctx.fillStyle = PAPER;
      ctx.fillText(label, cx, cy + h / 2 + 36);
    }
  }

  function flowArrow(ctx, x0, y0, x1, y1, color, t, lw) {
    var dx = x1 - x0, dy = y1 - y0;
    var mx = (x0 + x1) / 2 + dy * 0.18, my = (y0 + y1) / 2 - dx * 0.18;
    ctx.save();
    ctx.strokeStyle = color; ctx.lineWidth = lw || 14; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.quadraticCurveTo(mx, my, x1, y1); ctx.stroke();
    // бегущий свет
    var p = (t * 0.6) % 1;
    function q(tt) { var a = 1 - tt; return [a * a * x0 + 2 * a * tt * mx + tt * tt * x1, a * a * y0 + 2 * a * tt * my + tt * tt * y1]; }
    var pt = q(p);
    ctx.fillStyle = '#FFFFFF'; ctx.globalAlpha = 0.9;
    ctx.beginPath(); ctx.arc(pt[0], pt[1], (lw || 14) * 0.6, 0, 7); ctx.fill();
    // голова стрелки
    var tip = q(0.98), back = q(0.9);
    var ang = Math.atan2(tip[1] - back[1], tip[0] - back[0]);
    ctx.globalAlpha = 1; ctx.fillStyle = color;
    ctx.save(); ctx.translate(x1, y1); ctx.rotate(ang);
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-26, -14); ctx.lineTo(-26, 14); ctx.closePath(); ctx.fill();
    ctx.restore();
    ctx.restore();
  }

  function mapSilhouette(ctx, codes, cx, cy, sizeW, sizeH, fillStyle, glow, highlightCode) {
    var bbox = C.unionBBox(codes);
    var proj = C.fitProjector(bbox, { x: cx - sizeW / 2, y: cy - sizeH / 2, w: sizeW, h: sizeH }, 10);
    ctx.save();
    if (glow) { ctx.shadowColor = glow; ctx.shadowBlur = 36; }
    for (var i = 0; i < codes.length; i++) {
      var ring = window.BRAZIL_DATA.geo[codes[i]]; if (!ring) continue;
      C.ringPath(ctx, ring, proj);
      ctx.fillStyle = (highlightCode === codes[i]) ? (fillStyle.hi || fillStyle) : (fillStyle.base || fillStyle);
      ctx.fill();
      ctx.lineWidth = 2.5; ctx.strokeStyle = GOLD; ctx.stroke();
    }
    ctx.restore();
    return proj;
  }

  function globe(ctx, cx, cy, r, t) {
    ctx.save();
    ctx.strokeStyle = 'rgba(123,217,230,0.55)'; ctx.lineWidth = 1.6;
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
    // узлы-столицы
    var nodes = [[-0.5, -0.1], [0.3, 0.2], [0.55, -0.3], [-0.2, 0.35]];
    for (var n = 0; n < nodes.length; n++) {
      var ang2 = rot * 1.3 + n * 1.7;
      var nx = cx + Math.cos(ang2) * r * 0.75, ny = cy + nodes[n][1] * r * 0.9;
      var pulse = 3 + 2 * Math.sin(t * 4 + n);
      ctx.beginPath(); ctx.arc(nx, ny, pulse, 0, 7); ctx.fillStyle = YELLOW; ctx.fill();
    }
    ctx.restore();
  }

  function countUpText(ctx, cx, cy, val, size, color, suffix) {
    ctx.save();
    ctx.font = '800 ' + size + 'px BrazilSans, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(C.fmtInt(val) + (suffix || ''), cx + 3, cy + 4);
    ctx.fillStyle = color || GOLD; ctx.fillText(C.fmtInt(val) + (suffix || ''), cx, cy);
    ctx.restore();
  }

  // ---------------- 19 kinds -----------------------------------------
  function kBigNumber(ctx, s, lt, p) {
    plinth(ctx, W / 2, 980, 760, 420);
    var pop = C.backOut(Math.min(1, lt / 0.45));
    ctx.save(); ctx.translate(W / 2, 880); ctx.scale(pop, pop);
    ctx.font = '900 360px BrazilSans, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(s.data.num, 6, 10);
    var g = ctx.createLinearGradient(-150, -150, 150, 150);
    g.addColorStop(0, YELLOW); g.addColorStop(0.5, GOLD); g.addColorStop(1, GOLD2);
    ctx.fillStyle = g; ctx.fillText(s.data.num, 0, 0);
    ctx.restore();
    title(ctx, s.data.label, 1180, 56, PAPER, Math.min(1, lt / 0.3));
  }

  function kCounterSeats(ctx, s, lt, p) {
    plinth(ctx, W / 2, 1000, 820, 440);
    var v = Math.round(s.data.value * C.easeOutCubic(Math.min(1, lt / 0.9)));
    countUpText(ctx, W / 2, 880, v, 190, RED, '');
    ctx.save(); ctx.font = '700 70px BrazilSans, sans-serif'; ctx.textAlign = 'center'; ctx.fillStyle = PAPER;
    ctx.fillText('ИЗ ' + s.data.total, W / 2, 1020); ctx.restore();
    title(ctx, s.data.label, 1140, 48, PAPER);
    // тик-тик — красные квадратики набегают
    var n = Math.floor(C.clamp(lt / 0.06, 0, 18));
    for (var i = 0; i < n; i++) {
      var col = i % 9, row = Math.floor(i / 9);
      ctx.fillStyle = RED; ctx.fillRect(W / 2 - 220 + col * 50, 1180 + row * 50, 40, 40);
    }
  }

  function kDebtArrow(ctx, s, lt, p) {
    var bx = W / 2 - 60, baseY = 1280, topY = 760;
    var h = C.easeOutCubic(Math.min(1, lt / 0.8)) * (baseY - topY);
    var g = ctx.createLinearGradient(0, baseY, 0, baseY - h);
    g.addColorStop(0, RED); g.addColorStop(1, YELLOW);
    ctx.fillStyle = g; ctx.fillRect(bx - 70, baseY - h, 140, h);
    ctx.save(); ctx.translate(bx, baseY - h);
    ctx.fillStyle = YELLOW;
    ctx.beginPath(); ctx.moveTo(-90, 0); ctx.lineTo(90, 0); ctx.lineTo(0, -90); ctx.closePath(); ctx.fill();
    ctx.restore();
    countUpText(ctx, W / 2 + 220, 920, Math.round(s.data.pct * C.easeOutCubic(Math.min(1, lt / 0.8))), 140, GOLD, '%');
    title(ctx, s.data.label, 1430, 50, PAPER);
  }

  function kBrazilFlare(ctx, s, lt, p) {
    globe(ctx, W / 2, 1150, 480, lt);
    var glowA = 0.3 + 0.5 * Math.sin(lt * 2.2) * Math.min(1, lt / 1.5) * 0.5 + Math.min(1, lt / 2);
    mapSilhouette(ctx, ['BR'], W / 2, 1020, 520, 620, { base: 'rgba(46,155,79,0.9)' }, 'rgba(242,193,78,' + Math.min(0.9, glowA) + ')');
    title(ctx, 'ЦЕНТР СИЛЫ?', 1580, 62, GOLD, Math.min(1, Math.max(0, (lt - 1.6) / 0.6)));
  }

  function kPortrait(ctx, s, lt, p) {
    plinth(ctx, W / 2, 1300, 760, 1100);
    var img = window.LULA_IMG;
    var zoom = 1.06 + 0.10 * C.easeOutCubic(Math.min(1, lt / (s.t1 - s.t0)));
    var cx = W / 2, cy = 900, w = 700, h = 980;
    ctx.save();
    C.roundRect(ctx, cx - w / 2, cy - h / 2, w, h, 18); ctx.clip();
    if (img && img.complete && img.naturalWidth) {
      var ir = img.naturalWidth / img.naturalHeight, tr = w / h, sw, sh, sx, sy;
      if (ir > tr) { sh = img.naturalHeight; sw = sh * tr; } else { sw = img.naturalWidth; sh = sw / tr; }
      sx = (img.naturalWidth - sw) / 2; sy = (img.naturalHeight - sh) * 0.18;
      ctx.translate(cx, cy); ctx.scale(zoom, zoom); ctx.translate(-cx, -cy);
      ctx.drawImage(img, sx, sy, sw, sh, cx - w / 2, cy - h / 2, w, h);
    } else {
      ctx.fillStyle = '#20331F'; ctx.fillRect(cx - w / 2, cy - h / 2, w, h);
      ctx.fillStyle = GOLD; ctx.font = '800 48px BrazilSans'; ctx.textAlign = 'center';
      ctx.fillText('ЛУЛА ДА СИЛВА', cx, cy);
    }
    ctx.restore();
    ctx.strokeStyle = GOLD; ctx.lineWidth = 6; C.roundRect(ctx, cx - w / 2, cy - h / 2, w, h, 18); ctx.stroke();
    // подпись-плашка «кто»
    var capA = Math.min(1, Math.max(0, (lt - 0.3) / 0.4));
    ctx.save(); ctx.globalAlpha = capA;
    var by = cy + h / 2 + 10;
    ctx.fillStyle = 'rgba(14,36,22,0.88)'; C.roundRect(ctx, cx - 360, by, 720, 92, 14); ctx.fill();
    ctx.strokeStyle = GOLD; ctx.lineWidth = 2; C.roundRect(ctx, cx - 360, by, 720, 92, 14); ctx.stroke();
    ctx.font = '700 32px BrazilSans'; ctx.textAlign = 'center'; ctx.fillStyle = PAPER;
    ctx.fillText(s.data.caption, cx, by + 58);
    ctx.restore();
  }

  function kSeatsGrid(ctx, s, lt, p) {
    var total = s.data.total, red = s.data.red;
    var cols = 27, rows = Math.ceil(total / cols);
    var cw = 30, ch = 30, gx = 6, gy = 6;
    var gridW = cols * (cw + gx), gridH = rows * (ch + gy);
    var ox = W / 2 - gridW / 2, oy = 760;
    plinth(ctx, W / 2, oy + gridH / 2, gridW + 140, gridH + 220);
    var n = Math.floor(C.easeOutCubic(Math.min(1, lt / 3.2)) * total);
    for (var i = 0; i < n; i++) {
      var c = i % cols, r = Math.floor(i / cols);
      ctx.fillStyle = i < red ? RED : LIME;
      ctx.fillRect(ox + c * (cw + gx), oy + r * (ch + gy), cw, ch);
    }
    title(ctx, 'ПАРЛАМЕНТ: КАЖДЫЙ БЮДЖЕТ — БОЙ', oy + gridH + 70, 42, PAPER);
    countUpText(ctx, W / 2, oy + gridH + 150, n < red ? n : red, 70, RED, ' ПРОТИВ');
  }

  function kGauges(ctx, s, lt, p) {
    var labels = ['РОСТ, %', 'ДОЛГ / ВВП, %'];
    var vals = [s.data.growth, s.data.debt], maxv = [6, 100], cols = [LIME, RED];
    for (var i = 0; i < 2; i++) {
      var cx = W / 2 + (i === 0 ? -200 : 200), baseY = 1300, topY = 760;
      var frac = C.clamp(vals[i] / maxv[i], 0, 1);
      var grow = C.easeOutCubic(Math.min(1, Math.max(0, lt - i * 0.3) / 1.0));
      var h = (baseY - topY) * frac * grow;
      ctx.fillStyle = 'rgba(245,241,230,0.10)'; ctx.fillRect(cx - 80, topY, 160, baseY - topY);
      ctx.fillStyle = cols[i]; ctx.fillRect(cx - 80, baseY - h, 160, h);
      ctx.strokeStyle = GOLD; ctx.lineWidth = 2; ctx.strokeRect(cx - 80, topY, 160, baseY - topY);
      ctx.font = '700 32px BrazilSans'; ctx.textAlign = 'center'; ctx.fillStyle = PAPER;
      ctx.fillText(labels[i], cx, baseY + 60);
      countUpText(ctx, cx, topY - 60, vals[i] * grow, 56, cols[i], i === 0 ? '%' : '%');
    }
    var arrowA = Math.min(1, Math.max(0, (lt - 1.2) / 0.6));
    ctx.save(); ctx.globalAlpha = arrowA; ctx.strokeStyle = RED; ctx.lineWidth = 8; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(W / 2 + 260, 1160); ctx.lineTo(W / 2 + 320, 1080); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(W / 2 + 320, 1080); ctx.lineTo(W / 2 + 296, 1086); ctx.moveTo(W / 2 + 320, 1080); ctx.lineTo(W / 2 + 312, 1104); ctx.stroke();
    ctx.restore();
  }

  function kPullToGlobe(ctx, s, lt, p) {
    var e = C.easeInOutCubic(p);
    var scale = C.lerp(1.0, 0.42, e), by = C.lerp(1000, 640, e);
    globe(ctx, W / 2, 1300, C.lerp(260, 560, e), lt);
    ctx.save(); ctx.translate(W / 2, by); ctx.scale(scale, scale); ctx.translate(-W / 2, -by);
    mapSilhouette(ctx, ['BR'], W / 2, by, 460, 560, { base: 'rgba(46,155,79,0.95)' }, 'rgba(242,193,78,0.6)');
    ctx.restore();
    title(ctx, 'ТЕСНО ДОМА — В МИР', 1580, 50, GOLD, e);
  }

  function kFlagArrowDuo(ctx, s, lt, p) {
    flagPlinth(ctx, W / 2, 620, 'BR', 1.0, 'БРАЗИЛИЯ', true);
    flagPlinth(ctx, W / 2, 1420, s.data.code, 1.0, 'ВАШИНГТОН', true);
    var swing = Math.sin(lt * 1.8);
    if (swing > 0) flowArrow(ctx, W / 2 - 60, 1340, W / 2 - 60, 720, s.data.color, lt, 12);
    else flowArrow(ctx, W / 2 + 60, 720, W / 2 + 60, 1340, LIME, lt, 12);
    var ore = Math.min(1, Math.max(0, (lt - 1.2) / 0.5));
    ctx.save(); ctx.globalAlpha = ore;
    ctx.fillStyle = CYAN; ctx.beginPath(); ctx.arc(W / 2 + 230, 1020, 54, 0, 7); ctx.fill();
    ctx.font = '700 26px BrazilSans'; ctx.fillStyle = INK; ctx.textAlign = 'center'; ctx.fillText('РУДА', W / 2 + 230, 1030);
    ctx.restore();
    title(ctx, 'НЕ ССОРИТСЯ — ТОРГУЕТСЯ', 1580, 44, PAPER);
  }

  function kFlagArrowIn(ctx, s, lt, p) {
    flagPlinth(ctx, W / 2, 560, s.data.code, 1.15, 'ПЕКИН', true);
    flagPlinth(ctx, W / 2, 1460, 'BR', 1.15, 'БРАЗИЛИЯ', true);
    flowArrow(ctx, W / 2, 660, W / 2, 1340, s.data.color, lt, 18);
    var a = Math.min(1, Math.max(0, (lt - 0.6) / 0.5));
    ctx.save(); ctx.globalAlpha = a;
    ctx.fillStyle = 'rgba(14,36,22,0.85)'; C.roundRect(ctx, W / 2 - 220, 980, 440, 90, 16); ctx.fill();
    ctx.strokeStyle = GOLD; ctx.lineWidth = 2; C.roundRect(ctx, W / 2 - 220, 980, 440, 90, 16); ctx.stroke();
    ctx.font = '800 36px BrazilSans'; ctx.fillStyle = GOLD; ctx.textAlign = 'center';
    ctx.fillText('ГЛАВНЫЙ ПОКУПАТЕЛЬ С ' + s.data.since, W / 2, 1040);
    ctx.restore();
  }

  function kChain(ctx, s, lt, p) {
    var stages = ['СОЯ', 'КОНТЕЙНЕР', 'КНР'];
    var n = Math.min(stages.length, 1 + Math.floor(lt / 0.8));
    for (var i = 0; i < 3; i++) {
      var cx = 260 + i * 280, cy = 1000, active = i < n;
      ctx.save(); if (!active) ctx.globalAlpha = 0.25;
      plinth(ctx, cx, cy + 90, 220, 150);
      if (i === 0) { ctx.fillStyle = '#C9A227'; ctx.beginPath(); ctx.ellipse(cx, cy, 70, 58, 0, 0, 7); ctx.fill(); }
      else if (i === 1) { ctx.fillStyle = CYAN; ctx.fillRect(cx - 80, cy - 46, 160, 92); ctx.strokeStyle = INK; ctx.strokeRect(cx - 80, cy - 46, 160, 92); }
      else { C.drawFlagShape(ctx, 'CN', cx - 80, cy - 50, 160, 100); ctx.strokeStyle = GOLD; ctx.lineWidth = 3; ctx.strokeRect(cx - 80, cy - 50, 160, 100); }
      ctx.font = '700 26px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center';
      ctx.fillText(stages[i], cx, cy + 130);
      ctx.restore();
      if (i < 2) flowArrow(ctx, cx + 110, cy, cx + 170, cy, LIME, lt, 8);
    }
    title(ctx, 'ДАЖЕ ПРАВЫЕ ФЕРМЕРЫ — ЗА КИТАЙ', 1360, 42, PAPER);
  }

  function kBricsArc(ctx, s, lt, p) {
    globe(ctx, W / 2, 1180, 220, lt);
    var codes = s.data.codes, n = codes.length;
    for (var i = 0; i < n; i++) {
      var a = Math.PI * (0.18 + 0.64 * (i / (n - 1)));
      var rx = 420, ry = 560;
      var tx = W / 2 - Math.cos(a) * rx, ty = 1180 - Math.sin(a) * ry * 0.72 - 140;
      var reveal = C.backOut(Math.min(1, Math.max(0, (lt - i * 0.28) / 0.5)));
      if (reveal <= 0) continue;
      ctx.save(); ctx.translate(tx, ty); ctx.scale(reveal, reveal); ctx.translate(-tx, -ty);
      flagPlinth(ctx, tx, ty, codes[i], 0.62, codes[i], true);
      ctx.restore();
    }
    title(ctx, 'БРИКС — СВОИ ВАЛЮТЫ, СВОЙ БАНК', 1580, 42, PAPER, Math.min(1, Math.max(0, (lt - 1.6) / 0.5)));
  }

  function kLever(ctx, s, lt, p) {
    var cx = W / 2, fy = 1120;
    var tilt = Math.sin(Math.min(1, lt / 1.2) * Math.PI * 0.5) * 0.26 * C.easeOutCubic(Math.min(1, lt / 1.2));
    ctx.save(); ctx.translate(cx, fy);
    ctx.fillStyle = GOLD2; ctx.beginPath(); ctx.moveTo(-26, 60); ctx.lineTo(26, 60); ctx.lineTo(0, 0); ctx.closePath(); ctx.fill();
    ctx.rotate(tilt);
    ctx.strokeStyle = GOLD; ctx.lineWidth = 14; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(-320, 0); ctx.lineTo(320, 0); ctx.stroke();
    flagPlinth2(-320, -40, 'BR+RU+IN+CN+ZA пул');
    flagPlinth2(320, 40, 'ВАШИНГТОН / БРЮССЕЛЬ');
    function flagPlinth2(dx, dy, label) {
      ctx.save(); ctx.translate(dx, dy);
      ctx.fillStyle = 'rgba(245,241,230,0.12)'; C.roundRect(ctx, -140, -40, 280, 80, 12); ctx.fill();
      ctx.strokeStyle = GOLD; ctx.lineWidth = 2; C.roundRect(ctx, -140, -40, 280, 80, 12); ctx.stroke();
      ctx.font = '700 24px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center';
      ctx.fillText(label, 0, 8);
      ctx.restore();
    }
    ctx.restore();
    title(ctx, 'РЫЧАГ НА ПЕРЕГОВОРАХ, НЕ ОКОП', 1520, 42, PAPER);
  }

  function kRuAfrica(ctx, s, lt, p) {
    flagPlinth(ctx, 300, 560, 'RU', 1.0, 'РОССИЯ', true);
    flowArrow(ctx, 380, 660, 700, 980, CYAN, lt, 14);
    ctx.save(); ctx.globalAlpha = Math.min(1, Math.max(0, (lt - 0.6) / 0.4));
    ctx.fillStyle = '#C9A227'; ctx.beginPath(); ctx.ellipse(760, 1020, 46, 40, 0.3, 0, 7); ctx.fill();
    ctx.font = '700 24px BrazilSans'; ctx.fillStyle = INK; ctx.textAlign = 'center'; ctx.fillText('УДОБРЕНИЯ', 760, 1028);
    ctx.restore();
    var a2 = Math.min(1, Math.max(0, (lt - 1.3) / 0.6));
    ctx.save(); ctx.globalAlpha = a2;
    mapSilhouette(ctx, ['AO', 'MZ'], W / 2, 1480, 520, 560, { base: 'rgba(245,241,230,0.14)', hi: GOLD }, null, (Math.floor(lt * 1.2) % 2 === 0) ? 'AO' : 'MZ');
    ctx.restore();
    title(ctx, 'АФРИКА: АНГОЛА И МОЗАМБИК — ОДИН ЯЗЫК', 1580, 38, PAPER, a2);
  }

  function kCrack(ctx, s, lt, p) {
    var proj = mapSilhouette(ctx, ['BR', 'AR', 'UY'], W / 2, 1100, 760, 980, { base: 'rgba(46,155,79,0.85)', hi: 'rgba(227,54,43,0.55)' }, 'rgba(242,193,78,0.4)', (Math.floor(lt) % 2 === 0) ? 'AR' : 'UY');
    var e = C.easeOutCubic(Math.min(1, lt / 1.0));
    ctx.save(); ctx.strokeStyle = YELLOW; ctx.lineWidth = 8; ctx.lineCap = 'round';
    ctx.beginPath();
    var pts = [[W / 2 - 40, 720], [W / 2 + 30, 880], [W / 2 - 50, 1040], [W / 2 + 20, 1220], [W / 2 - 30, 1420]];
    var total = Math.floor(e * (pts.length - 1) * 40);
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (var i = 1; i < pts.length; i++) {
      var tt = C.clamp((e * (pts.length - 1)) - (i - 1), 0, 1);
      if (tt <= 0) break;
      var x = C.lerp(pts[i - 1][0], pts[i][0], tt), y = C.lerp(pts[i - 1][1], pts[i][1], tt);
      ctx.lineTo(x, y);
    }
    ctx.shadowColor = YELLOW; ctx.shadowBlur = 18; ctx.stroke();
    ctx.restore();
    title(ctx, 'ДОМА ТРЕЩИНА: АРГЕНТИНА И УРУГВАЙ', 1580, 40, PAPER);
  }

  function kTripleArrow(ctx, s, lt, p) {
    var codes = s.data.codes, labels = ['ЯПОНИЯ', 'КОРЕЯ', 'КАНАДА'];
    mapSilhouette(ctx, ['BR'], W / 2, 1150, 340, 420, { base: 'rgba(46,155,79,0.85)' }, 'rgba(242,193,78,0.5)');
    for (var i = 0; i < 3; i++) {
      var ang = -0.9 + i * 0.9;
      var ex = W / 2 + Math.sin(ang) * 420, ey = 1150 - Math.cos(ang) * 10 - 420 + i * 40;
      var reveal = Math.min(1, Math.max(0, (lt - i * 0.5) / 0.5));
      if (reveal <= 0) continue;
      ctx.save(); ctx.globalAlpha = reveal;
      flowArrow(ctx, W / 2, 950, ex, ey, LIME, lt, 10);
      flagPlinth(ctx, ex, ey - 70, codes[i], 0.55, labels[i], true);
      ctx.restore();
    }
    title(ctx, 'ТОГДА И МЫ САМИ', 1580, 48, GOLD);
  }

  function kFlagsFade(ctx, s, lt, p) {
    var codes = s.data.codes;
    var a = 1 - C.easeOutCubic(Math.min(1, lt / 1.4));
    ctx.save(); ctx.globalAlpha = Math.max(0.08, a);
    flagPlinth(ctx, W / 2 - 220, 900, codes[0], 1.0, 'ТРАМП', true);
    flagPlinth(ctx, W / 2 + 220, 900, codes[1], 1.0, 'ПЕКИН', true);
    ctx.restore();
    title(ctx, 'ГЛАВНАЯ УГРОЗА — НЕ ОНИ', 1260, 54, GOLD, Math.min(1, Math.max(0, (lt - 0.7) / 0.5)));
  }

  function kYearCounter(ctx, s, lt, p) {
    var e = C.easeOutCubic(Math.min(1, lt / 2.6));
    var yr = Math.round(C.lerp(s.data.fro, s.data.to, e));
    plinth(ctx, W / 2, 940, 700, 400);
    countUpText(ctx, W / 2, 900, yr, 170, GOLD, '');
    ctx.save(); ctx.globalAlpha = 0.9;
    ctx.fillStyle = 'rgba(245,241,230,0.12)';
    ctx.save(); ctx.translate(W / 2, 1420); ctx.scale(1, 1);
    ctx.beginPath(); ctx.moveTo(-170, 160); ctx.lineTo(170, 160); ctx.lineTo(120, -90); ctx.lineTo(-120, -90); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = GOLD; ctx.lineWidth = 3; ctx.stroke();
    ctx.fillStyle = INK; ctx.beginPath(); ctx.rect(-54, -36, 108, 120); ctx.fill();
    ctx.restore();
    ctx.restore();
    title(ctx, 'ПАРЛАМЕНТ УЖЕ ЖДЁТ', 1580, 48, PAPER);
  }

  function kEnding(ctx, s, lt, p) {
    mapSilhouette(ctx, ['BR'], W / 2, 860, 560, 700, { base: 'rgba(46,155,79,0.9)' }, 'rgba(242,193,78,0.7)');
    var pop = C.backOut(Math.min(1, lt / 0.5));
    ctx.save(); ctx.translate(W / 2, 840); ctx.scale(pop, pop);
    ctx.font = '900 220px BrazilSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText('?', 5, 8);
    ctx.fillStyle = YELLOW; ctx.fillText('?', 0, 0);
    ctx.restore();
    var a2 = Math.min(1, Math.max(0, (lt - 0.9) / 0.5));
    ctx.save(); ctx.globalAlpha = a2;
    ctx.fillStyle = RED; C.roundRect(ctx, W / 2 - 280, 1480, 560, 140, 24); ctx.fill();
    ctx.strokeStyle = GOLD; ctx.lineWidth = 4; C.roundRect(ctx, W / 2 - 280, 1480, 560, 140, 24); ctx.stroke();
    ctx.font = '900 64px BrazilSans'; ctx.fillStyle = PAPER; ctx.textAlign = 'center';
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
