/* Learnova demo front-end: plain JS, no build step. */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const body = document.body;
  const itemId = body.dataset.itemId;
  const api = async (url, data, method = 'POST', extraHeaders = {}) => {
    let r;
    try { r = await fetch(url, {
      method, headers: { 'Content-Type': 'application/json', ...extraHeaders },
      body: data ? JSON.stringify(data) : undefined,
    }); } catch { throw new Error('We could not complete this action. Please try again.'); }
    let payload = null;
    try { payload = r.status === 204 ? null : await r.json(); }
    catch { throw new Error('We could not complete this action. Please try again.'); }
    if (!r.ok) {
      const err = new Error(r.status >= 500 ? 'We could not complete this action. Please try again.' : (payload.error || 'Please check the form.'));
      err.data = payload; throw err;
    }
    return { ok: true, status: r.status, data: payload };
  };
  const showError = (err) => {
    const host = $('.overlay:not([hidden]) .dialog') || $('main');
    let alert = $('[data-action-error]', host);
    if (!alert) { alert = document.createElement('p'); alert.setAttribute('role', 'alert'); alert.dataset.actionError = ''; alert.className = 'error'; host.prepend(alert); }
    alert.textContent = err.message || 'We could not complete this action. Please try again.';
    alert.hidden = false;
    alert.scrollIntoView({ block: 'nearest' });
  };
  const invokeAction = async (el, opt) => {
    const name = el.dataset.action;
    const asyncAction = ['register', 'wishlist', 'grant_play', 'confirm_credits_ok', 'pay'].includes(name);
    if (el.dataset.pending === 'true') return;
    $$('[data-action-error]').forEach((alert) => { alert.hidden = true; });
    if (asyncAction) { el.dataset.pending = 'true'; el.disabled = true; el.setAttribute('aria-busy', 'true'); }
    try { await actions[name](el, opt); }
    catch (err) { showError(err); }
    finally {
      if (asyncAction && el.isConnected) {
        el.dataset.pending = 'false'; el.removeAttribute('aria-busy');
        if (el.textContent !== 'Reserved') el.disabled = false;
      }
    }
  };
  const startCheckout = (href) => { sessionStorage.setItem('learnova-checkout-key', crypto.randomUUID()); location.href = href; };

  // Timer format: "1d 02:03:04", or "02:03:04" when less than a day is left.
  const fmtTimer = (ms) => {
    const s = Math.max(0, Math.floor(ms / 1000));
    const d = Math.floor(s / 86400);
    const p = (n) => String(n).padStart(2, '0');
    const hms = `${p(Math.floor((s % 86400) / 3600))}:${p(Math.floor((s % 3600) / 60))}:${p(s % 60)}`;
    return d ? `${d}d ${hms}` : hms;
  };

  /* ---------------- dialogs ---------------- */
  const dialogOrigins = new WeakMap();
  const focusable = (d) => $$('button:not(:disabled), input:not(:disabled), a[href], [tabindex="0"]', d).filter((el) => !el.closest('[hidden]'));
  const setBackground = (inert) => $$('header, main, footer, #pinned').forEach((el) => { el.inert = inert; });
  const openDialog = (id) => {
    const d = document.getElementById(id); if (!d) return;
    dialogOrigins.set(d, document.activeElement);
    d.hidden = false; setBackground(true); focusable(d)[0]?.focus();
  };
  const closeDialog = (d) => {
    if (d.hidden) return;
    d.hidden = true; setBackground(false);
    const origin = dialogOrigins.get(d);
    if (origin?.isConnected && !origin.disabled) origin.focus();
    d.dispatchEvent(new Event('closed'));
  };
  document.addEventListener('keydown', (e) => {
    const d = $('.overlay:not([hidden])'); if (!d) return;
    if (e.key === 'Escape') { e.preventDefault(); closeDialog(d); }
    if (e.key === 'Tab') {
      const nodes = focusable(d), first = nodes[0], last = nodes[nodes.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last?.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first?.focus(); }
    }
  });

  /* ---------------- tabs & counter ---------------- */
  const activateTab = (tab) => {
    $$('[role=tab]').forEach((t) => { t.setAttribute('aria-selected', String(t === tab)); t.tabIndex = t === tab ? 0 : -1; });
    $$('[role=tabpanel]').forEach((p) => { p.hidden = p.id !== tab.getAttribute('aria-controls'); });
    syncPinned();
  };
  $$('[role=tab]').forEach((tab) => {
    tab.tabIndex = tab.getAttribute('aria-selected') === 'true' ? 0 : -1;
    tab.addEventListener('click', () => activateTab(tab));
    tab.addEventListener('keydown', (e) => {
      const tabs = $$('[role=tab]'), index = tabs.indexOf(tab);
      const next = { ArrowRight: (index + 1) % tabs.length, ArrowLeft: (index - 1 + tabs.length) % tabs.length, Home: 0, End: tabs.length - 1 }[e.key];
      if (next !== undefined) { e.preventDefault(); activateTab(tabs[next]); tabs[next].focus(); }
    });
  });
  $$('[data-qty]').forEach((b) => b.addEventListener('click', () => {
    const input = b.parentElement.querySelector('[data-qty-input]');
    input.value = Math.min(10, Math.max(1, Number(input.value) + Number(b.dataset.qty)));
  }));

  /* ---------------- wishlist ---------------- */
  const markInWishlist = () => {
    $$('button[data-wishlist-btn]').forEach((b) => {
      const a = document.createElement('a');
      a.href = '/wishlist'; a.className = 'btn btn-danger-plain'; a.textContent = 'In wishlist';
      a.dataset.variant = 'danger-plain'; a.setAttribute('data-wishlist-btn', '');
      b.replaceWith(a);
    });
    $$('[data-heart]').forEach((h) => { h.setAttribute('aria-pressed', 'true'); h.setAttribute('aria-label', 'In wishlist'); });
  };

  /* ---------------- lead forms ---------------- */
  const openLead = (form, title) => {
    const d = $('#lead-popup');
    d.querySelector('[name=form]').value = form;
    $('#lead-title').textContent = title;
    d.querySelector('form').hidden = false;
    d.querySelector('[data-lead-success]').hidden = true;
    openDialog('lead-popup');
  };
  $$('[data-lead-form]').forEach((f) => f.addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(f);
    $$('[data-error]', f).forEach((p) => { p.textContent = ''; });
    const submit = f.querySelector('[type=submit]');
    if (submit.disabled) return;
    submit.disabled = true;
    try {
      await api('/api/leads', { form: f.dataset.form || fd.get('form'), item_id: itemId, name: fd.get('name'), email: fd.get('email') });
      f.hidden = true; f.parentElement.querySelector('[data-lead-success]').hidden = false;
    } catch (err) {
      if (err.data?.errors) Object.entries(err.data.errors).forEach(([k, v]) => {
        const p = f.querySelector(`[data-error=${k}]`); if (p) p.textContent = v;
      });
      else showError(err);
    } finally { submit.disabled = false; }
  }));

  /* ---------------- actions ---------------- */
  const CONFIRMATION_AUTOCLOSE_MS = 12000;
  const tariffCheckout = (opt) => `/checkout?item=tariff:${body.dataset.tariff}`
    + `&return_to=${encodeURIComponent(location.pathname)}${body.dataset.page === 'seminar' ? `&context=${encodeURIComponent(itemId)}` : ''}${opt ? `&option=${encodeURIComponent(opt)}` : ''}`;
  const actions = {
    catalog: () => {
      const base = body.dataset.page === 'seminar' ? '/catalog/in-person' : '/catalog/online';
      location.href = `${base}?category=${encodeURIComponent(body.dataset.category)}`;
    },
    waiting_list: () => openLead('waiting_list', 'Join the waiting list'),
    installments: () => openLead('installments_lead', 'Pay in installments'),
    wishlist: (el) => (el.matches('[data-heart][aria-pressed=true]')
      ? (location.href = '/wishlist')
      : api('/api/wishlist', { item_id: itemId }).then((r) => r.ok && markInWishlist())),
    register: async (el, opt) => {
      const r = await api(`/api/seminars/${itemId}/register`, { option_id: opt || null });
      if (!r.ok) return;
      el.disabled = true; el.textContent = 'Reserved';
      const dlg = $('#confirmation-popup');
      const timer = setTimeout(() => closeDialog(dlg), CONFIRMATION_AUTOCLOSE_MS);
      dlg.addEventListener('closed', () => { clearTimeout(timer); openDialog('attendee-popup'); }, { once: true });
      openDialog('confirmation-popup');
    },
    buy_now: (el, opt) => {
      const qty = $('[data-qty-input]').value;
      startCheckout(`/checkout?item=seminar:${itemId}&qty=${qty}${opt ? `&option=${opt}` : ''}`);
    },
    get_tariff: (el, opt) => startCheckout(tariffCheckout(opt)),
    checkout_tariff: () => startCheckout(tariffCheckout()),
    tariffs_popup: () => openDialog('tariffs-popup'),
    anchor_price: () => {
      history.replaceState(null, '', '#price-block');
      $('#price-block').scrollIntoView();
      $('#price-block').focus({ preventScroll: true });
    },
    play: () => { location.href = body.dataset.playHref; },
    grant_play: async () => {
      const mode = ['trial_offer_web', 'trial_offer_app'].includes(body.dataset.case) ? 'trial_48h' : 'auto';
      const r = await api(`/api/online/${itemId}/access`, { mode });
      if (r.ok) location.href = body.dataset.playHref;
    },
    confirm_credits: () => openDialog('confirm-access-popup'),
    confirm_credits_ok: async () => {
      const r = await api(`/api/online/${itemId}/access`, { mode: 'credits' });
      if (r.ok) location.href = body.dataset.playHref;
    },
    preview: () => openDialog('preview-popup'),
    pay: async () => {
      const q = new URLSearchParams(location.search);
      const item = q.get('item');
      let key = sessionStorage.getItem('learnova-checkout-key');
      if (!key) { key = crypto.randomUUID(); sessionStorage.setItem('learnova-checkout-key', key); }
      const r = await api('/api/checkout', { item, qty: Number(q.get('qty') || 1), option: q.get('option'), context: q.get('context') }, 'POST', { 'Idempotency-Key': key });
      if (!r.ok) return;
      if (item.startsWith('tariff:') && /^\/(seminars|online)\/[A-Za-z0-9_-]+$/.test(q.get('return_to') || '')) location.href = `${q.get('return_to')}?paid=tariff`;
      else $('[data-testid=order-success]').hidden = false;
    },
  };

  let pending = null;
  document.addEventListener('click', (e) => {
    const close = e.target.closest('.overlay .close, .overlay [data-close]');
    if (close) { closeDialog(close.closest('.overlay')); return; }
    const confirm = e.target.closest('[data-options-confirm]');
    if (confirm) {
      const opt = $('input[name=attendance-option]:checked').value;
      closeDialog($('#options-popup'));
      invokeAction(pending, opt);
      return;
    }
    const el = e.target.closest('[data-action]');
    if (!el || !actions[el.dataset.action]) return;
    if (el.hasAttribute('data-needs-option')) {
      pending = el;
      const membership = ['register', 'get_tariff'].includes(el.dataset.action);
      $$('input[name=attendance-option]').forEach((radio) => { radio.disabled = membership && radio.dataset.membershipIncluded !== 'true'; });
      const chosen = $('input[name=attendance-option]:checked');
      if (!chosen || chosen.disabled) $('input[name=attendance-option]:not(:disabled)')?.click();
      $('[data-options-confirm]').textContent = el.textContent.trim();
      openDialog('options-popup');
      return;
    }
    invokeAction(el);
  });

  /* ---------------- pinned control (mobile / App mode) ---------------- */
  const pinned = $('#pinned');
  const mobile = window.matchMedia('(max-width: 768px)');
  const mainControl = () => $$('[data-main-control]').find((b) => !b.closest('[hidden]'));

  function syncPinned() {
    if (!pinned) return;
    const m = mainControl();
    const proxy = pinned.querySelector('[data-pinned-proxy]');
    const timer = pinned.querySelector('[data-testid=pinned-timer]');
    proxy.hidden = !m;
    if (m) {
      proxy.textContent = m.textContent.trim();
      proxy.className = m.className;
      proxy.dataset.variant = m.dataset.variant;
    }
    timer.hidden = !(m && m.dataset.timerEnds);
    if (!timer.hidden) timer.querySelector('[data-pct]').textContent = `-${m.dataset.timerPct}%`;
    updatePinnedVisibility();
    tick();
  }

  function updatePinnedVisibility() {
    if (!pinned) return;
    const m = mainControl();
    let offscreen = true;
    if (m) {
      const r = m.getBoundingClientRect();
      const visibleTop = Math.max(0, $('header')?.getBoundingClientRect().bottom || 0);
      offscreen = r.bottom <= visibleTop || r.top >= window.innerHeight;
    }
    pinned.hidden = !(mobile.matches && offscreen);
  }

  if (pinned) {
    pinned.querySelector('[data-pinned-proxy]').addEventListener('click', () => mainControl()?.click());
    window.addEventListener('scroll', updatePinnedVisibility, { passive: true });
    window.addEventListener('resize', updatePinnedVisibility);
  }

  /* ---------------- countdowns ---------------- */
  function tick() {
    const now = Date.now();
    $$('[data-countdown-to]').forEach((el) => {
      el.querySelector('[data-left]').textContent = fmtTimer(Date.parse(el.dataset.countdownTo) - now);
    });
    const m = pinned && mainControl();
    $$('[data-promotion-ends]').forEach((el) => {
      const end = el.dataset.promotionEnds;
      const key = `learnova-expired:${location.pathname}:${end}`;
      if (Date.parse(end) <= now && !sessionStorage.getItem(key)) { sessionStorage.setItem(key, 'true'); location.reload(); }
    });
    if (m && m.dataset.timerEnds) {
      pinned.querySelector('[data-left]').textContent = fmtTimer(Date.parse(m.dataset.timerEnds) - now);
    }
  }
  const visibleDialog = $('.overlay:not([hidden])');
  if (visibleDialog) openDialog(visibleDialog.id);
  syncPinned();
  tick();
  setInterval(tick, 1000);
})();
