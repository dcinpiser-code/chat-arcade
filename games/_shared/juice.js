/**
 * Shared X-23 20-Principle Game-Juice & Mechanics Runtime for Chat Arcade.
 * Exposes window.CA_JUICE: ComboMeter, JuiceFX, TimingWindow, SurpriseDeck,
 * GhostRecord, DraftPicker, and SoClose / InstantRetry.
 */
(function () {
  function createComboMeter(opts) {
    const decaySec = (opts && opts.decaySec) || 3.0;
    const maxMult = (opts && opts.maxMult) || 5;
    let streak = 0;
    let mult = 1;
    let timer = 0;
    let lastKey = '';

    return {
      hit: function (varietyKey) {
        const isRepeat = varietyKey && varietyKey === lastKey;
        lastKey = varietyKey || '';
        streak += 1;
        mult = Math.min(maxMult, 1 + Math.floor(streak / 3));
        // Principle #3: prevent single-move infinite combo cheese
        timer = isRepeat ? Math.min(decaySec, timer + decaySec * 0.35) : decaySec;
        return { streak: streak, mult: mult, pct: Math.round((timer / decaySec) * 100) };
      },
      step: function (dt) {
        if (timer > 0) {
          timer = Math.max(0, timer - dt);
          if (timer === 0) {
            streak = 0;
            mult = 1;
            lastKey = '';
          }
        }
        return { streak: streak, mult: mult, pct: Math.round((timer / decaySec) * 100) };
      },
      get: function () {
        return { streak: streak, mult: mult, pct: Math.round((timer / decaySec) * 100) };
      },
      reset: function () {
        streak = 0; mult = 1; timer = 0; lastKey = '';
      },
    };
  }

  function createJuiceFX() {
    let shakePower = 0;
    let hitstopUntil = 0;
    const particles = [];
    const floats = [];
    const rings = [];

    return {
      shake: function (power) {
        shakePower = Math.min(18, Math.max(shakePower, power || 6));
      },
      hitstop: function (ms) {
        hitstopUntil = Math.max(hitstopUntil, performance.now() + (ms || 45));
      },
      isFrozen: function () {
        return performance.now() < hitstopUntil;
      },
      floatText: function (x, y, text, color, scale) {
        if (floats.length > 36) floats.shift();
        floats.push({
          x: x, y: y, text: String(text), color: color || '#fde68a',
          scale: scale || 1, life: 1.0, vy: -44,
        });
      },
      ring: function (x, y, color, maxR) {
        if (rings.length > 24) rings.shift();
        rings.push({ x: x, y: y, color: color || '#9be4ff', r: 8, maxR: maxR || 54, life: 1.0 });
      },
      burst: function (x, y, count, colors) {
        const cols = colors || ['#fde68a', '#5cc8ff', '#f472b6'];
        for (let i = 0; i < (count || 12); i++) {
          if (particles.length > 180) particles.shift();
          const a = Math.random() * Math.PI * 2;
          const sp = 55 + Math.random() * 140;
          particles.push({
            x: x, y: y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 20,
            life: 0.7 + Math.random() * 0.4, maxLife: 1.1,
            size: 2.5 + Math.random() * 3, color: cols[i % cols.length],
          });
        }
      },
      applyShake: function (ctx, dt) {
        if (shakePower > 0.2) {
          const sx = (Math.random() - 0.5) * shakePower * 2;
          const sy = (Math.random() - 0.5) * shakePower * 2;
          ctx.translate(sx, sy);
          shakePower *= Math.pow(0.04, dt || 0.016);
        } else {
          shakePower = 0;
        }
      },
      draw: function (ctx, dt) {
        for (let i = rings.length - 1; i >= 0; i--) {
          const rg = rings[i];
          rg.life -= dt * 2.5;
          if (rg.life <= 0) { rings.splice(i, 1); continue; }
          ctx.save();
          ctx.globalAlpha = rg.life;
          ctx.strokeStyle = rg.color;
          ctx.lineWidth = 2.5;
          ctx.beginPath();
          ctx.arc(rg.x, rg.y, rg.r + (1 - rg.life) * rg.maxR, 0, Math.PI * 2);
          ctx.stroke();
          ctx.restore();
        }
        for (let i = particles.length - 1; i >= 0; i--) {
          const p = particles[i];
          p.life -= dt;
          if (p.life <= 0) { particles.splice(i, 1); continue; }
          p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 180 * dt;
          ctx.save();
          ctx.globalAlpha = Math.max(0, p.life / p.maxLife);
          ctx.fillStyle = p.color;
          ctx.beginPath(); ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2); ctx.fill();
          ctx.restore();
        }
        for (let i = floats.length - 1; i >= 0; i--) {
          const f = floats[i];
          f.life -= dt * 1.15;
          if (f.life <= 0) { floats.splice(i, 1); continue; }
          f.y += f.vy * dt;
          ctx.save();
          ctx.globalAlpha = Math.min(1, f.life * 1.5);
          ctx.font = '900 ' + Math.round(14 * f.scale) + 'px "HarmonyOS Sans SC", "Microsoft YaHei", sans-serif';
          ctx.textAlign = 'center';
          ctx.strokeStyle = 'rgba(0,0,0,0.65)';
          ctx.lineWidth = 3;
          ctx.strokeText(f.text, f.x, f.y);
          ctx.fillStyle = f.color;
          ctx.fillText(f.text, f.x, f.y);
          ctx.restore();
        }
      },
    };
  }

  function createTimingWindow(opts) {
    const periodMs = (opts && opts.periodMs) || 2600;
    const perfectRatio = (opts && opts.perfectRatio) || 0.18;
    const goodRatio = (opts && opts.goodRatio) || 0.44;
    return {
      phase: function () {
        return (performance.now() % periodMs) / periodMs;
      },
      judge: function () {
        const p = (performance.now() % periodMs) / periodMs;
        const dist = Math.abs(p - 0.5) * 2;
        if (dist <= perfectRatio) return 'perfect';
        if (dist <= goodRatio) return 'good';
        return 'normal';
      },
    };
  }

  function createSurpriseDeck(opts) {
    const pityAt = (opts && opts.pityAt) || 15;
    const jackpotRate = (opts && opts.jackpotRate) || 0.06;
    let pullsSinceJackpot = 0;
    return {
      pull: function () {
        pullsSinceJackpot += 1;
        if (pullsSinceJackpot >= pityAt || Math.random() < jackpotRate) {
          pullsSinceJackpot = 0;
          return { tier: 'jackpot', mult: 5, suspenseMs: 1600 };
        }
        if (Math.random() < 0.25) {
          return { tier: 'rare', mult: 2, suspenseMs: 650 };
        }
        return { tier: 'small', mult: 1, suspenseMs: 0 };
      },
      pityLeft: function () {
        return Math.max(0, pityAt - pullsSinceJackpot);
      },
    };
  }

  function createGhostRecord(storageKey) {
    let bestScore = 0;
    let bestTimeMs = 0;
    try {
      const raw = JSON.parse(localStorage.getItem(storageKey) || '{}');
      if (typeof raw.bestScore === 'number') bestScore = raw.bestScore;
      if (typeof raw.bestTimeMs === 'number') bestTimeMs = raw.bestTimeMs;
    } catch (_) {}

    return {
      getBestScore: function () { return bestScore; },
      getBestTimeMs: function () { return bestTimeMs; },
      recordScore: function (score) {
        if (score > bestScore) {
          bestScore = score;
          try { localStorage.setItem(storageKey, JSON.stringify({ bestScore: bestScore, bestTimeMs: bestTimeMs })); } catch (_) {}
          return true;
        }
        return false;
      },
      recordTime: function (ms) {
        if (!bestTimeMs || ms < bestTimeMs) {
          bestTimeMs = ms;
          try { localStorage.setItem(storageKey, JSON.stringify({ bestScore: bestScore, bestTimeMs: bestTimeMs })); } catch (_) {}
          return true;
        }
        return false;
      },
    };
  }

  function renderSoClose(containerEl, opts) {
    if (!containerEl) return;
    const pct = Math.max(0, Math.min(100, Math.round(opts.pct || 0)));
    const bestPct = Math.max(pct, Math.min(100, Math.round(opts.bestPct || pct)));
    containerEl.innerHTML =
      '<div class="ca-soclose-overlay">' +
      '  <div class="ca-soclose-card">' +
      '    <div style="font-size:18px;font-weight:900;color:#fde68a;">' + (opts.title || '就差一点点！') + '</div>' +
      '    <div style="font-size:13px;color:#cbd5e1;margin-top:4px;">' + (opts.label || ('本轮进度 ' + pct + '% · 最佳 ' + bestPct + '%')) + '</div>' +
      '    <div class="ca-soclose-track">' +
      '      <div class="ca-soclose-fill" style="width:' + pct + '%;"></div>' +
      '      <div class="ca-soclose-best" style="left:' + bestPct + '%;" title="最佳纪录"></div>' +
      '    </div>' +
      '    <div style="font-size:12px;color:#9be4ff;margin-top:10px;">⚡ 极速重开中…</div>' +
      '  </div>' +
      '</div>';
    setTimeout(function () {
      containerEl.innerHTML = '';
      if (opts.onRetry) opts.onRetry();
    }, (opts.autoRetrySec || 2.8) * 1000);
  }

  function connectGameWS(handlers) {
    const h = handlers || {};
    const _FW = { '０':'0','１':'1','２':'2','３':'3','４':'4','５':'5','６':'6','７':'7','８':'8','９':'9','\u3000':' ' };
    function norm(s) { return String(s || '').replace(/[０-９\u3000]/g, function (c) { return _FW[c] || c; }).trim(); }
    let retryMs = 1500;
    function connect() {
      const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
      const ws = new WebSocket(proto + '//' + location.host + '/ws/game');
      ws.onopen = function () { retryMs = 1500; };
      ws.onclose = function () {
        setTimeout(connect, retryMs);
        retryMs = Math.min(5000, retryMs + 1000);
      };
      ws.onmessage = function (e) {
        try {
          const msg = JSON.parse(e.data);
          if (msg.type === 'welcome' || msg.type === 'theme') {
            if (window.CA_SFX) {
              window.CA_SFX.setConfig({
                sound_enabled: msg.sound_enabled !== false,
                sound_volume: typeof msg.sound_volume === 'number' ? msg.sound_volume : 0.6,
                quiet_mode: Boolean(msg.quiet_mode),
              });
            }
            if (typeof msg.panic_active === 'boolean') {
              document.body.classList.toggle('panic', msg.panic_active);
            }
            if (h.onConfig) h.onConfig(msg);
          } else if (msg.type === 'panic_clear') {
            document.body.classList.toggle('panic', Boolean(msg.panic_active));
            if (h.onPanic) h.onPanic(Boolean(msg.panic_active));
          } else if (msg.type === 'event' || msg.type === 'live_event') {
            const ev = msg.data;
            if (h.onEvent) h.onEvent(ev);
            if (ev && ev.type === 'danmaku' && h.onDanmaku) {
              const user = (ev.user && ev.user.display_name) || '观众';
              const txt = norm(ev.payload && ev.payload.text);
              if (txt) h.onDanmaku(user, txt, ev);
            }
          } else if (msg.type === 'game_cmd') {
            if (h.onCmd) h.onCmd(msg.game_id, msg.cmd, msg.payload);
          } else if (h.onRaw) {
            h.onRaw(msg);
          }
        } catch (_) {}
      };
    }
    connect();
  }

  window.CA_JUICE = {
    createComboMeter: createComboMeter,
    createJuiceFX: createJuiceFX,
    createTimingWindow: createTimingWindow,
    createSurpriseDeck: createSurpriseDeck,
    createGhostRecord: createGhostRecord,
    renderSoClose: renderSoClose,
    connectGameWS: connectGameWS,
  };
})();
