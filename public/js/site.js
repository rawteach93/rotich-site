/* rotich.co.ke · motion and interaction.
   The page is complete without this file; everything here enhances it.
   Libraries (local copies): GSAP 3.15.1 with ScrollTrigger, SplitText, Flip, Draggable, Inertia; Lenis 1.3.29. */
{
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const root = document.documentElement;
  const data = window.__SITE_DATA || JSON.parse($('#site-data').textContent);
  const heroFrames = () => window.__FRAMES || JSON.parse($('#finder').dataset.frames);
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const G = window.gsap;
  const motion = !!G && !reduce;
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const store = {
    get: (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* private mode */ } },
  };
  if (fine) root.classList.add('has-hover');
  if (G) G.registerPlugin(...[window.ScrollTrigger, window.SplitText, window.Flip, window.Draggable, window.InertiaPlugin].filter(Boolean));
  const ST = window.ScrollTrigger;
  let menuOpen = false;

  /* ------------------------------------------------------------ sound
     Synthesised with Web Audio, so there are no files to load. Off until the visitor asks. */
  const Sound = (() => {
    const AC = window.AudioContext || window.webkitAudioContext;
    let ctx = null, out = null, noise = null, on = false, last = 0;
    const init = () => {
      if (!AC) return false;
      try { return boot(); } catch (e) { return false; }
    };
    const boot = () => {
      if (!ctx) {
        ctx = new AC();
        out = ctx.createGain(); out.gain.value = 0.55; out.connect(ctx.destination);
        noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
        const d = noise.getChannelData(0);
        for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      }
      if (ctx.state === 'suspended') ctx.resume().catch(() => {});
      return true;
    };
    const tone = (freq, dur, vol, type = 'sine', when = 0, glide = 0) => {
      const t = ctx.currentTime + when, o = ctx.createOscillator(), g = ctx.createGain();
      o.type = type; o.frequency.setValueAtTime(freq, t);
      if (glide) o.frequency.exponentialRampToValueAtTime(glide, t + dur);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.004); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      o.connect(g).connect(out); o.start(t); o.stop(t + dur + 0.03);
    };
    const hiss = (dur, vol, type, freq, q = 1, when = 0, sweep = 0) => {
      const t = ctx.currentTime + when, s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
      s.buffer = noise; f.type = type; f.Q.value = q; f.frequency.setValueAtTime(freq, t);
      if (sweep) f.frequency.exponentialRampToValueAtTime(sweep, t + dur);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + Math.min(0.012, dur / 3)); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      s.connect(f).connect(g).connect(out); s.start(t, Math.random() * 0.5); s.stop(t + dur + 0.03);
    };
    const play = (fn) => { if (on && init()) { try { fn(); } catch (e) { /* ignore */ } } };
    return {
      get on() { return on; },
      set(v) { on = !!v && !!AC; if (on) init(); store.set('rotich-sound', on ? '1' : '0'); renderSound(); },
      tick() { const n = performance.now(); if (n - last < 70) return; last = n; play(() => tone(2400, 0.03, 0.018)); },
      click: () => play(() => tone(1250, 0.045, 0.03, 'triangle')),
      shutter: () => play(() => {
        hiss(0.03, 0.22, 'bandpass', 3400, 1.3); tone(170, 0.05, 0.11, 'triangle');
        hiss(0.045, 0.17, 'bandpass', 2300, 1.1, 0.075); tone(120, 0.05, 0.08, 'triangle', 0.075);
      }),
      advance: () => play(() => { for (let i = 0; i < 6; i++) hiss(0.012, 0.07, 'highpass', 4200, 0.8, 0.02 + i * 0.026); }),
      beep: () => play(() => { tone(2950, 0.05, 0.03, 'triangle'); tone(2950, 0.05, 0.03, 'triangle', 0.085); }),
      whoosh: (up = true) => play(() => hiss(0.45, 0.05, 'lowpass', up ? 300 : 2600, 0.7, 0, up ? 2600 : 300)),
      pop: () => play(() => tone(620, 0.09, 0.035, 'sine', 0, 980)),
    };
  })();
  const soundBtn = $('#sound-toggle');
  function renderSound() {
    soundBtn.setAttribute('aria-pressed', String(Sound.on));
    $('.vh', soundBtn).textContent = Sound.on ? 'is on' : 'is off';
  }
  const toggleSound = () => { Sound.set(!Sound.on); Sound.click(); };
  soundBtn.addEventListener('click', toggleSound);
  const armSound = () => {
    const go = () => { Sound.set(true); removeEventListener('pointerdown', go, true); removeEventListener('keydown', go, true); };
    addEventListener('pointerdown', go, true); addEventListener('keydown', go, true);
  };
  document.addEventListener('pointerover', (e) => {
    if (e.pointerType === 'mouse' && !scrolling() && e.target.closest('a, button, .chip')) Sound.tick();
  });

  /* ------------------------------------------------------------ smooth scroll */
  let lenis = null, lite = false, lastScroll = -1e4;
  const scrolling = () => performance.now() - lastScroll < 160;
  const shrinks = []; // the stacked cards' settle-back animations, see setupStacks
  const overlayNode = (n) => n.classList && (n.classList.contains('story-layer') || n.classList.contains('lightbox') || n.classList.contains('palette') || n.classList.contains('menu'));
  if (motion && window.Lenis) {
    lenis = new Lenis({ lerp: 0.14, smoothWheel: true, prevent: overlayNode });
    if (ST) lenis.on('scroll', ST.update);
    G.ticker.add((t) => { if (lenis) lenis.raf(t * 1000); });
    G.ticker.lagSmoothing(0);
  }
  const lock = (on) => { if (lenis) { on ? lenis.stop() : lenis.start(); } else { root.style.overflow = on ? 'hidden' : ''; } };
  // A stacked (sticky) card reports where it is stuck, not where it sits in the page, so measure it unstuck.
  function stackTop(el) {
    const card = el.closest('.story-card');
    if (!card || getComputedStyle(card).position !== 'sticky') return null;
    const stick = parseFloat(getComputedStyle(card).top) || 0;
    card.style.position = 'static'; // static, not relative: relative would still apply the sticky top offset
    const top = card.getBoundingClientRect().top + scrollY;
    card.style.position = '';
    return Math.max(0, top - stick);
  }
  function scrollToTarget(hash) {
    const el = hash === '#top' ? null : $(hash);
    if (hash !== '#top' && !el) return;
    const at = el ? stackTop(el) : null;
    if (lenis) lenis.scrollTo(at ?? (el || 0), { duration: 1.4, easing: (t) => 1 - Math.pow(1 - t, 4) });
    else if (at != null) scrollTo({ top: at, behavior: reduce ? 'auto' : 'smooth' });
    else (el || document.body).scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
  }
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href^="#"]');
    if (!a || a.hasAttribute('data-open-story')) return;
    const hash = a.getAttribute('href');
    if (hash.length < 2) return;
    if (a.getAttribute('aria-disabled') === 'true') { e.preventDefault(); return; }
    e.preventDefault();
    if (menuOpen) setMenu(false);
    scrollToTarget(hash);
  });
  const setInert = (on) => { [$('#main'), $('#nav'), $('.foot')].forEach((el) => { if (el) el.inert = on; }); };

  /* ------------------------------------------------------------ rolling readouts */
  const offscreen = new WeakSet();
  const watch = 'IntersectionObserver' in window ? new IntersectionObserver((es) => es.forEach((e) => {
    if (!e.isIntersecting) { offscreen.add(e.target); return; }
    offscreen.delete(e.target);
    if (e.target.hasAttribute('data-clock')) tickClock();
  })) : { observe() {} };
  function morph(el, text) {
    if (!el) return;
    text = String(text);
    const prev = el.dataset.v ?? el.textContent;
    if (prev === text) return;
    el.dataset.v = text;
    if (!motion || prev.length !== text.length || offscreen.has(el)) { el.textContent = text; return; }
    let html = '';
    for (let i = 0; i < text.length; i++) {
      html += prev[i] === text[i] ? `<span class="ch">${esc(text[i])}</span>`
        : `<span class="roll"><span class="o" aria-hidden="true">${esc(prev[i])}</span><span class="n">${esc(text[i])}</span></span>`;
    }
    el.innerHTML = html;
    clearTimeout(el._roll);
    el._roll = setTimeout(() => { if (el.dataset.v === text) el.textContent = text; }, 380);
  }
  const clockFmt = new Intl.DateTimeFormat('en-GB', { timeZone: 'Africa/Nairobi', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' });
  const clocks = $$('[data-clock]');
  const tickClock = () => { const t = clockFmt.format(new Date()); clocks.forEach((c) => { if (!offscreen.has(c)) morph(c, t); }); };
  tickClock(); setInterval(tickClock, 1000);
  clocks.forEach((c) => watch.observe(c));

  /* ------------------------------------------------------------ light meter (simulated from image brightness) */
  const SPEEDS = [8000, 4000, 2000, 1000, 500, 250, 125, 60, 30, 15, 8, 4, 2];
  function meter(lum, f, iso = 200) {
    const ev100 = 5 + lum * 11;
    const t = (f * f) / Math.pow(2, ev100 + Math.log2(iso / 100));
    let best = SPEEDS[0], bd = 99;
    for (const d of SPEEDS) { const diff = Math.abs(Math.log2(1 / d) - Math.log2(t)); if (diff < bd) { bd = diff; best = d; } }
    return { ev: String(Math.round(ev100)).padStart(2, '\u2007'), s: ('1/' + best).padStart(6, '\u2007'), f: f % 1 ? f.toFixed(1) : String(f) };
  }

  /* ------------------------------------------------------------ viewfinder hero */
  const Finder = (() => {
    const fig = $('#finder');
    if (!fig) return { ready() {}, lockNow() {} };
    const win = $('#finder-window'), blur = $('.finder-blur', win), sharp = $('.finder-sharp', win), af = $('#af');
    const curtains = $$('.shutter i', win), flash = $('.flash', win);
    const frames = heroFrames();
    const ui = { frame: $('#hud-frame'), f: $('#hud-f'), s: $('#hud-s'), ev: $('#hud-ev'), cap: $('#finder-cap'), hint: $('#hud-hint'), mode: $('#hud-mode') };
    if (!fine) ui.hint.textContent = 'Tap to take the next frame';
    // Only the first frame comes with the page. The rest are fetched once someone reaches for the camera.
    const got = new Map();
    const load = (n) => {
      if (!got.has(n)) { const im = new Image(); im.src = frames[n].src; got.set(n, im.decode ? im.decode().catch(() => {}) : Promise.resolve()); }
      return got.get(n);
    };
    const loadRest = () => frames.reduce((p, f, n) => p.then(() => load(n)), Promise.resolve());
    [win, $('#strip')].forEach((el) => { if (el) ['pointermove', 'pointerdown', 'focusin'].forEach((t) => el.addEventListener(t, loadRest, { once: true })); });
    let i = 0, W = 1, H = 1, x = 0, y = 0, tx = 0, ty = 0, locked = false, idle = 0, inside = false, busy = false, visible = true, lastMeter = 0, lastKey = '';
    const radius = () => (W < 560 ? 76 : 116);
    const cover = () => { const f = frames[i], s = Math.max(W / f.w, H / f.h), dw = f.w * s, dh = f.h * s; return { dw, dh, ox: (W - dw) / 2, oy: (H - dh) / 2 }; };
    const focusPoint = () => { const f = frames[i], c = cover(); return { x: c.ox + f.fx * c.dw, y: c.oy + f.fy * c.dh }; };
    const lumAt = (px, py) => {
      const f = frames[i], c = cover(), u = (px - c.ox) / c.dw, v = (py - c.oy) / c.dh;
      let sum = 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const gx = Math.min(31, Math.max(0, Math.floor(u * 32) + dx)), gy = Math.min(19, Math.max(0, Math.floor(v * 20) + dy));
        sum += parseInt(f.grid[gy * 32 + gx], 36);
      }
      return sum / 9 / 35;
    };
    const full = () => Math.hypot(W, H);
    const restRadius = () => (inside ? radius() * 1.3 : full());
    const measure = () => { const r = win.getBoundingClientRect(); W = r.width || 1; H = r.height || 1; sharp.style.setProperty('--fr', (locked ? restRadius() : radius()) + 'px'); };
    const stripBtns = $$('#strip .strip-btn');
    function updateMeter(force) {
      const m = meter(lumAt(x, y), frames[i].f), key = m.f + m.s + m.ev;
      if (!force && key === lastKey) return;
      lastKey = key; morph(ui.f, m.f); morph(ui.s, m.s); morph(ui.ev, m.ev);
    }
    function place() {
      af.style.transform = `translate3d(${x}px, ${y}px, 0)`;
      sharp.style.setProperty('--fx', x + 'px'); sharp.style.setProperty('--fy', y + 'px');
    }
    // Refocusing redraws the whole photo, so the camera holds still while the page scrolls or it is off screen.
    let focus = null, waiting = false;
    const pull = (to, duration, ease) => { focus = G.to(sharp, { '--fr': to + 'px', duration, ease, overwrite: true }); };
    function loop() {
      if (!visible) return;
      if (focus && focus.isActive() && scrolling()) focus.pause();
      if (scrolling()) return;
      if (focus && focus.paused()) focus.resume();
      const k = motion ? 0.2 : 1;
      if (Math.abs(tx - x) > 0.2 || Math.abs(ty - y) > 0.2) { x += (tx - x) * k; y += (ty - y) * k; place(); }
      const now = performance.now();
      if (now - lastMeter > 130) { lastMeter = now; updateMeter(); }
    }
    function lockNow() {
      if (locked) return;
      if (!visible) { waiting = true; return; }
      if (scrolling()) { scheduleLock(250); return; }
      locked = true; af.classList.add('is-locked'); morph(ui.mode, 'AF-S');
      if (motion) pull(restRadius(), inside ? 0.6 : 1.1, inside ? 'power3.out' : 'power2.inOut'); else measure();
      Sound.beep();
    }
    function unlock() {
      if (!locked) return;
      locked = false; af.classList.remove('is-locked'); morph(ui.mode, 'AF-C');
      if (motion) pull(radius(), 0.35, 'power3.out'); else measure();
    }
    const scheduleLock = (ms) => { clearTimeout(idle); idle = setTimeout(lockNow, ms); };
    const toLocal = (e) => { const r = win.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    win.addEventListener('pointermove', (e) => { const p = toLocal(e); tx = p.x; ty = p.y; inside = true; unlock(); scheduleLock(420); });
    win.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse') { const p = toLocal(e); tx = p.x; ty = p.y; } });
    // back to the resting focus once the pointer has left and the page is still
    function relax() {
      clearTimeout(idle);
      if (inside) return;
      if (!visible) { waiting = true; return; }
      if (scrolling()) { idle = setTimeout(relax, 200); return; }
      const p = focusPoint(); tx = p.x; ty = p.y; unlock(); scheduleLock(700);
    }
    win.addEventListener('pointerleave', () => { inside = false; relax(); });
    win.addEventListener('click', shoot);

    function swap(next) {
      i = next;
      blur.src = sharp.src = frames[i].src;
      morph(ui.frame, String(i + 1));
      ui.cap.textContent = frames[i].alt;
      stripBtns.forEach((b, n) => b.setAttribute('aria-pressed', String(n === i)));
      if (!inside) { const p = focusPoint(); tx = p.x; ty = p.y; }
      updateMeter(true);
    }
    function shoot(e, to) {
      if (busy) return;
      const next = typeof to === 'number' ? to : (i + 1) % frames.length;
      if (next === i) return;
      busy = true;
      Sound.shutter();
      if (!motion) { swap(next); busy = false; return; }
      unlock();
      G.to(curtains, { scaleY: 1, duration: 0.075, ease: 'power2.inOut', onComplete: () => {
        swap(next);
        // the shutter stays closed until the photo is in, like a slow exposure, but never for long
        const ready = load(next).then(() => (sharp.decode ? sharp.decode().catch(() => {}) : null));
        Promise.race([ready, new Promise((r) => setTimeout(r, 1200))]).then(() => {
          Sound.advance();
          G.to(curtains, { scaleY: 0, duration: 0.18, ease: 'power3.out', delay: 0.03 });
          G.fromTo(flash, { opacity: 0.32 }, { opacity: 0, duration: 0.4, ease: 'power2.out', onComplete: () => { busy = false; } });
          scheduleLock(inside ? 420 : 650);
        });
      } });
    }
    stripBtns.forEach((b) => b.addEventListener('click', () => shoot(null, +b.dataset.frame)));
    new ResizeObserver(() => { measure(); if (!inside) { const p = focusPoint(); tx = x = p.x; ty = y = p.y; place(); } }).observe(win);
    new IntersectionObserver((es) => { visible = es[es.length - 1].isIntersecting; if (visible && waiting) { waiting = false; relax(); } }).observe(win);
    measure();
    sharp.style.setProperty('--fr', full() + 'px');
    const p0 = focusPoint(); x = tx = p0.x; y = ty = p0.y; place(); updateMeter(true);
    if (G) G.ticker.add(loop); else (function raf() { loop(); requestAnimationFrame(raf); })();
    return {
      ready() { if (motion) G.to(af, { opacity: 1, duration: 0.4 }); else af.style.opacity = 1; scheduleLock(500); },
      lockNow,
    };
  })();

  /* ------------------------------------------------------------ navigation */
  const nav = $('#nav'), navBar = $('#nav-progress');
  const boards = $$('.pub-stack');
  let lastY = scrollY, maxY = 1, settle = 0;
  // the page's height is measured when it changes, not on every scrolled frame
  const measurePage = () => { maxY = Math.max(1, root.scrollHeight - innerHeight); };
  measurePage(); addEventListener('resize', measurePage);
  if ('ResizeObserver' in window) new ResizeObserver(measurePage).observe(document.body);
  const settled = () => { if (scrolling()) { settle = setTimeout(settled, 160); return; } settle = 0; boards.forEach((b) => b.classList.remove('is-scrolling')); };
  function onScroll(y, dir) {
    lastScroll = performance.now(); lastY = y;
    if (!settle) { boards.forEach((b) => b.classList.add('is-scrolling')); settle = setTimeout(settled, 160); }
    const hide = dir > 0 && y > 240 && !menuOpen;
    nav.classList.toggle('is-hidden', hide);
    if (!hide) navBar.style.transform = `scaleX(${Math.min(1, y / maxY).toFixed(4)})`;
  }
  const nativeScroll = () => { const y = scrollY; if (y !== lastY) onScroll(y, y > lastY ? 1 : -1); };
  if (lenis) lenis.on('scroll', (l) => onScroll(l.scroll, l.direction));
  else addEventListener('scroll', nativeScroll, { passive: true });

  /* ------------------------------------------------------------ keep up on slower machines
     If frames keep arriving late while someone scrolls, hand scrolling back to the browser and let the cards simply stack. */
  function goLite() {
    lite = true; root.classList.add('is-lite');
    if (lenis) { lenis.destroy(); lenis = null; addEventListener('scroll', nativeScroll, { passive: true }); }
    shrinks.splice(0).forEach((tl) => { tl.scrollTrigger.kill(); tl.progress(0).kill(); });
  }
  if (motion) {
    let n = 0, sum = 0;
    const gauge = (t, dt) => {
      if (!scrolling() || document.hidden) return;
      sum += Math.min(dt, 120); n++;
      if (n < 45) return;
      if (sum / n > 34) { G.ticker.remove(gauge); goLite(); }
      n = sum = 0;
    };
    G.ticker.add(gauge);
  }
  const navLinks = $$('.nav-links a');
  if (ST) navLinks.forEach((a) => {
    const s = $(a.getAttribute('href'));
    if (s) ST.create({ trigger: s, start: 'top 45%', end: 'bottom 45%', onToggle: (self) => a.classList.toggle('is-active', self.isActive) });
  });
  const isMac = /Mac|iPhone|iPad/.test(navigator.userAgentData?.platform || navigator.platform || '');
  $('#palette-open kbd').textContent = isMac ? '⌘K' : 'Ctrl K';

  const menu = $('#menu'), menuBtn = $('#menu-btn');
  function setMenu(open) {
    menuOpen = open;
    menuBtn.setAttribute('aria-expanded', String(open));
    menuBtn.textContent = open ? 'Close' : 'Menu';
    menu.hidden = !open;
    lock(open);
    if (open) {
      nav.classList.remove('is-hidden');
      if (motion) G.fromTo($$('.menu-links a, .menu-foot', menu), { yPercent: 60, opacity: 0 }, { yPercent: 0, opacity: 1, duration: 0.7, stagger: 0.045, ease: 'expo.out' });
      $('.menu-links a', menu).focus({ preventScroll: true });
    }
  }
  menuBtn.addEventListener('click', () => { setMenu(!menuOpen); Sound.click(); });

  /* ------------------------------------------------------------ intro */
  function runIntro() {
    const intro = $('#intro');
    if (!intro) return Promise.resolve();
    if (!motion) { intro.remove(); Finder.ready(); return Promise.resolve(); }
    lock(true);
    const returning = store.get('rotich-entered') === '1';
    // One photo. It pulls into focus while it and the type arrive, and nothing else is waited for.
    const shot = $('img', $('#intro-frame')), count = $('#intro-count'), prog = { v: 0 };
    const show = () => {
      const left = 100 - prog.v;
      count.textContent = Math.round(prog.v);
      shot.style.filter = left > 0.5 ? `blur(${(left * 0.11).toFixed(1)}px)` : 'none';
      shot.style.transform = `scale(${(1 + left * 0.0011).toFixed(4)})`;
    };
    const run = (v, duration, ease) => G.to(prog, { v, duration, ease, overwrite: true, onUpdate: show });
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    show(); run(35, 2.5, 'power2.out');
    const photo = shot.decode ? shot.decode().catch(() => {}) : Promise.resolve();
    photo.then(() => { if (prog.v < 90) run(90, returning ? 0.3 : 0.85, 'power2.out'); });
    const type = document.fonts ? document.fonts.ready : Promise.resolve();
    return Promise.race([Promise.all([photo, type, wait(returning ? 300 : 900)]), wait(5000)]).then(() => new Promise((resolve) => {
      run(100, 0.25, 'none');
      let entered = false;
      const enter = (withSound) => {
        if (entered) return;
        entered = true;
        if (withSound) Sound.set(true);
        store.set('rotich-entered', '1');
        Sound.shutter();
        reveal(intro, resolve);
      };
      if (returning) { if (store.get('rotich-sound') === '1') armSound(); setTimeout(() => enter(false), 200); return; }
      const box = $('#intro-enter');
      box.hidden = false;
      G.set(box.children, { transition: 'none' }); // the buttons' own press transition would fight this and leave one sitting low
      G.fromTo(box.children, { y: 14, opacity: 0 }, { y: 0, opacity: 1, duration: 0.7, stagger: 0.07, ease: 'expo.out', clearProps: 'transform,opacity,transition' });
      box.addEventListener('click', (e) => { const b = e.target.closest('[data-enter]'); if (b) enter(b.dataset.enter === 'sound'); });
      $('[data-enter]', box).focus({ preventScroll: true });
    }));
  }
  function reveal(intro, resolve) {
    const frame = $('#intro-frame'), from = frame.getBoundingClientRect(), to = $('#finder-window').getBoundingClientRect();
    const first = heroFrames()[0];
    const shot = document.createElement('div');
    shot.className = 'intro-shot';
    shot.innerHTML = `<img src="${esc(first.src)}" alt="">`;
    Object.assign(shot.style, { left: from.left + 'px', top: from.top + 'px', width: from.width + 'px', height: from.height + 'px', borderRadius: '10px' });
    document.body.appendChild(shot);
    frame.style.visibility = 'hidden';
    const onScreen = to.top < innerHeight * 0.7 && to.bottom > 0;
    const target = onScreen ? to : { left: 0, top: 0, width: innerWidth, height: innerHeight };
    const winEl = $('#finder-window');
    G.set(winEl, { opacity: 0 });
    const tl = G.timeline({ onComplete: () => { intro.remove(); lock(false); if (ST) ST.refresh(); resolve(); } });
    tl.to($$('.intro-count, .intro-enter', intro), { opacity: 0, y: -10, duration: 0.3, ease: 'power2.out' }, 0)
      .to(shot, { left: target.left, top: target.top, width: target.width, height: target.height, borderRadius: onScreen ? 22 : 0, duration: 1.05, ease: 'expo.inOut' }, 0.05)
      .to(intro, { opacity: 0, duration: 0.5, ease: 'power2.out' }, 0.62)
      .set(winEl, { opacity: 1 }, 1.08)
      .to(shot, { opacity: 0, duration: 0.5, ease: 'power2.out', onStart: () => Finder.ready(), onComplete: () => shot.remove() }, 1.1);
    heroIn(tl, 0.62);
  }
  function heroIn(tl, at) {
    if (window.SplitText) $$('.hero-name .line').forEach((line, k) => {
      const split = SplitText.create(line, { type: 'chars' });
      tl.from(split.chars, { yPercent: 115, duration: 1.1, ease: 'expo.out', stagger: 0.04 }, at + k * 0.12);
    });
    tl.fromTo($$('.hero [data-fade]'), { opacity: 0, y: 18, filter: 'blur(6px)' }, { opacity: 1, y: 0, filter: 'blur(0px)', duration: 0.9, ease: 'power3.out', stagger: 0.08, clearProps: 'filter' }, at + 0.2)
      .fromTo($$('.finder .hud, .finder-cap'), { opacity: 0 }, { opacity: 1, duration: 0.6, stagger: 0.08 }, at + 0.45);
  }

  /* ------------------------------------------------------------ scroll reveals */
  function setupReveals() {
    if (!motion || !ST) return;
    if (window.SplitText) $$('.h2:not(.hero .h2), .contact-title').forEach((h) => {
      const split = SplitText.create(h, { type: 'words', mask: 'words' });
      G.from(split.words, { yPercent: 110, duration: 1.1, ease: 'expo.out', stagger: 0.06, scrollTrigger: { trigger: h, start: 'top 86%', once: true } });
    });
    const fades = $$('[data-fade]').filter((el) => !el.closest('.hero'));
    G.set(fades, { opacity: 0, y: 26 });
    ST.batch(fades, { start: 'top 90%', once: true, onEnter: (els) => G.to(els, { opacity: 1, y: 0, duration: 0.9, ease: 'power3.out', stagger: 0.08, overwrite: true }) });
    $$('.story-cover.main, .layout-a .story-cover, .layout-b .story-cover, .layout-c .story-cover').forEach((c) => {
      G.from(c, { clipPath: 'inset(14% 10% 14% 10% round 24px)', duration: 1.5, ease: 'expo.out', clearProps: 'clipPath', scrollTrigger: { trigger: c, start: 'top 85%', once: true } });
    });
    if ($('.frame')) G.from('.frame', { opacity: 0, y: 24, duration: 0.7, ease: 'power3.out', stagger: 0.03, clearProps: 'transform,opacity', scrollTrigger: { trigger: '#sheet-board', start: 'top 82%', once: true } });
    if ($('#dwall')) G.from('.piece', { opacity: 0, x: 160, rotationY: -26, transformPerspective: 1100, transformOrigin: '0% 50%', duration: 1.3, ease: 'expo.out', stagger: 0.1, clearProps: 'transform', scrollTrigger: { trigger: '#dwall', start: 'top 85%', once: true } });
    G.from('.role', { opacity: 0, y: 30, duration: 0.8, ease: 'power3.out', stagger: 0.08, scrollTrigger: { trigger: '.roles', start: 'top 85%', once: true } });
    const chips = $$('.fchip');
    if (chips.length) {
      G.set(chips, { opacity: 0, scale: 0.6, y: 14 });
      ST.create({ trigger: '.design .sec-head', start: 'top 72%', once: true, onEnter: () => {
        Sound.pop();
        G.to(chips, { opacity: 1, scale: 1, y: 0, duration: 0.8, ease: 'back.out(2)', stagger: 0.09, clearProps: 'transform', onComplete: () => chips.forEach((c) => c.classList.add('bob')) });
      } });
    }
  }

  /* ------------------------------------------------------------ stacked cards
     The card underneath settles back as the next slides over it. Once it is fully behind, it isn't drawn at all. */
  function setupStacks() {
    if (!G || !ST) return;
    $$('.story-stack').forEach((list) => list.addEventListener('focusin', (e) => { // tabbing back into a covered card brings it up
      const card = e.target.closest('.story-card');
      if (card && card.id && card.classList.contains('is-covered')) scrollToTarget('#' + card.id);
    }));
    G.matchMedia().add('(min-width: 900px) and (min-height: 660px)', () => {
      const lists = $$('.story-stack');
      lists.forEach((list) => {
        list.classList.add('is-stacking');
        const cards = $$('.story-card', list);
        cards.forEach((card, k) => {
          const next = cards[k + 1];
          if (!next) return;
          const stuck = 'top top+=' + ((parseFloat(getComputedStyle(card).top) || 0) + 1); // the point where next has fully covered card
          if (motion && !lite) shrinks.push(G.timeline({ scrollTrigger: { trigger: next, start: 'top bottom', end: stuck, scrub: true } })
            .to($('.story-inner', card), { scale: 0.93, ease: 'none' }, 0)
            .to($('.veil', card), { opacity: 0.42, ease: 'none' }, 0));
          ST.create({ trigger: next, start: stuck, onEnter: () => card.classList.add('is-covered'), onLeaveBack: () => card.classList.remove('is-covered') });
        });
      });
      return () => {
        shrinks.length = 0;
        lists.forEach((list) => { list.classList.remove('is-stacking'); $$('.is-covered', list).forEach((c) => c.classList.remove('is-covered')); });
      };
    });
  }

  /* ------------------------------------------------------------ dialogs share these */
  function trap(container, e) {
    if (e.key !== 'Tab') return;
    const f = $$('a[href], button:not([disabled]), input, [tabindex]:not([tabindex="-1"])', container).filter((el) => el.getClientRects().length);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && (document.activeElement === first || document.activeElement === container)) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }

  /* ------------------------------------------------------------ story reader */
  const Story = (() => {
    const layer = $('#story-layer'), content = $('#sl-content'), closeBtn = $('#sl-close'), bar = $('#sl-progress');
    const ids = new Set(data.stories.map((s) => s.id));
    let current = null, lastFocus = null, from = null;
    layer.addEventListener('scroll', () => {
      const max = layer.scrollHeight - layer.clientHeight;
      bar.style.transform = `scaleX(${max > 0 ? layer.scrollTop / max : 0})`;
    }, { passive: true });
    function fill(id) {
      const node = document.getElementById(id).cloneNode(true);
      node.removeAttribute('id'); node.removeAttribute('aria-labelledby');
      $$('[id]', node).forEach((n) => n.removeAttribute('id'));
      $$('img', node).forEach((im, n) => { if (n < 3) im.loading = 'eager'; });
      content.replaceChildren(node);
      layer.setAttribute('aria-label', data.stories.find((s) => s.id === id).title);
      layer.scrollTop = 0;
      bar.style.transform = 'scaleX(0)';
      if ('IntersectionObserver' in window && motion) {
        const io = new IntersectionObserver((ens) => ens.forEach((en) => { if (en.isIntersecting) { G.to(en.target, { opacity: 1, y: 0, duration: 0.9, ease: 'power3.out' }); io.unobserve(en.target); } }), { root: layer, rootMargin: '0px 0px -8% 0px' });
        $$('.sf-fig', node).forEach((f) => { G.set(f, { opacity: 0, y: 40 }); io.observe(f); });
      }
      return node;
    }
    function open(id, cover) {
      if (!ids.has(id)) return;
      const switching = !!current;
      if (current === id) return;
      current = id;
      if (!switching) lastFocus = document.activeElement;
      Sound.whoosh(true);
      if (switching && motion) {
        G.to(content, { opacity: 0, duration: 0.25, ease: 'power2.out', onComplete: () => { fill(id); G.to(content, { opacity: 1, duration: 0.45, ease: 'power2.out' }); } });
        return;
      }
      const node = fill(id);
      lock(true); setInert(true); root.classList.add('story-open');
      layer.classList.add('is-open');
      closeBtn.focus({ preventScroll: true });
      if (!motion) return;
      const target = $('.sf-cover', node);
      const rest = $$('.sf-title > *, .sf-intro', node);
      G.set(rest, { opacity: 0, y: 30 });
      const bg = getComputedStyle(layer).backgroundColor;
      const tl = G.timeline();
      const coverImg = cover && $('img', cover);
      if (coverImg && cover.getClientRects().length) {
        const a = cover.getBoundingClientRect(), b = target.getBoundingClientRect();
        const ghost = document.createElement('div');
        ghost.className = 'intro-shot';
        ghost.innerHTML = `<img src="${esc(coverImg.currentSrc || coverImg.src)}" alt="">`;
        Object.assign(ghost.style, { left: a.left + 'px', top: a.top + 'px', width: a.width + 'px', height: a.height + 'px', borderRadius: getComputedStyle(cover).borderRadius, zIndex: 85 });
        document.body.appendChild(ghost);
        G.set(content, { opacity: 0 });
        G.set(layer, { backgroundColor: 'rgba(0,0,0,0)' });
        tl.to(ghost, { left: b.left, top: b.top, width: b.width, height: b.height, borderRadius: 0, duration: 0.95, ease: 'expo.inOut' }, 0)
          .to(layer, { backgroundColor: bg, duration: 0.5, ease: 'power2.out' }, 0.2)
          .set(content, { opacity: 1 }, 0.95)
          .add(() => ghost.remove(), 1.0);
      } else {
        tl.fromTo(layer, { opacity: 0 }, { opacity: 1, duration: 0.35, ease: 'power2.out' }, 0);
      }
      tl.to(rest, { opacity: 1, y: 0, duration: 0.8, stagger: 0.06, ease: 'power3.out' }, 0.55)
        .fromTo(closeBtn, { opacity: 0 }, { opacity: 1, duration: 0.3 }, 0.5)
        .add(() => G.set(layer, { clearProps: 'backgroundColor,opacity' }));
    }
    function close(fromHash) {
      if (!current) return;
      const id = current;
      current = null;
      Sound.whoosh(false);
      const done = () => {
        layer.classList.remove('is-open'); content.replaceChildren();
        if (G) G.set([layer, content], { clearProps: 'all' });
        root.classList.remove('story-open'); setInert(false); lock(false);
        lastFocus?.focus?.({ preventScroll: true });
      };
      if (!fromHash && location.hash === '#' + id) { try { history.replaceState(null, '', location.pathname + location.search); } catch (e) { location.hash = ''; } }
      if (!motion) return done();
      const cover = $(`.story-cover[data-flip-id="${id}"]`), sf = $('.sf-cover', layer);
      const a = sf && sf.getBoundingClientRect(), b = cover && cover.getBoundingClientRect();
      if (a && b && a.bottom > a.height * 0.4 && b.bottom > 0 && b.top < innerHeight) {
        const ghost = sf.cloneNode(true);
        Object.assign(ghost.style, { position: 'fixed', left: a.left + 'px', top: a.top + 'px', width: a.width + 'px', height: a.height + 'px', zIndex: 85, margin: 0 });
        document.body.appendChild(ghost);
        G.to(layer, { opacity: 0, duration: 0.3, ease: 'power2.out' });
        G.to(ghost, { left: b.left, top: b.top, width: b.width, height: b.height, borderRadius: getComputedStyle(cover).borderRadius, duration: 0.85, ease: 'expo.inOut', onComplete: () => { done(); ghost.remove(); } });
      } else {
        G.to(layer, { opacity: 0, y: 30, duration: 0.35, ease: 'power2.out', onComplete: done });
      }
    }
    closeBtn.addEventListener('click', () => close(false));
    document.addEventListener('click', (e) => {
      const t = e.target.closest('[data-open-story]');
      if (!t) return;
      e.preventDefault();
      const id = t.dataset.openStory;
      from = t.closest('.story-card') ? $('.story-cover[data-flip-id]', t.closest('.story-card')) : null;
      if (location.hash === '#' + id) open(id, from); else location.hash = id;
    });
    addEventListener('hashchange', () => {
      const id = location.hash.slice(1);
      if (ids.has(id)) open(id, from); else if (current) close(true);
      from = null;
    });
    return { open, close, get current() { return current; }, layer, has: (id) => ids.has(id) };
  })();

  /* ------------------------------------------------------------ lightbox */
  const LB = (() => {
    const el = $('#lightbox'), img = $('#lb-img'), cap = $('#lb-cap'), sub = $('#lb-sub'), count = $('#lb-count'), stage = $('#lb-stage');
    let list = [], i = 0, isOpen = false, lastFocus = null;
    function show(n, dir = 0) {
      i = (n + list.length) % list.length;
      const p = data.photos[list[i]], m = meter(p.lum, 5.6);
      img.src = p.src; img.width = p.w; img.height = p.h; img.alt = p.alt;
      cap.textContent = p.alt;
      sub.innerHTML = `<span>Meter EV ${esc(m.ev)}</span><span>f/5.6 at ${esc(m.s.trim())} s</span>${p.by ? `<span>Stand-in photo by ${esc(p.by)}</span>` : ''}`;
      count.textContent = `${i + 1} of ${list.length}`;
      if (dir && motion) { G.fromTo(img, { x: dir * 50, opacity: 0 }, { x: 0, opacity: 1, duration: 0.5, ease: 'expo.out' }); Sound.advance(); }
    }
    function open(l, n, fromImg) {
      list = l; lastFocus = document.activeElement; isOpen = true;
      show(n);
      el.classList.add('is-open'); lock(true); setInert(true);
      Sound.shutter();
      el.focus({ preventScroll: true });
      if (!motion) { el.style.opacity = 1; return; }
      G.fromTo(el, { opacity: 0 }, { opacity: 1, duration: 0.3, ease: 'power2.out' });
      const go = () => {
        if (!fromImg) { G.fromTo(img, { scale: 0.94, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.6, ease: 'expo.out' }); return; }
        const a = fromImg.getBoundingClientRect(), b = img.getBoundingClientRect();
        if (!b.width) return;
        G.fromTo(img, { x: a.left + a.width / 2 - (b.left + b.width / 2), y: a.top + a.height / 2 - (b.top + b.height / 2), scale: Math.max(a.width / b.width, a.height / b.height), opacity: 0.4 },
          { x: 0, y: 0, scale: 1, opacity: 1, duration: 0.75, ease: 'expo.out' });
      };
      (img.decode ? img.decode().catch(() => {}) : Promise.resolve()).then(go);
    }
    function close() {
      if (!isOpen) return;
      isOpen = false;
      const done = () => { el.classList.remove('is-open'); el.style.opacity = ''; setInert(!!Story.current); if (!Story.current) lock(false); lastFocus?.focus?.({ preventScroll: true }); };
      if (motion) G.to(el, { opacity: 0, duration: 0.25, ease: 'power2.out', onComplete: done }); else done();
    }
    $('#lb-close').addEventListener('click', close);
    $('#lb-prev').addEventListener('click', () => show(i - 1, -1));
    $('#lb-next').addEventListener('click', () => show(i + 1, 1));
    stage.addEventListener('click', (e) => { if (e.target === stage) close(); });
    let sx = null;
    stage.addEventListener('pointerdown', (e) => { sx = e.clientX; });
    stage.addEventListener('pointerup', (e) => { if (sx === null) return; const dx = e.clientX - sx; sx = null; if (Math.abs(dx) > 50) show(i + (dx < 0 ? 1 : -1), dx < 0 ? 1 : -1); });
    return { open, close, show: (d) => show(i + d, d), get isOpen() { return isOpen; }, el };
  })();

  /* ------------------------------------------------------------ contact sheet: filters + loupe */
  const sheetGrid = $('#sheet-grid');
  let rebuildLoupe = () => {};
  if (sheetGrid) {
    const visibleSheet = () => $$('.frame:not(.is-out) .frame-btn', sheetGrid);
    sheetGrid.addEventListener('click', (e) => {
      const b = e.target.closest('.frame-btn');
      if (!b) return;
      const btns = visibleSheet();
      LB.open(btns.map((x) => x.dataset.photo), btns.indexOf(b), $('img', b));
    });
    const chips = $$('.chip[data-filter]'), sheetCount = $('#sheet-count');
    chips.forEach((chip) => chip.addEventListener('click', () => {
      const f = chip.dataset.filter;
      chips.forEach((c) => c.setAttribute('aria-pressed', String(c === chip)));
      const items = $$('.frame', sheetGrid);
      const state = motion && window.Flip ? Flip.getState(items) : null;
      let n = 0;
      items.forEach((it) => { const show = f === 'all' || it.dataset.cat === f; it.classList.toggle('is-out', !show); if (show) n++; });
      morph(sheetCount, String(n));
      Sound.click();
      if (state) {
        Flip.from(state, {
          duration: 0.65, ease: 'expo.out', absolute: true, stagger: 0.012,
          onEnter: (els) => G.fromTo(els, { opacity: 0, scale: 0.85 }, { opacity: 1, scale: 1, duration: 0.5, ease: 'power3.out' }),
          onLeave: (els) => G.to(els, { opacity: 0, scale: 0.85, duration: 0.3, ease: 'power2.out' }),
          onComplete: () => rebuildLoupe(),
        });
      } else rebuildLoupe();
    }));
    (function loupe() {
      if (!fine) return;
      const board = $('#sheet-board'), lens = $('#loupe'), view = $('#loupe-view');
      const Z = 2.5, R = 118;
      let clone = null, on = false;
      board.classList.add('loupe-ready');
      const build = () => {
        clone = sheetGrid.cloneNode(true);
        clone.removeAttribute('id');
        $$('[id]', clone).forEach((n) => n.removeAttribute('id'));
        $$('button', clone).forEach((b) => { b.tabIndex = -1; b.removeAttribute('aria-label'); });
        $$('img', clone).forEach((im) => { im.loading = 'eager'; });
        $$('.frame', clone).forEach((fr) => { fr.style.cssText = ''; });
        clone.style.width = sheetGrid.offsetWidth + 'px';
        view.replaceChildren(clone);
      };
      rebuildLoupe = () => { if (clone) build(); };
      const move = (e) => {
        const br = board.getBoundingClientRect(), gr = sheetGrid.getBoundingClientRect();
        lens.style.transform = `translate3d(${e.clientX - br.left}px, ${e.clientY - br.top}px, 0)`;
        view.style.transform = `translate3d(${R - (e.clientX - gr.left) * Z}px, ${R - (e.clientY - gr.top) * Z}px, 0) scale(${Z})`;
      };
      board.addEventListener('pointerenter', (e) => { if (e.pointerType !== 'mouse') return; if (!clone) build(); on = true; lens.style.visibility = 'visible'; lens.classList.add('is-on'); move(e); });
      board.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' && on) move(e); });
      board.addEventListener('pointerleave', () => { on = false; lens.classList.remove('is-on'); setTimeout(() => { if (!on) lens.style.visibility = 'hidden'; }, 260); });
      new ResizeObserver(() => { if (clone) clone.style.width = sheetGrid.offsetWidth + 'px'; }).observe(sheetGrid);
    })();
  }

  /* ------------------------------------------------------------ the edit: before and after */
  (function compare() {
    const box = $('#compare');
    if (!box) return;
    const range = $('#compare-range'), line = $('.compare-line', box);
    const set = (v) => { box.style.setProperty('--pos', v + '%'); line.style.transform = `translateX(${(box.clientWidth * v) / 100}px)`; };
    range.addEventListener('input', () => set(+range.value));
    new ResizeObserver(() => set(+range.value)).observe(box);
    set(50);
    if (motion && ST) ST.create({ trigger: box, start: 'top 70%', once: true, onEnter: () => {
      const o = { v: 50 }, upd = () => { range.value = o.v; set(o.v); };
      G.timeline({ delay: 0.3 }).to(o, { v: 24, duration: 0.9, ease: 'power3.inOut', onUpdate: upd }).to(o, { v: 74, duration: 1.1, ease: 'power3.inOut', onUpdate: upd }).to(o, { v: 50, duration: 0.8, ease: 'power3.inOut', onUpdate: upd });
    } });
  })();

  /* ------------------------------------------------------------ design wall */
  (function designWall() {
    const track = $('#dwall');
    if (!track) return;
    const step = () => { const p = $('.piece', track); return p ? p.getBoundingClientRect().width + (parseFloat(getComputedStyle(track).columnGap) || 24) : 400; };
    const by = (d) => track.scrollBy({ left: d * step(), behavior: reduce ? 'auto' : 'smooth' });
    $$('[data-dw]').forEach((b) => b.addEventListener('click', () => by(b.dataset.dw === 'next' ? 1 : -1)));
    track.addEventListener('keydown', (e) => { if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); by(e.key === 'ArrowRight' ? 1 : -1); } });
    let down = false, moved = false, sx = 0, sl = 0;
    track.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse' || e.button !== 0) return; down = true; moved = false; sx = e.clientX; sl = track.scrollLeft; });
    addEventListener('pointermove', (e) => { if (!down) return; const dx = e.clientX - sx; if (!moved && Math.abs(dx) > 5) { moved = true; track.classList.add('is-dragging'); } if (moved) track.scrollLeft = sl - dx; });
    addEventListener('pointerup', () => {
      if (!down) return;
      down = false;
      if (!moved) return;
      const s = step(), target = Math.round(track.scrollLeft / s) * s;
      track.classList.remove('is-dragging');
      track.scrollTo({ left: target, behavior: reduce ? 'auto' : 'smooth' });
    });
    track.addEventListener('click', (e) => { if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; } }, true);
    if (fine && motion) $$('.board', track).forEach((b) => {
      G.set(b, { transformPerspective: 900 });
      const rx = G.quickTo(b, 'rotationX', { duration: 0.6, ease: 'power3.out' }), ry = G.quickTo(b, 'rotationY', { duration: 0.6, ease: 'power3.out' });
      b.addEventListener('pointermove', (e) => {
        const r = b.getBoundingClientRect(), u = (e.clientX - r.left) / r.width, v = (e.clientY - r.top) / r.height;
        ry((u - 0.5) * 12); rx(-(v - 0.5) * 9);
        b.style.setProperty('--gx', u * 100 + '%'); b.style.setProperty('--gy', v * 100 + '%');
      });
      b.addEventListener('pointerleave', () => { rx(0); ry(0); });
    });
  })();

  /* ------------------------------------------------------------ light table */
  (function lightTable() {
    const table = $('#table');
    if (!table) return;
    const prints = $$('.print', table);
    const openAt = (p) => LB.open(prints.map((x) => x.dataset.photo), prints.indexOf(p), $('img', p));
    prints.forEach((p) => p.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openAt(p); } }));
    if (!G || !window.Draggable) { prints.forEach((p) => p.addEventListener('click', () => openAt(p))); return; }
    let z = 10;
    prints.forEach((p) => G.set(p, { rotation: +p.dataset.r }));
    Draggable.create(prints, {
      type: 'x,y', bounds: table, inertia: !!window.InertiaPlugin, edgeResistance: 0.8, minimumMovement: 5,
      onPress() { this.target.style.zIndex = ++z; this.target.classList.add('is-up'); if (motion) G.to(this.target, { scale: 1.06, duration: 0.25, ease: 'power3.out' }); },
      onDrag() { if (motion) G.to(this.target, { rotation: G.utils.clamp(-18, 18, +this.target.dataset.r + this.deltaX * 0.7), duration: 0.5, ease: 'power3.out', overwrite: 'auto' }); },
      onDragStart() { Sound.tick(); },
      onRelease() { this.target.classList.remove('is-up'); if (motion) G.to(this.target, { scale: 1, duration: 0.5, ease: 'power3.out' }); },
      onThrowComplete() { this.target.dataset.r = Math.round(G.getProperty(this.target, 'rotation')); },
      onClick() { openAt(this.target); },
    });
    if (motion && ST) G.from(prints, { y: -120, opacity: 0, rotation: (n) => +prints[n].dataset.r * 3, duration: 1.1, ease: 'back.out(1.3)', stagger: 0.08, scrollTrigger: { trigger: table, start: 'top 78%', once: true }, onStart: () => Sound.pop() });
  })();

  /* ------------------------------------------------------------ published work: field map + clipping boards */
  (function published() {
    const map = $('#fmap'), cards = $$('.pub-card');
    if (!map && !cards.length) return;
    const place = $('#fr-place'), coordEl = $('#fr-coord');
    const pins = map ? $$('.pin', map) : [];
    const base = pins.find((p) => p.classList.contains('pin-base'));
    let active = null;
    const say = (pin) => {
      const p = pin || base;
      if (!p) return;
      if (place) place.textContent = p.dataset.place;
      morph(coordEl, p.dataset.coord);
    };
    const activate = (card) => {
      active = (card && pins.find((p) => p.dataset.pin === card.dataset.pin)) || null;
      cards.forEach((c) => c.classList.toggle('is-current', c === card));
      pins.forEach((p) => p.classList.toggle('is-active', p === active));
      say(active);
    };
    pins.forEach((p) => {
      p.addEventListener('pointerenter', () => { say(p); Sound.tick(); });
      p.addEventListener('pointerleave', () => say(active));
      p.addEventListener('focus', () => say(p));
      p.addEventListener('blur', () => say(active));
    });
    // draw the map once it is properly in view
    if (map) {
      if (!motion || !('IntersectionObserver' in window)) map.classList.add('is-drawn');
      else {
        const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { map.classList.add('is-drawn'); io.disconnect(); } }, { threshold: 0.4 });
        io.observe(map);
        new IntersectionObserver(([en]) => map.classList.toggle('is-live', en.isIntersecting)).observe(map); // pins only pulse on screen
        watch.observe(coordEl);
      }
    }
    // the card on top of the stack lights its pin
    if (ST) cards.forEach((card, k) => {
      ST.create({ trigger: card, start: 'top 55%', onEnter: () => activate(card), onLeaveBack: () => activate(cards[k - 1] || null) });
    });
    // clippings lie at different heights on the light table, so they drift apart as the pointer moves
    if (fine && motion) $$('.pub-board').forEach((b) => {
      b.addEventListener('pointermove', (e) => {
        if (scrolling()) return;
        const r = b.getBoundingClientRect();
        b.style.setProperty('--px', ((e.clientX - r.left) / r.width - 0.5).toFixed(3));
        b.style.setProperty('--py', ((e.clientY - r.top) / r.height - 0.5).toFixed(3));
      });
      b.addEventListener('pointerleave', () => { b.style.setProperty('--px', 0); b.style.setProperty('--py', 0); });
    });
    // pieces drop onto the board the first time it comes up
    if (motion && ST) $$('.pub-board').forEach((b) => {
      $$('.pub-piece', b).forEach((p, n) => p.style.setProperty('--n', n));
      b.classList.add('is-set');
      ST.create({ trigger: b, start: 'top 78%', once: true, onEnter: () => b.classList.add('is-in') });
    });
  })();

  /* ------------------------------------------------------------ experience */
  (function roles() {
    $$('.role').forEach((role) => {
      const btn = $('.role-row', role);
      btn.addEventListener('click', () => { const open = !role.classList.contains('is-open'); role.classList.toggle('is-open', open); btn.setAttribute('aria-expanded', String(open)); Sound.click(); });
    });
    if (!fine || !motion || !$('#peek') || !$('.role[data-peek]')) return;
    const peek = $('#peek'), pimg = $('img', peek);
    const qx = G.quickTo(peek, 'x', { duration: 0.55, ease: 'power3.out' }), qy = G.quickTo(peek, 'y', { duration: 0.55, ease: 'power3.out' }), qr = G.quickTo(peek, 'rotation', { duration: 0.8, ease: 'power3.out' });
    let lastX = 0;
    $$('.role').forEach((role) => {
      role.addEventListener('pointerenter', (e) => {
        if (pimg.getAttribute('src') !== role.dataset.peek) pimg.src = role.dataset.peek;
        G.set(peek, { x: e.clientX, y: e.clientY });
        G.to(peek, { autoAlpha: 1, scale: 1, duration: 0.35, ease: 'power3.out', overwrite: 'auto' });
      });
      role.addEventListener('pointerleave', () => G.to(peek, { autoAlpha: 0, scale: 0.85, duration: 0.25, ease: 'power2.out', overwrite: 'auto' }));
    });
    G.set(peek, { scale: 0.85 });
    $('.roles').addEventListener('pointermove', (e) => { qx(e.clientX); qy(e.clientY); qr(G.utils.clamp(-10, 10, (e.clientX - lastX) * 0.6)); lastX = e.clientX; });
  })();

  /* ------------------------------------------------------------ copy email */
  $$('[data-copy]').forEach((b) => b.addEventListener('click', async () => {
    let ok = false;
    try { await navigator.clipboard.writeText(b.dataset.copy); ok = true; } catch (err) { ok = false; }
    if (!ok) { const r = document.createRange(); r.selectNodeContents(b.previousElementSibling); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }
    b.textContent = ok ? 'Copied' : 'Selected, press Ctrl+C';
    Sound.beep();
    clearTimeout(b._t); b._t = setTimeout(() => { b.textContent = 'Copy'; }, 2000);
  }));

  /* ------------------------------------------------------------ quick jump palette (opens instantly on purpose) */
  const Pal = (() => {
    const el = $('#palette'), input = $('#pal-input'), list = $('#pal-list');
    let items = [], sel = 0, lastFocus = null;
    const all = () => [
      ...data.sections.map(([id, t]) => ({ label: t, hint: 'Section', run: () => scrollToTarget('#' + id) })),
      ...data.stories.map((s) => ({ label: s.title, hint: 'Story', run: () => { location.hash = s.id; } })),
      ...(data.published || []).map((s) => ({ label: s.title, hint: s.place, run: () => scrollToTarget('#' + s.id) })),
      ...$$('[data-copy]').map((b) => ({ label: 'Copy email address', hint: b.dataset.copy, run: () => b.click() })),
      { label: Sound.on ? 'Turn sound off' : 'Turn sound on', hint: 'Action', run: toggleSound },
      ...(data.sheet.length ? [{ label: 'Open a random photograph', hint: 'Action', run: () => LB.open(data.sheet, Math.floor(Math.random() * data.sheet.length), null) }] : []),
    ];
    function render() {
      const q = input.value.trim().toLowerCase();
      items = all().filter((it) => !q || it.label.toLowerCase().includes(q) || it.hint.toLowerCase().includes(q));
      sel = 0;
      list.innerHTML = items.length
        ? items.map((it, k) => `<li role="option" id="pal-${k}" aria-selected="${k === 0}">${esc(it.label)}<span>${esc(it.hint)}</span></li>`).join('')
        : '<li class="pal-empty" role="option" aria-disabled="true" aria-selected="false">Nothing matches. Try Isiolo, design or contact.</li>';
      input.setAttribute('aria-activedescendant', items.length ? 'pal-0' : '');
    }
    function select(k) {
      if (!items.length) return;
      sel = (k + items.length) % items.length;
      $$('li[role=option]', list).forEach((li, n) => li.setAttribute('aria-selected', String(n === sel)));
      input.setAttribute('aria-activedescendant', 'pal-' + sel);
      $('#pal-' + sel)?.scrollIntoView({ block: 'nearest' });
    }
    function open() { if (!el.hidden) return; lastFocus = document.activeElement; el.hidden = false; input.value = ''; render(); input.focus(); lock(true); }
    function close(restore = true) { if (el.hidden) return; el.hidden = true; if (!Story.current && !LB.isOpen) lock(false); if (restore) lastFocus?.focus?.({ preventScroll: true }); }
    function run(k) { const it = items[k]; if (!it) return; close(false); it.run(); }
    input.addEventListener('input', render);
    input.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown') { e.preventDefault(); select(sel + 1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); select(sel - 1); }
      else if (e.key === 'Enter') { e.preventDefault(); run(sel); }
      else if (e.key === 'Escape') { e.preventDefault(); close(); }
      else if (e.key === 'Tab') e.preventDefault();
    });
    list.addEventListener('click', (e) => { const li = e.target.closest('li[id^="pal-"]'); if (li) run(+li.id.slice(4)); });
    list.addEventListener('pointermove', (e) => { const li = e.target.closest('li[id^="pal-"]'); if (li && +li.id.slice(4) !== sel) select(+li.id.slice(4)); });
    el.addEventListener('click', (e) => { if (e.target === el) close(); });
    $('#palette-open').addEventListener('click', open);
    return { open, close, get isOpen() { return !el.hidden; } };
  })();

  /* ------------------------------------------------------------ keyboard */
  const typing = (e) => /input|textarea|select/i.test(e.target.tagName) || e.target.isContentEditable;
  document.addEventListener('keydown', (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); Pal.isOpen ? Pal.close() : Pal.open(); return; }
    if (Pal.isOpen) return;
    if (LB.isOpen) {
      if (e.key === 'Escape') LB.close();
      else if (e.key === 'ArrowRight') LB.show(1);
      else if (e.key === 'ArrowLeft') LB.show(-1);
      else trap(LB.el, e);
      return;
    }
    if (Story.current) { if (e.key === 'Escape') Story.close(false); else trap(Story.layer, e); return; }
    if (menuOpen && e.key === 'Escape') { setMenu(false); menuBtn.focus(); return; }
    if (e.key === '/' && !typing(e)) { e.preventDefault(); Pal.open(); }
  });

  /* ------------------------------------------------------------ pointer label + magnetic buttons */
  if (fine) {
    const lab = $('#cursor-label');
    let cx = -200, cy = -200, lx = -200, ly = -200, on = false, until = 0;
    document.addEventListener('pointermove', (e) => { cx = e.clientX; cy = e.clientY; }, { passive: true });
    document.addEventListener('pointerover', (e) => {
      const t = e.target.closest('[data-cursor]');
      if (t && !t.closest('.is-dragging')) { if (lab.textContent !== t.dataset.cursor) lab.textContent = t.dataset.cursor; if (!on) { lx = cx; ly = cy; } lab.classList.add('is-on'); on = true; }
      else if (on) { lab.classList.remove('is-on'); on = false; until = performance.now() + 250; }
    });
    const follow = () => {
      if (!on && performance.now() > until) return;
      const k = motion ? 0.28 : 1;
      lx += (cx - lx) * k; ly += (cy - ly) * k;
      lab.style.transform = `translate3d(${lx + 16}px, ${ly + 18}px, 0)`;
    };
    if (G) G.ticker.add(follow);
    if (motion) $$('[data-magnet]').forEach((el) => {
      const qx = G.quickTo(el, 'x', { duration: 0.5, ease: 'power3.out' }), qy = G.quickTo(el, 'y', { duration: 0.5, ease: 'power3.out' });
      el.addEventListener('pointermove', (e) => { const r = el.getBoundingClientRect(); qx((e.clientX - r.left - r.width / 2) * 0.22); qy((e.clientY - r.top - r.height / 2) * 0.32); });
      el.addEventListener('pointerleave', () => { qx(0); qy(0); });
    });
  }

  /* ------------------------------------------------------------ start */
  renderSound();
  setupReveals();
  setupStacks();
  runIntro().then(() => {
    const id = location.hash.slice(1);
    if (Story.has(id)) Story.open(id, null);
    else if (id && $('#' + CSS.escape(id))) scrollToTarget('#' + id);
  });
  addEventListener('load', () => { if (ST) ST.refresh(); });
}
