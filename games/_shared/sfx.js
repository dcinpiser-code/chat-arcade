/**
 * Shared acoustic AudioBuffer SFX engine for Chat Arcade.
 * Preloads physical-modeled WAVs from /games/_shared/audio/ with ±2% pitch humanization,
 * global sound_enabled/sound_volume/quiet_mode control, and anti-spam throttling.
 */
(function () {
  let ctx = null;
  let masterFilter = null;
  const buffers = Object.create(null);
  const loading = Object.create(null);
  const lastPlayed = Object.create(null);
  const cfg = { enabled: true, volume: 0.6, quiet: false };

  function getCtx() {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    if (!ctx || ctx.state === 'closed') {
      ctx = new AC();
      masterFilter = ctx.createBiquadFilter();
      masterFilter.type = 'lowpass';
      masterFilter.frequency.value = 3400;
      masterFilter.Q.value = 0.6;
      masterFilter.connect(ctx.destination);
    }
    if (ctx.state === 'suspended') {
      ctx.resume().catch(function () {});
    }
    return ctx;
  }

  function loadBuffer(name) {
    if (buffers[name] || loading[name]) return;
    const c = getCtx();
    if (!c) return;
    loading[name] = true;
    fetch('/games/_shared/audio/' + name + '.wav')
      .then(function (r) { return r.ok ? r.arrayBuffer() : null; })
      .then(function (ab) { return ab ? c.decodeAudioData(ab) : null; })
      .then(function (buf) { if (buf) buffers[name] = buf; })
      .catch(function () {});
  }

  function playBuf(name, gainScale, rateJitter) {
    const c = getCtx();
    if (!c || !masterFilter) return false;
    const buf = buffers[name];
    if (!buf) {
      loadBuffer(name);
      return false;
    }
    const src = c.createBufferSource();
    src.buffer = buf;
    const j = rateJitter || 0.02;
    src.playbackRate.value = 1.0 + (Math.random() * 2 - 1) * j;
    const g = c.createGain();
    g.gain.value = Math.max(0.01, Math.min(1.0, cfg.volume * (gainScale || 0.35)));
    src.connect(g);
    g.connect(masterFilter);
    src.start();
    return true;
  }

  function throttled(key, minGapMs) {
    const now = performance.now();
    if (lastPlayed[key] && now - lastPlayed[key] < minGapMs) return true;
    lastPlayed[key] = now;
    return false;
  }

  function canPlay(quietOverride) {
    if (quietOverride || cfg.quiet || !cfg.enabled) return false;
    return true;
  }

  // Preload core samples on first interaction or idle
  setTimeout(function () {
    ['kalimba_0', 'kalimba_1', 'kalimba_2', 'kalimba_3', 'kalimba_4', 'water_pop', 'woodfish_real', 'chime_win', 'claw_click', 'hit_soft'].forEach(loadBuffer);
  }, 150);

  window.CA_SFX = {
    setConfig: function (next) {
      if (!next) return;
      if (typeof next.sound_enabled === 'boolean') cfg.enabled = next.sound_enabled;
      if (typeof next.sound_volume === 'number') cfg.volume = Math.max(0, Math.min(1, next.sound_volume));
      if (typeof next.quiet_mode === 'boolean') cfg.quiet = next.quiet_mode;
    },
    kalimba: function (idx, quiet) {
      if (!canPlay(quiet) || throttled('kalimba', 55)) return;
      playBuf('kalimba_' + (Math.abs(idx || 0) % 5), 0.32, 0.015);
    },
    pop: function (tier, quiet) {
      if (!canPlay(quiet) || throttled('pop', 50)) return;
      const rateShift = Math.min(0.35, (tier || 0) * 0.04);
      const c = getCtx();
      if (c && buffers['water_pop'] && masterFilter) {
        const src = c.createBufferSource();
        src.buffer = buffers['water_pop'];
        src.playbackRate.value = 0.92 + rateShift + (Math.random() - 0.5) * 0.03;
        const g = c.createGain();
        g.gain.value = Math.max(0.01, cfg.volume * 0.32);
        src.connect(g); g.connect(masterFilter); src.start();
      } else {
        loadBuffer('water_pop');
      }
    },
    woodfish: function (quiet) {
      if (!canPlay(quiet) || throttled('woodfish', 45)) return;
      playBuf('woodfish_real', 0.42, 0.02);
    },
    claw: function (kind, quiet) {
      if (!canPlay(quiet) || throttled('claw', 60)) return;
      if (kind === 'win') playBuf('chime_win', 0.38, 0.01);
      else playBuf('claw_click', 0.28, 0.03);
    },
    hit: function (crit, quiet) {
      if (!canPlay(quiet) || throttled('hit', 50)) return;
      playBuf(crit ? 'chime_win' : 'hit_soft', crit ? 0.28 : 0.26, 0.025);
    },
    win: function (quiet) {
      if (!canPlay(quiet) || throttled('win', 80)) return;
      playBuf('chime_win', 0.36, 0.01);
    },
  };
})();
