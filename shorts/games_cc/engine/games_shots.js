// Стиль «НЕОН-ХРОНИКА» — «33 игры на 96+» (ШОРТС, движок cinecode). v2: точная геометрия
// по правкам координатора (строки игр — фиксированные px, список растёт и выталкивает
// предыдущие строки вверх, ассерт на наложение строк).
(function () {
  'use strict';
  var C = window.CC, W = C.W, H = C.H;

  var PINK = '#FF4FD8', CYAN = '#37B6FF', GOLD = '#F2C14E', INK = '#0A0714', PAPER = '#FFFFFF', GREY = '#8A8FA8';
  var PK = { NIN: '#E8463C', PS: '#2F6BFF', PC: '#B36CFF', SEG: '#FF9F1C', XBX: '#35D07F', MUL: '#8A8FA8' };

  // ---- геометрия строки игры (брифу координатора, точные px) ----
  var AXIS_X = 30;
  var ZONE_TOP = 330, ZONE_BOTTOM = 1230;
  var ROW_STEP = 180;
  var ROW_YEAR_RIGHT = 190; // год пишется справа налево так, чтобы не задевать плашку (она начинается с x=200)
  var PLAQUE_X = 200, PLAQUE_W = 150, PLAQUE_H = 110, PLAQUE_DIGIT = 80, PLAQUE_CX = PLAQUE_X + PLAQUE_W / 2;
  var TITLE_X = 380, TITLE_WRAP = 640;
  var BOTTOM_SLOT_Y = 1050; // слот самой новой строки (под 4 строки список центрирован в зоне)

  // ---- фон: живой всегда — два размытых неоновых пятна дрейфуют + звёздная пыль + световой проход ----
  function blob(ctx, cx, cy, r, rgb, alpha) {
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    var g = ctx.createRadialGradient(cx, cy, 0, cx, cy, r);
    g.addColorStop(0, 'rgba(' + rgb + ',' + alpha + ')'); g.addColorStop(1, 'rgba(' + rgb + ',0)');
    ctx.fillStyle = g; ctx.fillRect(cx - r, cy - r, r * 2, r * 2);
    ctx.restore();
  }

  function bg(ctx, t) {
    var g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, '#07071A'); g.addColorStop(0.5, '#120B2C'); g.addColorStop(1, '#1A1038');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    var b1x = W * 0.28 + Math.sin(t * 0.06) * 70, b1y = H * 0.22 + Math.cos(t * 0.05) * 60;
    blob(ctx, b1x, b1y, 500, '255,79,216', 0.25);
    var b2x = W * 0.72 + Math.sin(t * 0.05 + 2) * 70, b2y = H * 0.74 + Math.cos(t * 0.06 + 1) * 60;
    blob(ctx, b2x, b2y, 500, '55,182,255', 0.25);
    C.floatingParticles(ctx, t, 36, '#CFE8FF');
    C.lightSweep(ctx, t, 'rgba(255,214,110,0.08)', 6.5);
    // вертикальное свечение у оси лет, ширина 200
    var ag = ctx.createLinearGradient(AXIS_X - 100, 0, AXIS_X + 100, 0);
    ag.addColorStop(0, 'rgba(55,182,255,0)'); ag.addColorStop(0.5, 'rgba(55,182,255,0.10)'); ag.addColorStop(1, 'rgba(55,182,255,0)');
    ctx.fillStyle = ag; ctx.fillRect(AXIS_X - 100, 0, 200, H);
    var v = ctx.createRadialGradient(W / 2, H * 0.42, H * 0.12, W / 2, H * 0.42, H * 0.86);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.5)');
    ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  }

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

  // Плашка балла: размер и размер цифры — явные параметры (брифу).
  function scorePlaque(ctx, cx, cy, score, w, h, digitPx) {
    var big = score >= 99;
    if (big) halo(ctx, cx, cy, Math.max(w, h) * 1.5, 'rgba(242,193,78,0.55)');
    ctx.save(); ctx.translate(cx, cy);
    ctx.shadowColor = 'rgba(242,193,78,0.8)'; ctx.shadowBlur = big ? 26 : 14;
    var g = ctx.createLinearGradient(0, -h / 2, 0, h / 2);
    g.addColorStop(0, '#FFE28A'); g.addColorStop(1, GOLD);
    ctx.fillStyle = g;
    C.roundRect(ctx, -w / 2, -h / 2, w, h, 10); ctx.fill();
    ctx.shadowBlur = 0;
    ctx.fillStyle = INK; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = '900 ' + digitPx + 'px GamesSans';
    ctx.fillText(String(score), 1, 3);
    ctx.restore();
  }

  function platformDot(ctx, cx, cy, pk, label, size, labelPx) {
    ctx.save();
    ctx.fillStyle = PK[pk] || PK.MUL; ctx.shadowColor = PK[pk] || PK.MUL; ctx.shadowBlur = size * 1.3;
    ctx.beginPath(); ctx.arc(cx, cy, size, 0, 7); ctx.fill();
    ctx.shadowBlur = 0;
    ctx.font = '700 ' + labelPx + 'px GamesSans'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(255,255,255,0.8)';
    ctx.fillText((label || '').toUpperCase(), cx + size + 14, cy + 1);
    ctx.restore();
  }

  function axisY(yTop, yBot, year, y0, y1) {
    var p = (year - yTop) / Math.max(0.001, (yBot - yTop));
    return C.lerp(y0, y1, p);
  }

  // Бегущий отблеск вдоль оси лет, период 2.4с — ось «реально едет».
  function axisPulse(ctx, y0, y1, t, color) {
    var period = 2.4, ph = (t % period) / period;
    var y = C.lerp(y0 - 20, y1 + 20, ph);
    halo(ctx, AXIS_X, y, 46, color, 0.85 * (1 - Math.pow(Math.abs(ph - 0.5) * 2, 2)));
  }

  // Строка игры: влетает слева с отскоком; ПОЗИЦИЯ = фиксированный слот (y считает вызывающий код,
  // список растёт снизу и выталкивает предыдущие строки вверх). Ветка-уголок от метки года на оси к строке.
  function gameRow(ctx, yearY, rowY, entry, flyE, alpha, pulse) {
    if (alpha <= 0.002) return;
    ctx.save(); ctx.globalAlpha = alpha;
    var xOff = C.lerp(-340, 0, flyE);
    ctx.translate(xOff, 0);
    var col = PK[entry.pk] || PK.MUL;
    var elbowX = 70, runY = rowY - 58; // горизонтальный пролёт НАД годом, чтобы не пересекать цифры
    neon(ctx, function (c) {
      c.beginPath(); c.moveTo(AXIS_X, yearY); c.lineTo(elbowX, yearY); c.lineTo(elbowX, runY); c.lineTo(PLAQUE_X - 6, runY); c.lineTo(PLAQUE_X - 6, rowY - PLAQUE_H / 2);
    }, col, 6);
    var sp = (flyE * 1.6) % 1;
    var sx, sy;
    if (sp < 0.4) { sx = C.lerp(AXIS_X, elbowX, sp / 0.4); sy = C.lerp(yearY, runY, sp / 0.4); }
    else if (sp < 0.8) { sx = C.lerp(elbowX, PLAQUE_X - 6, (sp - 0.4) / 0.4); sy = runY; }
    else { sx = PLAQUE_X - 6; sy = C.lerp(runY, rowY - PLAQUE_H / 2, (sp - 0.8) / 0.2); }
    halo(ctx, sx, sy, 20, 'rgba(255,255,255,0.9)', Math.max(0, 1 - sp));

    // год — 64px серым, у x=60..190 (правый край, чтобы не задевать плашку с x=200)
    ctx.font = '700 64px GamesSans'; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    ctx.fillStyle = GREY;
    ctx.fillText(String(entry.year), ROW_YEAR_RIGHT, rowY);

    // плашка балла — 150x110, цифра 80px
    scorePlaque(ctx, PLAQUE_CX, rowY, entry.score, PLAQUE_W, PLAQUE_H, PLAQUE_DIGIT);

    // название — 64px Montserrat Bold, перенос на 2 строки при ширине > 640px (measureText).
    // Вертикальная раскладка подобрана так, чтобы 2-строчный заголовок + точка платформы не
    // задевали соседние строки списка (шаг между строками 180px — бюджет тесный).
    ctx.font = '700 64px GamesSans';
    var lines = C.wrapLines(ctx, entry.title, TITLE_WRAP);
    if (lines.length > 2) lines = lines.slice(0, 2);
    ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic'; ctx.fillStyle = pulse ? GOLD : PAPER;
    var platY;
    if (lines.length > 1) {
      ctx.fillText(lines[0], TITLE_X, rowY - 26);
      ctx.fillText(lines[1], TITLE_X, rowY + 34);
      platY = rowY + 70;
    } else {
      ctx.fillText(lines[0], TITLE_X, rowY + 6);
      platY = rowY + 58;
    }
    platformDot(ctx, TITLE_X, platY, entry.pk, entry.plat, 24, 40);
    ctx.restore();
  }

  // Общий построитель сцены со списком строк: новая строка занимает нижний слот BOTTOM_SLOT_Y и
  // выталкивает предыдущие вверх на ROW_STEP (камера как бы едет по списку).
  function kGamesScene(ctx, s, lt, p) {
    var d = s.data;
    neon(ctx, function (c) { c.beginPath(); c.moveTo(AXIS_X, ZONE_TOP - 60); c.lineTo(AXIS_X, ZONE_BOTTOM + 60); }, CYAN, 6);
    axisPulse(ctx, ZONE_TOP - 60, ZONE_BOTTOM + 60, lt, CYAN);

    if (d.gap) {
      var gy0 = axisY(d.yTop, d.yBot, d.gap.from, ZONE_TOP, ZONE_BOTTOM), gy1 = axisY(d.yTop, d.yBot, d.gap.to, ZONE_TOP, ZONE_BOTTOM);
      ctx.save();
      ctx.strokeStyle = GOLD; ctx.lineWidth = 5; ctx.setLineDash([4, 16]); ctx.globalAlpha = 0.85;
      ctx.beginPath(); ctx.moveTo(AXIS_X, gy0); ctx.lineTo(AXIS_X, gy1); ctx.stroke();
      ctx.restore();
      title(ctx, d.gap.label, (gy0 + gy1) / 2 + 30, 90, 1);
    }

    var rows = d.rows, n = rows.length;
    var entry = [];
    for (var i = 0; i < n; i++) {
      var stagDelay = d.stagger ? i * 0.42 : (d.spaced ? i * 0.9 : (d.gap ? 1.2 : 0));
      entry.push(C.smooth01(stagDelay, stagDelay + 0.5, lt));
    }
    // y_i = BOTTOM_SLOT_Y - step * (сумма прогресса всех более поздних строк) — список выталкивается вверх
    var rowY = [];
    for (i = 0; i < n; i++) {
      var push = 0;
      for (var j = i + 1; j < n; j++) push += entry[j];
      rowY.push(BOTTOM_SLOT_Y - ROW_STEP * push);
    }
    // ассерт: две ОСЕВШИЕ (полностью влетевшие) строки не совпадают по y — ловит баг раскладки,
    // а не естественную близость во время анимации выталкивания.
    for (i = 0; i < n; i++) {
      for (j = i + 1; j < n; j++) {
        if (entry[i] >= 0.999 && entry[j] >= 0.999 && Math.abs(rowY[i] - rowY[j]) < 20) {
          throw new Error('ROW_OVERLAP: строки ' + i + ' и ' + j + ' на одном y (' + rowY[i] + ' / ' + rowY[j] + ')');
        }
      }
    }
    for (i = 0; i < n; i++) {
      var yearY = axisY(d.yTop, d.yBot, rows[i].year, ZONE_TOP, ZONE_BOTTOM);
      var flyE = C.backOut(entry[i]);
      gameRow(ctx, yearY, rowY[i], rows[i], flyE, Math.min(1, entry[i] / 0.3), rows[i].score >= 99);
    }
  }

  // ---- 1. СЧЁТЧИК "33" ----
  function kIntro(ctx, s, lt, p) {
    title(ctx, 'ЛУЧШИЕ ИГРЫ', 260, 110, Math.min(1, lt / 0.5));
    var e = C.easeOutCubic(Math.min(1, lt / 2.2));
    var n = Math.round(C.lerp(0, s.data.target, e));
    halo(ctx, W / 2, 760, 460, 'rgba(255,79,216,0.45)');
    ctx.save();
    ctx.font = '900 480px GamesSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(String(n), W / 2 + 6, 768);
    var g = ctx.createLinearGradient(W / 2 - 240, 560, W / 2 + 240, 960);
    g.addColorStop(0, PINK); g.addColorStop(1, CYAN);
    ctx.fillStyle = g; ctx.fillText(String(n), W / 2, 760);
    ctx.restore();
    var a2 = Math.min(1, Math.max(0, (lt - 0.6) / 0.5));
    ctx.save(); ctx.globalAlpha = a2;
    ctx.font = '700 72px GamesSans'; ctx.textAlign = 'center'; ctx.fillStyle = 'rgba(255,255,255,0.9)';
    ctx.fillText(s.data.label, W / 2, 1080);
    ctx.restore();
  }

  // ---- 2. КАРТОЧКА «ДВЕ ДЕВЯТКИ» ----
  function kTwoNines(ctx, s, lt, p) {
    // x=120 и x=600 — левые края плашек 360px (брифу); центры — +180
    var c1x = 120 + 180, c2x = 600 + 180;
    var e1 = C.backOut(Math.min(1, lt / 0.5));
    var e2 = C.backOut(Math.min(1, Math.max(0, (lt - 0.35) / 0.5)));
    ctx.save(); ctx.translate(c1x, 640); ctx.scale(e1, e1); scorePlaque(ctx, 0, 0, 99, 360, 260, 200); ctx.restore();
    ctx.save(); ctx.translate(c2x, 640); ctx.scale(e2, e2); scorePlaque(ctx, 0, 0, 99, 360, 260, 200); ctx.restore();
    var la = Math.min(1, Math.max(0, (lt - 0.6) / 0.3));
    ctx.save(); ctx.globalAlpha = la;
    ctx.font = '700 56px GamesSans'; ctx.textAlign = 'center'; ctx.fillStyle = 'rgba(255,255,255,0.85)';
    ctx.fillText('1998 · ЗЕЛЬДА', c1x, 820);
    ctx.fillText('2026 · GTA VI', c2x, 820);
    ctx.restore();
    var a = Math.min(1, Math.max(0, (lt - 0.7) / 0.3));
    ctx.save(); ctx.globalAlpha = a;
    ctx.strokeStyle = CYAN; ctx.lineWidth = 6; ctx.setLineDash([4, 18]); ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(c1x + 180, 640); ctx.lineTo(c2x - 180, 640); ctx.stroke();
    ctx.restore();
    var e3 = C.easeOutCubic(Math.min(1, Math.max(0, (lt - 0.9) / 1.6)));
    var yrs = Math.round(C.lerp(0, s.data.gap, e3));
    ctx.save();
    ctx.font = '900 220px GamesSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = INK; ctx.fillText(String(yrs), W / 2 + 5, 1004);
    var g = ctx.createLinearGradient(W / 2 - 140, 890, W / 2 + 140, 1110);
    g.addColorStop(0, PINK); g.addColorStop(1, CYAN);
    ctx.fillStyle = g; ctx.fillText(String(yrs), W / 2, 1000);
    ctx.restore();
    title(ctx, 'ЛЕТ МЕЖДУ НИМИ', 1200, 56, Math.min(1, Math.max(0, (lt - 1) / 0.4)));
  }

  // ---- 9. ДИАГРАММА ЭКСКЛЮЗИВОВ ----
  function kExclusivesChart(ctx, s, lt, p) {
    title(ctx, 'КТО ХОЗЯИН СПИСКА', 300, 90, Math.min(1, lt / 0.4));
    var bars = s.data.bars, y0 = 480, rowStep = 170, cell = 60, gap = 12, labelX = 70, labelW = 300;
    var squaresX = labelX + labelW;
    for (var i = 0; i < bars.length; i++) {
      var b = bars[i], y = y0 + i * rowStep;
      var rowDelay = i * 0.6;
      var rp = C.smooth01(rowDelay, rowDelay + 0.5, lt);
      if (rp <= 0) continue;
      ctx.save();
      ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      C.fitFontSize(ctx, b.name, labelW - 16, '800 {S}px GamesSans', 48, 26);
      ctx.fillStyle = PK[b.pk] || PK.MUL; ctx.fillText(b.name, labelX, y);
      ctx.restore();
      var filled = Math.floor(C.clamp((lt - rowDelay - 0.15) / 0.11, 0, b.value));
      for (var k = 0; k < b.value; k++) {
        var cx = squaresX + k * (cell + gap), cy = y;
        var on = k < filled;
        ctx.save();
        if (on) { ctx.shadowColor = PK[b.pk] || PK.MUL; ctx.shadowBlur = 14; ctx.fillStyle = PK[b.pk] || PK.MUL; }
        else { ctx.fillStyle = 'rgba(255,255,255,0.08)'; }
        C.roundRect(ctx, cx, cy - cell / 2, cell, cell, 8); ctx.fill();
        ctx.restore();
      }
      ctx.save();
      ctx.font = '900 120px GamesSans'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillStyle = PAPER;
      ctx.fillText(String(filled), squaresX + b.value * (cell + gap) + 24, y);
      ctx.restore();
    }
  }

  // ---- 10. СЧЁТ СЕРИЙ: «ЗЕЛЬДА × 5» / «GTA × 4» ----
  function kSeriesCount(ctx, s, lt, p) {
    var series = s.data.series;
    var titleY = [560, 1040], chipY = [710, 1150];
    for (var si = 0; si < series.length; si++) {
      var ser = series[si], delay = si * 1.8;
      var ta = Math.min(1, Math.max(0, (lt - delay) / 0.4));
      ctx.save(); ctx.globalAlpha = ta;
      ctx.font = '900 120px GamesSans'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillStyle = PK[ser.pk] || PK.MUL; ctx.shadowColor = PK[ser.pk] || PK.MUL; ctx.shadowBlur = 12;
      ctx.fillText(ser.name + ' × ' + ser.count, 65, titleY[si]);
      ctx.restore();
      for (var k = 0; k < ser.count; k++) {
        var tDelay = delay + 0.3 + k * 0.22;
        var e = C.backOut(C.smooth01(tDelay, tDelay + 0.3, lt));
        if (e <= 0) continue;
        var cx = 65 + 80 + k * 190, cy = chipY[si];
        ctx.save(); ctx.translate(cx, cy); ctx.scale(e, e);
        halo(ctx, 0, 0, 90, PK[ser.pk] || PK.MUL, 0.45);
        ctx.fillStyle = PK[ser.pk] || PK.MUL;
        C.roundRect(ctx, -80, -60, 160, 120, 16); ctx.fill();
        ctx.restore();
      }
    }
  }

  // ---- 13. «99 — потолок»: «100?» пустая мигает, под ней столбик 99/98/97 ----
  function kCeiling99(ctx, s, lt, p) {
    title(ctx, 'ДЕВЯНОСТО ДЕВЯТЬ — ПОТОЛОК', 220, 56, Math.min(1, lt / 0.4));
    var blink = 0.4 + 0.6 * Math.max(0, Math.sin(lt * 7));
    ctx.save(); ctx.globalAlpha = blink;
    ctx.strokeStyle = CYAN; ctx.lineWidth = 6; ctx.setLineDash([10, 10]);
    C.roundRect(ctx, W / 2 - 210, 600 - 150, 420, 300, 18); ctx.stroke();
    ctx.font = '900 150px GamesSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = CYAN; ctx.fillText('100?', W / 2, 600 + 10);
    ctx.restore();
    var scores = [99, 98, 97];
    var e = C.easeOutCubic(Math.min(1, lt / 0.6));
    for (var i = 0; i < scores.length; i++) {
      var y = C.lerp(1700 - i * 170, 850 + i * 150, e);
      ctx.save(); ctx.globalAlpha = 0.95 - i * 0.1;
      scorePlaque(ctx, W / 2, y, scores[i], 170 - i * 14, 120 - i * 10, 68 - i * 6);
      ctx.restore();
    }
  }

  // ---- 14. ФИНАЛ: «ПОДПИШИСЬ» неоновая кнопка ----
  function kSubscribe(ctx, s, lt, p) {
    title(ctx, 'УЗНАЕМ ПЕРВЫМИ', 1180, 54, Math.min(1, lt / 0.4));
    var e = C.backOut(Math.min(1, lt / 0.5));
    ctx.save(); ctx.translate(W / 2, 1400); ctx.scale(e, e);
    halo(ctx, 0, 0, 480, 'rgba(255,79,216,0.5)');
    neon(ctx, function (c) { C.roundRect(c, -350, -80, 700, 160, 36); }, PINK, 9);
    ctx.font = '900 80px GamesSans'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = PAPER; ctx.fillText('ПОДПИШИСЬ', 0, 4);
    ctx.restore();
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
