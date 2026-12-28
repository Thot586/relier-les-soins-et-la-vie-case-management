(() => {
  const html = document.documentElement, $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
  const vues = $$('.vue'), saut = $('.saut');
  const plan = $('.plan'), def = $('.def'), av = $('.av'), re = $('.re');
  for (const i of $$('img[data-copie]')) i.src = $(`img[data-piece="${i.dataset.copie}"]`).src;
  let n = 0;
  /* Une adresse vise une vue, ou une entrée dans une vue : un mot, une source. */
  function vise() {
    try { return document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch { return null; }
  }
  const rang = () => Math.max(0, vues.indexOf(vise()?.closest('.vue')));

  /* « Reprendre » : la dernière vue lue de ce cours. Sans mémoire permise, la touche reste « Commencer ». */
  const debut = $('.debut'), premier = debut.hash, cle = 'cours:' + html.dataset.titre;
  function reprise() {
    let id = null;
    try { id = localStorage.getItem(cle); } catch { /* mémoire refusée */ }
    const v = vues.find(x => x.id === id);
    debut.textContent = v ? 'Reprendre' : 'Commencer';
    debut.setAttribute('href', v ? '#' + id : premier);
    v ? debut.setAttribute('aria-label', 'Reprendre\u00a0: ' + v.dataset.lieu) : debut.removeAttribute('aria-label');
  }

  /* L'entrée demandée vient sous la barre, avec une marque qui s'efface. */
  function amene(e, focus) {
    for (let d = e.closest('details'); d; d = d.parentElement.closest('details')) d.open = true;
    e.scrollIntoView({ block: 'start', behavior: 'instant' });
    if (focus) {
      if (e.tabIndex < 0 && !e.matches('summary, button, [tabindex]')) e.tabIndex = -1;
      e.focus({ preventScroll: true });
    }
    e.classList.add('vise'); clearTimeout(e.fin); e.fin = setTimeout(() => e.classList.remove('vise'), 2500);
  }

  function montre(i, { garde = false, focus = true, ancre = null } = {}) {
    i = Math.max(0, Math.min(vues.length - 1, i));
    html.style.setProperty('--sens', i < n ? '-14px' : '14px');
    vues.forEach((v, k) => v.classList.toggle('on', k === i));
    n = i;
    const v = vues[i], partie = v.dataset.partie, ici = ['mots', 'sources'].includes(partie) ? partie : 'accueil';
    /* Pas 2 fois la même adresse : « Retour » resterait sur place. */
    const cible = '#' + (ancre?.id || v.id);
    if (!garde && (location.hash || '#' + vues[0].id) !== cible) history.pushState(null, '', cible);
    /* La page parente : l'ouverture du chapitre pour ses écrans, l'accueil pour le reste. */
    $('.barre-retour').hash = v.id !== partie && !['mots', 'sources'].includes(partie) ? partie : 'accueil';
    partie === 'accueil' ? $('.barre-accueil').setAttribute('aria-current', 'page') : $('.barre-accueil').removeAttribute('aria-current');
    html.dataset.partie = partie;
    saut.setAttribute('href', '#' + v.id);
    const titre = $('h1,h2', v);
    $$('.barre .lieu, .pas .lieu, .plan .lieu').forEach(e => { e.textContent = titre.textContent; });
    $$('.rang').forEach(e => { e.textContent = (i + 1) + ' sur ' + vues.length; });
    $('.fil').style.transform = `scaleX(${(i + 1) / vues.length})`;
    document.title = v.dataset.lieu + ' : ' + html.dataset.titre;
    re.disabled = i === 0; av.disabled = i === vues.length - 1;
    const liensPlan = $$('.plan a');
    const courant = liensPlan.find(a => a.hash === '#' + v.id) || liensPlan.find(a => a.hash === '#' + partie);
    liensPlan.forEach(a => a.removeAttribute('aria-current'));
    courant?.setAttribute('aria-current', 'location');
    $$('.barre nav a').forEach(a => a.hash === '#' + ici ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
    if (!['accueil', 'mots', 'sources'].includes(partie)) try { localStorage.setItem(cle, v.id); } catch { /* mémoire refusée */ }
    /* Cachée, la vue d'accueil mesurait 0 : ecran.js la reprend quand elle revient. */
    if (partie === 'accueil') { reprise(); dispatchEvent(new Event('cours:accueil')); }
    if (def.open) def.close();
    scrollTo({ top: 0, behavior: 'instant' });
    if (ancre && ancre !== v) amene(ancre, focus);
    else if (focus) titre.focus({ preventScroll: true });
  }
  /* Les boutons changent directement de vue. Le clavier laisse d’abord lire le contenu. */
  const fenetre = () => $('dialog[open]');
  const tourne = sens => { if (vues[n + sens]) montre(n + sens); };
  av.onclick = () => tourne(1);
  re.onclick = () => tourne(-1);
  const touches = new Map([
    [' ', 1], ['Enter', 1], ['ArrowRight', 1], ['PageDown', 1],
    ['ArrowLeft', -1], ['PageUp', -1],
  ]);
  function defile(sens) {
    // Mesurer le contenu réellement lisible entre les barres, sans compter le coussin du bas.
    const bas = $('.pas').getBoundingClientRect();
    const haut = $('.barre').getBoundingClientRect();
    const limite = getComputedStyle($('.pas')).position === 'fixed' && bas.height ? bas.top : innerHeight;
    const vue = vues[n];
    const contenu = vue.lastElementChild.getBoundingClientRect();
    const bord = sens > 0 ? contenu.bottom - limite : -scrollY;
    if (sens * bord <= 2) return false;
    const pas = Math.max(1, limite - Math.max(0, haut.bottom) - 48);
    const avant = scrollY;
    scrollBy({ top: sens * Math.min(pas, Math.abs(bord) + 2), behavior: 'instant' });
    return Math.abs(scrollY - avant) > 0.5;
  }
  addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.defaultPrevented || document.querySelector('dialog[open]')) return;
    if (e.target.closest?.('input,textarea,select,video,audio,[contenteditable],a,button,summary,[role="button"],[role="tab"]')) return;
    const sens = e.shiftKey ? (e.key === ' ' ? -1 : 0) : touches.get(e.key);
    if (!sens) return;
    if (defile(sens)) e.preventDefault();
    else if (!e.repeat && vues[n + sens]) {
      e.preventDefault();
      tourne(sens);
    }
  });
  $('.ici').onclick = () => {
    $$('details', plan).forEach(d => { d.open = d.dataset.chapitre === vues[n].dataset.partie; });
    plan.showModal();
    $('[aria-current]', plan)?.scrollIntoView({ block: 'nearest' });
  };
  /* Un clic sur la marge intérieure et un clic sur le voile visent tous deux le dialogue. */
  function surLeVoile(e, dialogue) {
    if (e.target !== dialogue) return false;
    const { left, right, top, bottom } = dialogue.getBoundingClientRect();
    return e.clientX < left || e.clientX > right || e.clientY < top || e.clientY > bottom;
  }
  $$('dialog').forEach(d => {
    $('.fenetre-fermer', d).onclick = () => d.close();
    d.addEventListener('click', e => { if (surLeVoile(e, d)) d.close(); });
  });

  /* La recherche. L'index est lu dans la page à la première ouverture : rien à télécharger, rien à tenir à jour. */
  const cherche = $('.cherche'), champ = $('input', cherche), liste = $('.trouve', cherche), dit = $('.combien', cherche);
  const GROUPES = [['cours', 'Dans le cours'], ['mots', 'Glossaire'], ['sources', 'Sources']];
  let fiches = null, filtre = 'tout';
  const cree = (nom, props, ...dedans) => { const e = Object.assign(document.createElement(nom), props); e.append(...dedans); return e; };
  /* Sans accents ni majuscules, apostrophes égales. Chaque lettre rendue garde sa place dans le texte d'origine. */
  function norme(t) {
    let s = ''; const places = [];
    for (let k = 0; k < t.length; k++) {
      const c = t[k].normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/[’‘ʼ]/g, "'").replace('œ', 'oe').replace('æ', 'ae').replace(/\s/, ' ');
      for (const x of c) { s += x; places.push(k); }
    }
    return [s, places];
  }
  /* Le texte d'une vue, bloc par bloc : un résultat mène au bloc qui contient le mot. */
  function lit(v) {
    const m = new Map(), w = document.createTreeWalker(v, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) {
      const p = t.parentElement;
      if (p.closest('h2,.sur,.src,.droit,.num,.lx-medaillon,.cache')) continue;
      const b = p.closest(':not(.mot,span,b,a,i)');
      m.set(b, (m.get(b) || '') + t.data);
    }
    return [...m].map(([e, x]) => [e, x.trim()]).filter(([, x]) => x);
  }
  function indexe() {
    const fiche = (g, v, el, titre, texte, lieu = '', blocs = null) => ({ g, v, el, titre, texte, lieu, blocs, t: norme(titre)[0], tout: norme(titre + ' ' + lieu + ' ' + texte)[0] });
    const cours = vues.filter(v => !['accueil', 'mots', 'sources', 'bilan'].includes(v.dataset.partie) && !v.matches('.ouv') && !/-(vf|quiz|cloture)(-reponses)?$/.test(v.id)).map(v => {
      const blocs = lit(v);
      return fiche(0, v, v, $('h2', v).textContent, blocs.map(([, x]) => /[.!?…:»]$/.test(x) ? x : x + ' ·').join(' '), v.dataset.lieu, blocs);
    });
    const mots = $$('.gloss > div').map(e => fiche(1, e.closest('.vue'), e, $('dt', e).textContent, $('dd', e).textContent));
    const sources = $$('.refs li').map(e => fiche(2, e.closest('.vue'), e, e.dataset.court, e.firstChild.textContent.trim()));
    return [...cours, ...mots, ...sources];
  }
  /* Les mots trouvés entre <mark>, en texte seul : la saisie n'est jamais lue comme du HTML. */
  function marque(dans, t, mots) {
    const [s, places] = norme(t), pris = new Array(t.length).fill(false);
    for (const m of mots) for (let k = s.indexOf(m); k >= 0; k = s.indexOf(m, k + 1)) pris.fill(true, places[k], places[k + m.length - 1] + 1);
    for (let i = 0, j = 0; i < t.length; i = j) {
      while (j < t.length && pris[j] === pris[i]) j++;
      dans.append(pris[i] ? cree('mark', {}, t.slice(i, j)) : t.slice(i, j));
    }
    return dans;
  }
  function extrait(texte, mots) {
    const [s, places] = norme(texte), trouves = mots.map(m => s.indexOf(m)).filter(k => k >= 0);
    const la = trouves.length ? places[Math.min(...trouves)] : 0;
    let a = Math.max(0, la - 50), b = Math.min(texte.length, a + 160);
    if (a) a = texte.lastIndexOf(' ', a) + 1;
    if (b < texte.length) b = Math.max(texte.lastIndexOf(' ', b), la + 1);
    const e = marque(cree('span', { className: 'extrait' }), texte.slice(a, b), mots);
    if (a) e.prepend('… ');
    if (b < texte.length) e.append(' …');
    return e;
  }
  function lien(f, mots) {
    const a = cree('a', { href: '#' + (f.el.id || f.v.id) }, marque(cree('b', {}), f.titre, mots));
    if (f.lieu) a.append(cree('span', { className: 'chap' }, f.lieu));
    a.append(extrait(f.texte, mots));
    a.fiche = f; a.mots = mots;
    return cree('li', {}, a);
  }
  function trouve() {
    const saisie = champ.value.trim(), mots = norme(saisie)[0].split(' ').filter(Boolean);
    $$('[data-filtre]', cherche).forEach(b => b.matches('.filtres *') && b.setAttribute('aria-pressed', b.dataset.filtre === filtre));
    liste.replaceChildren(); liste.scrollTop = 0; dit.textContent = '';
    if (!mots.length) {
      /* Champ vide : de quoi partir sans écrire. */
      const g = Math.max(1, GROUPES.findIndex(([k]) => k === filtre));
      const courts = fiches.filter(f => f.g === (filtre === 'cours' ? 0 : g)).map(f => { const a = cree('a', { href: '#' + (f.el.id || f.v.id) }, f.titre); a.fiche = f; a.mots = []; return cree('li', {}, a); });
      liste.append(cree('h3', {}, filtre === 'cours' ? GROUPES[0][1] : GROUPES[g][1]), cree('ul', { className: 'courts' }, ...courts));
      return;
    }
    let total = 0;
    GROUPES.forEach(([k, nom], g) => {
      if (filtre !== 'tout' && filtre !== k) return;
      const r = fiches.filter(f => f.g === g && mots.every(m => f.tout.includes(m)));
      if (!r.length) return;
      /* Le titre trouvé passe devant. */
      const poids = f => mots.every(m => f.t.includes(m)) ? 0 : mots.some(m => f.t.includes(m)) ? 1 : 2;
      r.sort((a, b) => poids(a) - poids(b));
      total += r.length;
      liste.append(cree('h3', {}, nom), cree('ul', {}, ...(filtre === 'tout' ? r.slice(0, 6) : r).map(f => lien(f, mots))));
      if (filtre === 'tout' && r.length > 6) {
        const b = cree('button', { type: 'button', className: 'lx-touche lx-touche--petite tous' }, 'Voir les ' + r.length);
        b.dataset.filtre = k;
        liste.append(b);
      }
    });
    dit.textContent = total ? total + (total > 1 ? ' résultats' : ' résultat') : `Aucun résultat pour «\u00a0${saisie}\u00a0».`;
  }
  function ouvre(ou) {
    fiches ||= indexe();
    filtre = ou;
    cherche.showModal();
    trouve();
    champ.focus(); champ.select();
  }
  $$('[data-cherche]').forEach(b => { b.onclick = () => ouvre(b.dataset.cherche); });
  champ.oninput = trouve;
  cherche.addEventListener('keydown', e => {
    if (e.key === 'Escape') { e.preventDefault(); cherche.close(); }
    else if (e.key === 'Enter' && e.target === champ) { e.preventDefault(); if (champ.value.trim()) $('a', liste)?.click(); }
  });
  cherche.addEventListener('click', e => {
    const b = e.target.closest('[data-filtre]'), a = e.target.closest('a');
    if (b) {
      filtre = b.dataset.filtre; trouve();
      /* La touche « Voir les » disparaît : le focus passe au premier résultat de plus. */
      if (b.matches('.tous')) $$('a', liste)[6]?.focus();
    }
    if (!a) return;
    e.preventDefault();
    const f = a.fiche, bloc = f.blocs && a.mots.length ? f.blocs.find(([, x]) => a.mots.some(m => norme(x)[0].includes(m))) : null;
    cherche.close();
    montre(vues.indexOf(f.v), { ancre: bloc ? bloc[0] : f.el });
  });

  document.addEventListener('click', e => {
    if (e.defaultPrevented) return;
    /* « Retour » est au socle (naviguer.js). */
    const a = e.target.closest('a[href^="#"]:not(.barre-retour)'), m = e.target.closest('.mot');
    if (a && !e.altKey && !e.ctrlKey && !e.metaKey && !e.shiftKey) {
      if (a === saut) {
        e.preventDefault();
        scrollTo({ top: 0, behavior: 'instant' });
        $('h1,h2', vues[n]).focus({ preventScroll: true });
        return;
      }
      const c = document.getElementById(a.hash.slice(1)), v = c?.closest('.vue');
      if (v) { e.preventDefault(); if (plan.open) plan.close(); montre(vues.indexOf(v), { ancre: c }); }
    }
    if (m) {
      $('#def-mot').textContent = m.dataset.t;
      $('#def-sens').textContent = m.dataset.d;
      // Certains navigateurs ne donnent pas le focus aux boutons au toucher.
      m.focus({ preventScroll: true });
      def.showModal();
    }
  });
  /* La diapositive des réponses reprend le choix fait à la question. */
  document.addEventListener('change', e => {
    const c = document.getElementById(e.target.name + '-r');
    if (c) c.textContent = +e.target.value === +c.dataset.b ? 'Votre réponse est juste.' : 'Votre réponse\u00a0: ' + e.target.labels[0].innerText.trim();
  });
  addEventListener('popstate', () => {
    fenetre()?.close();
    montre(rang(), { garde: true, ancre: vise() });
  });
  /* La place du pied se compte avec le texte affiché, y compris si sa taille change sans redimensionnement. */
  const pas = $('.pas');
  function reglePas() {
    const corps = parseFloat(getComputedStyle(html).fontSize);
    html.toggleAttribute('data-pas-libre', innerWidth <= 22 * corps);
  }
  if ('ResizeObserver' in window) new ResizeObserver(reglePas).observe(pas);
  addEventListener('resize', reglePas);
  html.classList.add('js');
  reglePas();
  montre(rang(), { garde: true, focus: false });
  addEventListener('load', () => requestAnimationFrame(() => { const c = vise(); if (c && c !== vues[n]) amene(c); }));
})();
