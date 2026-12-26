(() => {
  const html = document.documentElement, $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
  const vues = $$('.vue'), doux = () => matchMedia('(prefers-reduced-motion:reduce)').matches ? 'instant' : 'smooth';
  const plan = $('.plan'), def = $('.def'), av = $('.av'), re = $('.re');
  for (const i of $$('img[data-copie]')) i.src = $(`img[data-piece="${i.dataset.copie}"]`).src;
  let n = 0, saut = null;
  const rang = () => { const i = vues.findIndex(v => v.id === decodeURIComponent(location.hash.slice(1))); return i < 0 ? 0 : i; };
  function montre(i, { bas = false, garde = false, focus = true } = {}) {
    i = Math.max(0, Math.min(vues.length - 1, i));
    html.style.setProperty('--sens', i < n ? '-14px' : '14px');
    vues.forEach((v, k) => v.classList.toggle('on', k === i));
    n = i; saut = null;
    const v = vues[i];
    if (!garde) history.pushState(null, '', '#' + v.id);
    $('.ici span').textContent = v.dataset.lieu;
    $('.rang').textContent = (i + 1) + ' sur ' + vues.length;
    $('.fil').style.transform = `scaleX(${(i + 1) / vues.length})`;
    document.title = v.dataset.lieu + ' : ' + html.dataset.titre;
    re.disabled = i === 0; av.disabled = i === vues.length - 1;
    $$('.plan a').forEach(a => a.toggleAttribute('aria-current', a.hash === '#' + v.dataset.partie || a.hash === '#' + v.id));
    if (def.matches(':popover-open')) def.hidePopover();
    scrollTo({ top: bas ? html.scrollHeight : 0, behavior: 'instant' });
    if (focus) $('h1,h2', v)?.focus({ preventScroll: true });
  }
  /* Écran suivant : le premier bloc pas entièrement visible remonte sous la barre. */
  const blocs = v => $$('h1,h2,h3,p,li,label,figure,summary,.piece,tr', v).filter(e => e.offsetParent && !e.closest('.pas'));
  const pied = () => $('.pas').getBoundingClientRect().top;
  /* Le bas de ce qui se lit : au téléphone, la barre des boutons prend toute la largeur. */
  const bas = () => $('.pas').offsetWidth >= innerWidth - 2 ? pied() : innerHeight;
  const max = () => html.scrollHeight - innerHeight;
  const depuis = () => saut !== null && performance.now() - saut.t < 600 ? saut.y : scrollY;
  const va = y => { y = Math.round(Math.max(0, Math.min(y, max()))); saut = { y, t: performance.now() }; scrollTo({ top: y, behavior: doux() }); };
  function avance() {
    const y0 = depuis(), d = scrollY - y0, h = $('.barre').offsetHeight, v = vues[n];
    const reste = blocs(v).some(e => e.getBoundingClientRect().bottom + d > bas() - 4);
    if (!reste || y0 >= max() - 4) return n < vues.length - 1 && montre(n + 1);
    const vu = innerHeight - h, b = blocs(v).map(e => e.getBoundingClientRect()).filter(r => r.bottom + d > Math.min(pied(), innerHeight) - 4 && r.top + d > h + vu * .35).sort((a, c) => a.top - c.top)[0];
    va(b ? b.top + scrollY - h - 12 : y0 + vu - 90);
  }
  function recule() {
    const y0 = depuis(), h = $('.barre').offsetHeight;
    if (y0 <= 4) return n > 0 && montre(n - 1, { bas: true });
    va(y0 - (innerHeight - h - 90));
  }
  addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.defaultPrevented || plan.open) return;
    const t = e.target, champ = t.closest?.('input,textarea,select,video,[contenteditable]'), bouton = t.closest?.('a,button,summary');
    if (champ && !(champ.type === 'radio' && ['Enter', 'PageDown', 'PageUp'].includes(e.key))) return;
    const tape = e.key === 'Enter' || e.key === ' ';
    if (tape && bouton) return;
    if (e.key === 'ArrowRight' || e.key === 'PageDown' || (tape && !e.shiftKey)) { e.preventDefault(); avance(); }
    else if (e.key === 'ArrowLeft' || e.key === 'PageUp' || (tape && e.shiftKey)) { e.preventDefault(); recule(); }
    else if (e.key === 'Home') { e.preventDefault(); montre(0); }
    else if (e.key === 'End') { e.preventDefault(); montre(vues.length - 1); }
  });
  av.onclick = avance; re.onclick = recule;
  let x0 = null, y0 = 0;
  addEventListener('touchstart', e => { x0 = e.touches.length === 1 ? e.touches[0].clientX : null; y0 = e.touches[0].clientY; }, { passive: true });
  addEventListener('touchend', e => {
    if (x0 === null || plan.open) return;
    const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
    if (Math.abs(dx) > 70 && Math.abs(dx) > 2.5 * Math.abs(dy)) dx < 0 ? n < vues.length - 1 && montre(n + 1) : n > 0 && montre(n - 1);
  }, { passive: true });
  $('.ici').onclick = () => {
    $$('details', plan).forEach(d => { d.open = d.dataset.chapitre === vues[n].dataset.partie; });
    plan.showModal();
    $('[aria-current]', plan)?.scrollIntoView({ block: 'nearest' });
  };
  $('.ferme').onclick = () => plan.close();
  plan.onclick = e => { if (e.target === plan) plan.close(); };
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#"]'), m = e.target.closest('.mot');
    if (a) { const i = vues.findIndex(v => '#' + v.id === a.hash); if (i >= 0) { e.preventDefault(); if (plan.open) plan.close(); montre(i); } }
    if (m) { def.replaceChildren(Object.assign(document.createElement('b'), { textContent: m.dataset.t + '\u00a0: ' }), m.dataset.d); if (!def.matches(':popover-open')) def.showPopover(); }
  });
  /* La diapositive des réponses reprend le choix fait à la question. */
  document.addEventListener('change', e => {
    const c = document.getElementById(e.target.name + '-r');
    if (c) c.textContent = +e.target.value === +c.dataset.b ? 'Votre réponse est juste.' : 'Votre réponse\u00a0: ' + e.target.labels[0].innerText.trim();
  });
  addEventListener('popstate', () => { montre(rang(), { garde: true }); requestAnimationFrame(() => scrollTo({ top: 0, behavior: 'instant' })); });
  html.classList.add('js');
  montre(rang(), { garde: true, focus: false });
})();
