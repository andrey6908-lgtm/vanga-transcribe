// Стиль «НЕОН-ХРОНИКА» — «33 игры на 96+» (ШОРТС, движок cinecode, клон deco_shots.js по структуре).
(function () {
  'use strict';
  var C = window.CC, W = C.W, H = C.H;

  var BG0 = '#07071A', BG1 = '#1A1038';
  var PINK = '#FF4FD8', CYAN = '#37B6FF', GOLD = '#F2C14E', INK = '#0A0714', PAPER = '#FFFFFF';
  var PK = { NIN: '#E8463C', PS: '#2F6BFF', PC: '#B36CFF', SEG: '#FF9F1C', XBX: '#35D07F', MUL: '#8A8FA8' };
  var PK_LABEL = { NIN: 'NINTENDO', PS: 'PLAYSTATION', PC: 'PC', SEG: 'SEGA', XBX: 'XBOX', MUL: 'МУЛЬТИ' };
  var TITLE_Y = 1560;

  // ---- фон: живой всегда (звёздная пыль + световой проход + лёгкая дымка-туманность) ----
  function bg(ctx, t) {
    var g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, BG0); g.addColorStop(0.5, '#120B2C'); g.addColorStop(1, BG1);
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // туманность
    var nb = ctx.createRadialGradient(W * 0.3, H * 0.28, 0, W * 0.3, H * 0.28, W * 1.1);
    nb.addColorStop(0, 'rgba(255,79,216,0.14)'); nb.addColorStop(1, 'rgba(255,79,216,0)');
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = nb; ctx.fillRect(0, 0, W, H); ctx.restore();
    var nb2 = ctx.createRadialGradient(W * 0.75, H * 0.75, 0, W * 0.75, H * 0.75, W * 1.0);
    nb2.addColorStop(0, 'rgba(55,182,255,0.12)'); nb2.addColorStop(1, 'rgba(55,182,255,0)');
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = nb2; ctx.fillRect(0, 0, W, H); ctx.restore();
    C.floatingParticles(ctx, t, 36, '#CFE8FF');
    C.lightSweep(ctx, t, 'rgba(255,214,110,0.09)', 6.5);
    var v = ctx.createRadialGradient(W / 2, H * 0.42, H * 0.12, W / 2, H * 0.42, H * 0.86);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.55)');
    ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  }

  // ---- линия со свечением (≥6px, двойной обвод + яркое ядро) ----
  function neon(ctx, drawPath, color, lw) {
    lw = Math.max(lw || 8, 6);
    ctx.save();
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    ctx.shadowColor = color; ctx.shadowBlur = lw * 2.2;
    ctx.strokeStyle = color; ctx.lineWidth = lw; drawPath(ctx); ctx.stroke();
    ctx.shadowBlur = 0;
    ctx.strokeStyle = 'rgba(255,255,255,0.75)'; ctx.lineWidth = Math.max(2, lw * 0.32); drawPath(ctx); ctx.stroke();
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

  function title(ctx, text, y, size, alpha) {
    ctx.save(); ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.font = '800 ' + size + 'px GamesSans, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.fillStyle = INK; ctx.fillText(text, W / 2 + 3, y + 3);
    var g = ctx.createLinearGradient(W / 2 - 320, y, W / 2 + 320, y);
    g.addColorStop(0, PINK); g.addColorStop(1, CYAN);
    ctx.fillStyle = g; ctx.fillText(text, W / 2, y);
    ctx.restore();
  }

  // Плашка балла 120x90, золотая, скругление 10px; 99 — крупнее с ореолом.
  function scorePlaque(ctx, cx, cy, score, scale) {
    scale = scale || 1;
    var w = 120 * scale, h = 90 * scale, big = score >= 99;
    if (big) halo(ctx, cx, cy, 170 * scale, 'rgba(242,193,78,0.55)');
    ctx.save(); ctx.translate(cx, cy);
    ctx.shadowColor = 'rgba(242,193,78,0.8)'; ctx.shadowBlur = big ? 26 : 14;
    var g = ctx.createLinearGradient(0, -h / 2, 0, h / 2);
    g.addColorStop(0, '#FFE28A'); g.addColorStop(1, GOLD);
    ctx.fillStyle = g;
    C.roundRect(ctx, -w / 2, -h / 2, w, h, 10 * scale); ctx.fill();
    ctx.shadowBlur = 0;
    ctx.fillStyle = INK; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = '900 ' + Math.round((big ? 56 : 48) * scale) + 'px GamesSans';
    ctx.fillText(String(score), 1, 2 * scale);
    ctx.restore();
  }

  function platformDot(ctx, cx, cy, pk, label, size) {
    size = size || 14;
    ctx.save();
    ctx.fillStyle = PK[pk] || PK.MUL; ctx.shadowColor = PK[pk] || PK.MUL; ctx.shadowBlur = size * 1.4;
    ctx.beginPath(); ctx.arc(cx, cy, size, 0, 7); ctx.fill();
    ctx.shadowBlur = 0;
    ctx.font = '700 26px GamesSans'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(255,255,255,0.78)';
    ctx.fillText((label || '').toUpperCase(), cx + size + 12, cy + 1);
    ctx.restore();
  }

  // ---- ось лет: вертикальная линия слева, метки каждые 5 лет, окно [yTop..yBot] на экран [y0..y1] ----
  function axisY(yTop, yBot, year, y0, y1) {
    var p = (year - yTop) / Math.max(1, (yBot - yTop));
    return C.lerp(y0, y1, p);
  }

  // Бегущий отблеск вдоль оси лет, период 2.4с — ось «реально едет» даже когда строки статичны
  // (брифу: новое движение не реже чем каждые 2,5 с).
  function axisPulse(ctx, ax, y0, y1, t, color) {
    var period = 2.4, ph = (t % period) / period;
    var y = C.lerp(y0 - 20, y1 + 20, ph);
    halo(ctx, ax, y, 50, color, 0.85 * (1 - Math.pow(Math.abs(ph - 0.5) * 2, 2)));
  }

  function drawAxis(ctx, yTop, yBot, y0, y1, highlightYear) {
    var AX = 112;
    neon(ctx, function (c) { c.beginPath(); c.moveTo(AX, y0 - 40); c.lineTo(AX, y1 + 40); }, CYAN, 7);
    ctx.save();
    ctx.font = '700 32px GamesSans'; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    for (var yr = Math.ceil(yTop / 5) * 5; yr <= yBot; yr += 5) {
      var y = axisY(yTop, yBot, yr, y0, y1);
      ctx.fillStyle = (yr === highlightYear) ? GOLD : 'rgba(207,232,255,0.6)';
      ctx.fillText(String(yr), AX - 22, y);
      ctx.fillStyle = 'rgba(207,232,255,0.45)';
      ctx.fillRect(AX - 14, y - 2, 14, 4);
    }
    ctx.restore();
    return AX;
  }

  // Строка игры: влетает слева с отскоком, искра бежит по ветке от оси (от истинного года yearY)
  // к строке (rowY — строки каскадом, чтобы совпадающие года не ложились друг на друга).
  function gameRow(ctx, ax, yearY, rowY, entry, p, pulse) {
    var e = C.backOut(Math.min(1, p / 0.55));
    var x0 = ax + 70, xRow = C.lerp(-260, 0, e);
    ctx.save(); ctx.globalAlpha = C.clamp(p / 0.25, 0, 1);
    ctx.translate(xRow, 0);
    // ветка-уголок: от метки года на оси к строке
    var branchX = ax + 46, elbowX = ax + 22;
    var col = PK[entry.pk] || PK.MUL;
    neon(ctx, function (c) {
      c.beginPath(); c.moveTo(ax, yearY); c.lineTo(elbowX, yearY); c.lineTo(elbowX, rowY); c.lineTo(branchX, rowY);
    }, col, 6);
    // искра бегущая вдоль ветки
    var sp = (p * 1.8) % 1;
    var sx, sy;
    if (sp < 0.5) { sx = C.lerp(ax, elbowX, sp / 0.5); sy = C.lerp(yearY, rowY, sp / 0.5); }
    else { sx = C.lerp(elbowX, branchX, (sp - 0.5) / 0.5); sy = rowY; }
    halo(ctx, sx, sy, 22, 'rgba(255,255,255,0.9)', Math.max(0, 1 - sp));
    // год
    ctx.font = '700 48px GamesSans'; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(207,232,255,0.85)';
    ctx.fillText(String(entry.year), x0 + 70, rowY);
    // плашка балла
    scorePlaque(ctx, x0 + 170, rowY, entry.score, entry.score >= 99 ? 1.08 : 0.92);
    // название — fit 56-64px, 1-2 строки
    var tx = x0 + 260, maxW = W - tx - 60;
    ctx.textAlign = 'left';
    var fsz = C.fitFontSize(ctx, entry.title, maxW, '800 {S}px GamesSans', 60, 40);
    ctx.font = '800 ' + fsz + 'px GamesSans';
    ctx.fillStyle = (pulse ? GOLD : PAPER);
    ctx.fillText(entry.title, tx, rowY - 14);
    platformDot(ctx, tx, rowY + 28, entry.pk, entry.plat, 12);
    ctx.restore();
  }

  // ---- 1. СЧЁТЧИК "33" + заголовок + плашка 96+ ----
  function kIntro(ctx, s, lt, p) {
    title(ctx, 'ЛУЧШИЕ ИГРЫ', 560, 78, Math.min(1, lt / 0.5));
    var e = C.easeOutCubic(Math.min(1, lt / 2.2));
    var n = Math.round(C.lerp(0, s.data.target, e));
    halo(ctx, W / 2, 940, 420, 'rgba(255,79,216,0.45)');
    ctx.save();
    ctx.font = '900 320px GamesSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(String(n), W / 2 + 5, 946);
    var g = ctx.createLinearGradient(W / 2 - 160, 790, W / 2 + 160, 1090);
    g.addColorStop(0, PINK); g.addColorStop(1, CYAN);
    ctx.fillStyle = g; ctx.fillText(String(n), W / 2, 940);
    ctx.restore();
    var a2 = Math.min(1, Math.max(0, (lt - 0.5) / 0.5));
    ctx.save(); ctx.globalAlpha = a2;
    ctx.font = '700 46px GamesSans'; ctx.textAlign = 'center'; ctx.fillStyle = 'rgba(255,255,255,0.85)';
    ctx.fillText(s.data.label, W / 2, 1210);
    ctx.restore();
    var a3 = Math.min(1, Math.max(0, (lt - 1.4) / 0.5));
    if (a3 > 0) {
      ctx.save(); ctx.globalAlpha = a3; ctx.translate(W / 2, 1360);
      var pop = C.backOut(a3);
      ctx.scale(pop, pop);
      scorePlaque(ctx, 0, 0, 96, 1.6);
      ctx.restore();
    }
    title(ctx, 'ЗА ТРИДЦАТЬ ЛЕТ', 1500, 46, Math.min(1, Math.max(0, (lt - 1.9) / 0.4)));
  }

  // ---- 2. КАРТОЧКА «ДВЕ ДЕВЯТКИ» ----
  function kTwoNines(ctx, s, lt, p) {
    var e1 = C.backOut(Math.min(1, lt / 0.5));
    var e2 = C.backOut(Math.min(1, Math.max(0, (lt - 0.35) / 0.5)));
    ctx.save(); ctx.translate(W / 2 - 230, 780); ctx.scale(e1, e1); scorePlaque(ctx, 0, 0, 99, 2.0); ctx.restore();
    ctx.save(); ctx.translate(W / 2 + 230, 780); ctx.scale(e2, e2); scorePlaque(ctx, 0, 0, 99, 2.0); ctx.restore();
    var a = Math.min(1, Math.max(0, (lt - 0.7) / 0.3));
    ctx.save(); ctx.globalAlpha = a;
    ctx.strokeStyle = CYAN; ctx.lineWidth = 6; ctx.setLineDash([4, 18]); ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(W / 2 - 150, 780); ctx.lineTo(W / 2 + 150, 780); ctx.stroke();
    ctx.restore();
    var e3 = C.easeOutCubic(Math.min(1, Math.max(0, (lt - 0.9) / 1.6)));
    var yrs = Math.round(C.lerp(0, s.data.gap, e3));
    ctx.save();
    ctx.font = '900 180px GamesSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(String(yrs), W / 2 + 4, 1174);
    var g = ctx.createLinearGradient(W / 2 - 120, 1080, W / 2 + 120, 1270);
    g.addColorStop(0, PINK); g.addColorStop(1, CYAN);
    ctx.fillStyle = g; ctx.fillText(String(yrs), W / 2, 1170);
    ctx.restore();
    title(ctx, 'ЛЕТ МЕЖДУ НИМИ', 1370, 56, Math.min(1, Math.max(0, (lt - 1) / 0.4)));
  }

  // ---- 3/4/5/6/7/8/11/12. СЦЕНА С ОСЬЮ ЛЕТ И СТРОКАМИ ИГР ----
  function kGamesScene(ctx, s, lt, p) {
    var d = s.data, AY0 = 420, AY1 = 1420;
    var ax = drawAxis(ctx, d.yTop, d.yBot, AY0, AY1, d.echo || null);
    axisPulse(ctx, ax, AY0, AY1, lt, CYAN);
    if (d.gap) {
      var gy0 = axisY(d.yTop, d.yBot, d.gap.from, AY0, AY1), gy1 = axisY(d.yTop, d.yBot, d.gap.to, AY0, AY1);
      ctx.save();
      ctx.strokeStyle = 'rgba(255,255,255,0.4)'; ctx.lineWidth = 5; ctx.setLineDash([3, 14]);
      ctx.beginPath(); ctx.moveTo(ax, gy0); ctx.lineTo(ax, gy1); ctx.stroke();
      ctx.restore();
      var midY = (gy0 + gy1) / 2;
      ctx.save();
      ctx.font = '800 38px GamesSans'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillStyle = PINK; ctx.shadowColor = PINK; ctx.shadowBlur = 12;
      ctx.fillText(d.gap.label, ax + 30, midY);
      ctx.restore();
    }
    var rows = d.rows, n = rows.length;
    var rowSpan = Math.min(800, AY1 - AY0 - 200);
    for (var i = 0; i < n; i++) {
      var stagDelay = d.stagger ? i * 0.42 : (d.spaced ? i * 0.9 : (d.gap ? 1.2 : 0));
      var rp = C.smooth01(stagDelay, stagDelay + 0.5, lt);
      var yearY = axisY(d.yTop, d.yBot, rows[i].year, AY0, AY1);
      var rowY = n > 1 ? (AY0 + 130 + i * (rowSpan / Math.max(1, n - 1))) : (AY0 + AY1) / 2 + 40;
      gameRow(ctx, ax, yearY, rowY, rows[i], rp, rows[i].score >= 99);
    }
    if (d.fall) title(ctx, 'ВТОРАЯ — ПОЗЖЕ НА 28 ЛЕТ', 330, 42, Math.min(1, Math.max(0, (lt - 0.6) / 0.4)));
    if (d.echo && lt > 0.8) {
      var pulse = 0.5 + 0.5 * Math.sin(lt * 5);
      ctx.save(); ctx.globalAlpha = 0.5 + 0.4 * pulse;
      ctx.font = '700 30px GamesSans'; ctx.textAlign = 'right'; ctx.fillStyle = GOLD;
      ctx.fillText('СНОВА ' + d.echo, W - 50, 360);
      ctx.restore();
    }
  }

  // ---- 9. ДИАГРАММА ЭКСКЛЮЗИВОВ — ряды квадратиков ----
  function kExclusivesChart(ctx, s, lt, p) {
    title(ctx, 'КТО ХОЗЯИН СПИСКА', 300, 58, Math.min(1, lt / 0.4));
    var bars = s.data.bars, rowH = 190, y0 = 460;
    var maxV = 12, cell = 46, gap = 10;
    for (var i = 0; i < bars.length; i++) {
      var b = bars[i], y = y0 + i * rowH;
      var rowDelay = i * 0.6;
      var rp = C.smooth01(rowDelay, rowDelay + 0.5, lt);
      if (rp <= 0) continue;
      ctx.save();
      ctx.font = '800 40px GamesSans'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillStyle = PK[b.pk] || PK.MUL; ctx.fillText(b.name, 70, y);
      ctx.restore();
      var filled = Math.floor(C.clamp((lt - rowDelay - 0.15) / 0.11, 0, b.value));
      for (var k = 0; k < b.value; k++) {
        var cx = 70 + k * (cell + gap), cy = y + 60;
        var on = k < filled;
        ctx.save();
        if (on) { ctx.shadowColor = PK[b.pk] || PK.MUL; ctx.shadowBlur = 14; ctx.fillStyle = PK[b.pk] || PK.MUL; }
        else { ctx.fillStyle = 'rgba(255,255,255,0.08)'; }
        C.roundRect(ctx, cx, cy - cell / 2, cell, cell, 8); ctx.fill();
        ctx.restore();
      }
      ctx.save();
      ctx.font = '900 54px GamesSans'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillStyle = PAPER;
      ctx.fillText(String(filled), 70 + b.value * (cell + gap) + 20, y + 60);
      ctx.restore();
    }
  }

  // ---- 10. СЧЁТ СЕРИЙ: «ЗЕЛЬДА ×5» / «GTA ×4» ----
  function kSeriesCount(ctx, s, lt, p) {
    title(ctx, 'СЧЁТ СЕРИЙ', 300, 58, Math.min(1, lt / 0.4));
    var series = s.data.series, y = 520;
    for (var si = 0; si < series.length; si++) {
      var ser = series[si], delay = si * 1.8;
      ctx.save();
      ctx.font = '900 70px GamesSans'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillStyle = PK[ser.pk] || PK.MUL; ctx.shadowColor = PK[ser.pk] || PK.MUL; ctx.shadowBlur = 10;
      ctx.fillText(ser.name, 70, y);
      ctx.shadowBlur = 0;
      ctx.restore();
      for (var k = 0; k < ser.count; k++) {
        var tDelay = delay + k * 0.28;
        var e = C.backOut(C.smooth01(tDelay, tDelay + 0.3, lt));
        if (e <= 0) continue;
        var cx = 420 + k * 120, cy = y;
        ctx.save(); ctx.translate(cx, cy); ctx.scale(e, e);
        halo(ctx, 0, 0, 60, PK[ser.pk] || PK.MUL, 0.5);
        ctx.fillStyle = PK[ser.pk] || PK.MUL;
        C.roundRect(ctx, -44, -44, 88, 88, 14); ctx.fill();
        ctx.fillStyle = INK; ctx.font = '900 46px GamesSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText('×' + (k + 1), 0, 2);
        ctx.restore();
      }
      y += 280;
    }
  }

  // ---- 13. «99 — потолок»: плашки сжимаются в столбик, пустая «100?» мигает сверху ----
  function kCeiling99(ctx, s, lt, p) {
    var e = C.easeOutCubic(Math.min(1, lt / 0.6));
    for (var i = 0; i < 4; i++) {
      var y = C.lerp(1700 - i * 180, 1120 + i * 100, e);
      ctx.save(); ctx.globalAlpha = 0.9 - i * 0.12;
      scorePlaque(ctx, W / 2, y, 99, 1 - i * 0.12);
      ctx.restore();
    }
    var blink = 0.4 + 0.6 * Math.max(0, Math.sin(lt * 7));
    ctx.save(); ctx.globalAlpha = blink;
    ctx.strokeStyle = CYAN; ctx.lineWidth = 6; ctx.setLineDash([10, 10]);
    C.roundRect(ctx, W / 2 - 150, 560, 300, 220, 14); ctx.stroke();
    ctx.font = '900 130px GamesSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = CYAN; ctx.fillText('100?', W / 2, 672);
    ctx.restore();
    title(ctx, 'ДЕВЯНОСТО ДЕВЯТЬ — ПОТОЛОК', 330, 46, Math.min(1, lt / 0.4));
  }

  // ---- 14. ФИНАЛ: «ПОДПИШИСЬ» неоновая кнопка ----
  function kSubscribe(ctx, s, lt, p) {
    var e = C.backOut(Math.min(1, lt / 0.5));
    ctx.save(); ctx.translate(W / 2, 980); ctx.scale(e, e);
    halo(ctx, 0, 0, 420, 'rgba(255,79,216,0.5)');
    neon(ctx, function (c) { C.roundRect(c, -300, -110, 600, 220, 36); }, PINK, 9);
    ctx.font = '900 76px GamesSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = PAPER; ctx.fillText('ПОДПИШИСЬ', 0, 4);
    ctx.restore();
    title(ctx, 'УЗНАЕМ ПЕРВЫМИ', 1300, 50, Math.min(1, Math.max(0, (lt - 0.3) / 0.4)));
  }

  var KIND = {
    intro: kIntro, twoNines: kTwoNines, gamesScene: kGamesScene,
    exclusivesChart: kExclusivesChart, seriesCount: kSeriesCount,
    ceiling99: kCeiling99, subscribe: kSubscribe
  };

  window.drawVariant = function (ctx, t) {
    bg(ctx, t);
    var hit = C.shotAt(t);
    var fn = KIND[hit.shot.kind];
    if (fn) fn(ctx, hit.shot, hit.localT, hit.p);
    C.drawCaption(ctx, C.captionAt(t), CYAN);
  };
})();
