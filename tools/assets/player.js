/* Shared podcast player logic. Each topic page sets window.TOPIC = {key, slug, title, category, prev, next}. */
(function () {
  const T = window.TOPIC;
  const K = T.key;                       // storage prefix, e.g. "ffp"
  const store = {
    get(k, d) { try { const v = localStorage.getItem(K + ':' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(K + ':' + k, JSON.stringify(v)); } catch (e) {} },
  };
  const $ = s => document.querySelector(s);
  const audio = $('#audio');
  const segs = Array.from(document.querySelectorAll('.seg'));
  const starts = segs.map(s => parseFloat(s.dataset.t));
  const fmt = t => { t = Math.max(0, t || 0); const m = Math.floor(t / 60), s = Math.floor(t % 60); return m + ':' + String(s).padStart(2, '0'); };

  /* ---------- tabs ---------- */
  document.querySelectorAll('.tab').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(x => x.classList.toggle('on', x === b));
    document.querySelectorAll('.pane').forEach(p => p.hidden = p.id !== b.dataset.pane);
    store.set('tab', b.dataset.pane);
  }));
  const savedTab = store.get('tab', 'pane-qa');
  const tabBtn = document.querySelector('.tab[data-pane="' + savedTab + '"]');
  if (tabBtn) tabBtn.click();

  /* ---------- play / seek ---------- */
  const playBtn = $('#btn-play');
  function setPlayIcon() { playBtn.textContent = audio.paused ? '▶' : '❚❚'; playBtn.title = audio.paused ? 'Play (space)' : 'Pause (space)'; }
  function seekTo(t, play) { audio.currentTime = Math.max(0, t); if (play !== false) audio.play(); }
  function skip(d) { seekTo(Math.min(audio.duration || 1e9, audio.currentTime + d), !audio.paused); }
  playBtn.addEventListener('click', () => audio.paused ? audio.play() : audio.pause());
  $('#btn-back').addEventListener('click', () => skip(-15));
  $('#btn-fwd').addEventListener('click', () => skip(15));
  audio.addEventListener('play', setPlayIcon); audio.addEventListener('pause', setPlayIcon);

  const bar = $('#bar'), barFill = $('#bar-fill'), tCur = $('#t-cur'), tDur = $('#t-dur');
  audio.addEventListener('loadedmetadata', () => { tDur.textContent = fmt(audio.duration); });
  bar.addEventListener('input', () => { if (audio.duration) audio.currentTime = bar.value / 1000 * audio.duration; });

  /* ---------- speed ---------- */
  const speeds = [0.75, 1, 1.25, 1.5, 1.75, 2];
  const spBtn = $('#btn-speed');
  function setSpeed(r) { audio.playbackRate = r; audio.defaultPlaybackRate = r; spBtn.textContent = r + '×'; store.set('speed', r); }
  setSpeed(store.get('speed', 1));
  spBtn.addEventListener('click', () => setSpeed(speeds[(speeds.indexOf(audio.playbackRate) + 1) % speeds.length] || 1));

  /* ---------- transcript sync ---------- */
  let active = null, follow = true, userScrollUntil = 0;
  const followBtn = $('#btn-follow');
  function setFollow(on) { follow = on; followBtn.classList.toggle('on', on); store.set('follow', on); }
  setFollow(store.get('follow', true));
  followBtn.addEventListener('click', () => { setFollow(!follow); if (follow && active) active.scrollIntoView({ block: 'center', behavior: 'smooth' }); });
  const scroller = $('#main');
  ['wheel', 'touchmove'].forEach(ev => scroller.addEventListener(ev, () => { userScrollUntil = Date.now() + 8000; }, { passive: true }));

  function findIdx(t) { let lo = 0, hi = starts.length - 1, r = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (starts[m] <= t + 0.05) { r = m; lo = m + 1; } else hi = m - 1; } return r; }
  function sync(force) {
    const t = audio.currentTime;
    tCur.textContent = fmt(t);
    if (audio.duration) bar.value = Math.round(t / audio.duration * 1000), barFill.style.width = (t / audio.duration * 100) + '%';
    const i = findIdx(t); const el = i >= 0 ? segs[i] : null;
    if (el === active && !force) return;
    if (active) { active.classList.remove('now'); const c = active.closest('.card'); if (c) c.classList.remove('card-now'); }
    active = el;
    if (!el) return;
    el.classList.add('now'); const c = el.closest('.card'); if (c) c.classList.add('card-now');
    $('#caption').textContent = el.textContent;
    if (follow && Date.now() > userScrollUntil && !$('#pane-qa').hidden && !$('#search').value) el.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }
  audio.addEventListener('timeupdate', () => sync(false));
  audio.addEventListener('seeked', () => sync(true));
  segs.forEach(s => s.addEventListener('click', e => {
    const card = s.closest('.card');
    if (card && card.classList.contains('hidden-a') && s.closest('.ans')) return;   // practice mode: first click reveals
    seekTo(parseFloat(s.dataset.t));
  }));

  /* ---------- practice mode (hide answers) ---------- */
  const pracBtn = $('#btn-practice');
  function setPractice(on) {
    pracBtn.classList.toggle('on', on); store.set('practice', on);
    document.querySelectorAll('#pane-qa .card').forEach(c => c.classList.toggle('hidden-a', on));
  }
  setPractice(store.get('practice', false));
  pracBtn.addEventListener('click', () => setPractice(!pracBtn.classList.contains('on')));
  document.querySelectorAll('#pane-qa .ans').forEach(a => a.addEventListener('click', () => a.closest('.card').classList.remove('hidden-a')));

  /* ---------- resume position + listened ---------- */
  const posKey = 'pos:' + T.slug;
  const saved = store.get(posKey, 0);
  const done = store.get('done', {});
  const doneBtn = $('#btn-done');
  function paintDone() { doneBtn.classList.toggle('on', !!done[T.slug]); doneBtn.textContent = done[T.slug] ? '✓ Listened' : 'Mark listened'; }
  paintDone();
  doneBtn.addEventListener('click', () => { if (done[T.slug]) delete done[T.slug]; else done[T.slug] = Date.now(); store.set('done', done); paintDone(); });
  if (saved > 5) {
    const r = $('#resume');
    r.hidden = false; r.querySelector('b').textContent = fmt(saved);
    r.querySelector('.go').addEventListener('click', () => { seekTo(saved); r.hidden = true; });
    r.querySelector('.x').addEventListener('click', () => { r.hidden = true; });
    audio.addEventListener('loadedmetadata', () => { if (audio.currentTime < 1) audio.currentTime = saved; sync(true); }, { once: true });
  }
  let lastSave = 0;
  audio.addEventListener('timeupdate', () => {
    if (Date.now() - lastSave < 4000) return; lastSave = Date.now();
    store.set(posKey, audio.currentTime);
    store.set('last', { slug: T.slug, title: T.title, category: T.category, t: audio.currentTime, at: Date.now() });
    if (audio.duration && audio.currentTime / audio.duration > 0.9 && !done[T.slug]) { done[T.slug] = Date.now(); store.set('done', done); paintDone(); }
  });
  audio.addEventListener('pause', () => store.set(posKey, audio.currentTime));

  /* ---------- autoplay next ---------- */
  const autoBtn = $('#btn-auto');
  function setAuto(on) { autoBtn.classList.toggle('on', on); store.set('autonext', on); }
  setAuto(store.get('autonext', false));
  autoBtn.addEventListener('click', () => setAuto(!autoBtn.classList.contains('on')));
  audio.addEventListener('ended', () => {
    store.set(posKey, 0); done[T.slug] = Date.now(); store.set('done', done); paintDone();
    if (store.get('autonext', false) && T.next) { store.set('autostart', T.next.slug); location.href = T.next.href; }
  });
  if (store.get('autostart', '') === T.slug) { store.set('autostart', ''); audio.play().catch(() => {}); }

  /* ---------- search ---------- */
  const search = $('#search'); let hits = [], hi = 0;
  function runSearch() {
    const q = search.value.trim().toLowerCase();
    segs.forEach(s => s.classList.remove('hit', 'hit-cur')); hits = []; hi = 0;
    $('#hits').textContent = '';
    if (!q) return;
    if ($('#pane-qa').hidden) document.querySelector('.tab[data-pane="pane-qa"]').click();
    hits = segs.filter(s => s.textContent.toLowerCase().includes(q));
    hits.forEach(s => { s.classList.add('hit'); const c = s.closest('.card'); if (c) c.classList.remove('hidden-a'); });
    $('#hits').textContent = hits.length ? '1/' + hits.length : '0';
    if (hits.length) { hits[0].classList.add('hit-cur'); hits[0].scrollIntoView({ block: 'center' }); }
  }
  search.addEventListener('input', runSearch);
  search.addEventListener('keydown', e => {
    if (e.key === 'Enter' && hits.length) {
      hits[hi].classList.remove('hit-cur'); hi = (hi + (e.shiftKey ? hits.length - 1 : 1)) % hits.length;
      hits[hi].classList.add('hit-cur'); hits[hi].scrollIntoView({ block: 'center' }); $('#hits').textContent = (hi + 1) + '/' + hits.length;
    }
    if (e.key === 'Escape') { search.value = ''; runSearch(); search.blur(); }
  });

  /* ---------- keyboard ---------- */
  document.addEventListener('keydown', e => {
    if (e.target.tagName === 'INPUT') return;
    if (e.key === ' ') { e.preventDefault(); audio.paused ? audio.play() : audio.pause(); }
    else if (e.key === 'ArrowLeft') skip(e.shiftKey ? -30 : -5);
    else if (e.key === 'ArrowRight') skip(e.shiftKey ? 30 : 5);
    else if (e.key === '/') { e.preventDefault(); search.focus(); }
    else if (e.key === ']') setSpeed(speeds[Math.min(speeds.indexOf(audio.playbackRate) + 1, speeds.length - 1)]);
    else if (e.key === '[') setSpeed(speeds[Math.max(speeds.indexOf(audio.playbackRate) - 1, 0)]);
    else if (e.key === 'n' && T.next) location.href = T.next.href;
    else if (e.key === 'p' && T.prev) location.href = T.prev.href;
  });

  /* ---------- lock screen / headphone controls ---------- */
  if ('mediaSession' in navigator) {
    navigator.mediaSession.metadata = new MediaMetadata({ title: T.title, artist: T.category, album: T.site });
    const ms = navigator.mediaSession;
    try {
      ms.setActionHandler('play', () => audio.play());
      ms.setActionHandler('pause', () => audio.pause());
      ms.setActionHandler('seekbackward', () => skip(-15));
      ms.setActionHandler('seekforward', () => skip(15));
      ms.setActionHandler('seekto', d => { audio.currentTime = d.seekTime; });
      if (T.prev) ms.setActionHandler('previoustrack', () => { location.href = T.prev.href; });
      if (T.next) ms.setActionHandler('nexttrack', () => { store.set('autostart', T.next.slug); location.href = T.next.href; });
    } catch (e) {}
  }
  setPlayIcon();
})();
