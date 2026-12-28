// Source commune : fenohasina-socle/outils/diaporama/lecture.js.
// Le générateur du cours l'inclut dans la page autonome, sans dépendance réseau.
function lecteurDuCours(vues, montre) {
  const cherche = selecteur => document.querySelector(selecteur);
  const barre = cherche('.barre'), pied = cherche('.pas'), debut = cherche('.debut');
  const avant = cherche('.av'), arriere = cherche('.re'), projection = cherche('.projection input');
  const cle = 'cours:' + document.documentElement.dataset.titre;
  const premier = debut.hash;
  const blocs = 'h1,h2,h3,p,fieldset,legend,label,li,dt,dd,summary,tr,figure,.carte,.gloss > div';
  let numero = 0, attente, actif = false;
  const vue = () => vues[numero];
  const memorisable = () => !['accueil', 'sources', 'mots'].includes(vue().dataset.partie);
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';

  // Les barres libérées au zoom ou en paysage quittent la zone de lecture.
  function limites() {
    const haut = ['sticky', 'fixed'].includes(getComputedStyle(barre).position) ? Math.max(0, barre.getBoundingClientRect().bottom) : 0;
    const fixe = getComputedStyle(pied).position === 'fixed' && pied.offsetHeight;
    const bas = fixe ? pied.getBoundingClientRect().top : innerHeight;
    const reste = vue().lastElementChild.getBoundingClientRect().bottom - bas;
    const disponible = document.documentElement.scrollHeight - innerHeight - scrollY;
    return { haut, bas, fixe, suite: reste > 2 && disponible > 1, remonte: scrollY > 1 };
  }

  function libelles() {
    const { suite, remonte, fixe } = limites();
    const direct = projection.checked;
    const corrige = vues[numero + 1]?.id === vue().id + '-reponses';
    const texte = !direct && suite ? 'Écran suivant' : corrige ? 'Voir le corrigé' : 'Diapo suivante';
    const etiquette = avant.querySelector('span');
    if (etiquette.textContent !== texte) etiquette.textContent = texte;
    avant.disabled = !vues[numero + 1] && (direct || !suite);
    arriere.disabled = !numero && (direct || !remonte);
    arriere.setAttribute('aria-label', !direct && fixe && remonte ? 'Précédent (écran)' : 'Précédent (diapo)');
  }

  // Au changement de format, garder le bloc lu plutôt qu'une cote devenue fausse.
  function position() {
    const { haut } = limites();
    const elements = [...vue().querySelectorAll(blocs)];
    const index = scrollY > 1 ? elements.findIndex(e => e.getBoundingClientRect().bottom > haut + 1) : -1;
    const rect = elements[index]?.getBoundingClientRect();
    const ouverts = [...vue().querySelectorAll('details')].flatMap((d, k) => d.open ? [k] : []);
    return { id: vue().id, y: scrollY, largeur: innerWidth, hauteur: vue().offsetHeight, index,
      decalage: rect ? Math.max(0, haut - rect.top) : 0, ouverts };
  }

  function memorise() {
    clearTimeout(attente);
    if (!actif) return;
    const point = position();
    // L'historique de l'onglet et la reprise depuis l'accueil ont des durées de vie distinctes.
    try { history.replaceState({ ...history.state, lecture: point }, ''); } catch { /* historique indisponible */ }
    if (!memorisable()) return;
    try {
      localStorage.setItem(cle, point.id);
      localStorage.setItem(cle + ':lecture', JSON.stringify(point));
    } catch { /* stockage refusé, la lecture reste libre */ }
  }

  function derniere() {
    try {
      const id = localStorage.getItem(cle);
      if (id && vues.some(v => v.id === id)) {
        const point = JSON.parse(localStorage.getItem(cle + ':lecture') || 'null');
        return point?.id === id ? point : { id, y: 0 };
      }
    } catch { /* lecture privée ou ancienne sauvegarde illisible */ }
    return null;
  }

  function restaure(point) {
    if (point?.id !== vue().id) return;
    if (Array.isArray(point.ouverts)) {
      vue().querySelectorAll('details').forEach((d, k) => { d.open = point.ouverts.includes(k); });
    }
    let y = Number(point.y) || 0;
    if (point.largeur !== innerWidth || point.hauteur !== vue().offsetHeight) {
      const cible = vue().querySelectorAll(blocs)[point.index];
      if (cible) {
        const r = cible.getBoundingClientRect();
        y = scrollY + r.top - limites().haut + Math.min(point.decalage || 0, r.height / 2);
      }
    }
    scrollTo({ top: y, behavior: 'instant' });
  }

  function entree(i, point, fin) {
    numero = i;
    actif = true;
    if (!i) {
      const reprise = derniere();
      const cible = vues.find(v => v.id === reprise?.id);
      debut.textContent = cible ? 'Reprendre' : 'Commencer';
      debut.setAttribute('href', cible ? '#' + cible.id : premier);
      if (cible) debut.setAttribute('aria-label', 'Reprendre : ' + cible.dataset.lieu);
      else debut.removeAttribute('aria-label');
    }
    if (fin) {
      // Un pied dans le flux peut occuper tout un petit écran au zoom.
      const dernier = vue().lastElementChild.getBoundingClientRect().bottom;
      scrollTo({ top: scrollY + dernier - limites().bas + 6, behavior: 'instant' });
    } else restaure(point);
    libelles();
    memorise();
  }

  function avance(sens) {
    const { haut, bas, suite, remonte } = limites();
    if (projection.checked || !(sens > 0 ? suite : remonte)) {
      if (vues[numero + sens]) montre(numero + sens, { fin: sens < 0 && !projection.checked });
      return;
    }
    // Ne jamais laisser de trou. Si le bloc est plus haut que la fenêtre, viser ses enfants,
    // puis garder une bande de texte en commun entre les deux écrans.
    const place = Math.max(1, bas - haut);
    const pas = place - Math.min(64, place / 3);
    let delta = sens * pas;
    if (sens > 0) {
      let prochain = Infinity;
      for (const e of vue().querySelectorAll(blocs)) {
        const { top, bottom } = e.getBoundingClientRect();
        if (top > haut + 24 && bottom > bas + 1 && top < prochain) prochain = top;
      }
      if (prochain <= bas) delta = prochain - haut - 12;
    } else if (scrollY <= place) delta = -scrollY;
    scrollBy({ top: delta, behavior: 'instant' });
    libelles();
  }

  avant.onclick = () => avance(1);
  arriere.onclick = () => {
    // Si les commandes suivent le dernier paragraphe, remonter d'un écran ferait
    // disparaître la seule touche de retour. Le clavier garde ses pas de lecture.
    if (!limites().fixe && numero) montre(numero - 1, { fin: !projection.checked });
    else avance(-1);
  };
  projection.onchange = libelles;
  const touches = new Map([[' ', 1], ['Enter', 1], ['ArrowRight', 1], ['PageDown', 1], ['ArrowLeft', -1], ['PageUp', -1]]);
  addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.isComposing || e.defaultPrevented || cherche('dialog[open]') || document.fullscreenElement?.matches('video')) return;
    // Après la fermeture du plan, le focus revient à son bouton. La télécommande
    // de projection peut alors envoyer une flèche. Entrée et Espace gardent leur rôle.
    const navigation = e.target.closest?.('.ici, .pas button') && ['ArrowRight', 'ArrowLeft', 'PageUp', 'PageDown'].includes(e.key);
    if (!navigation && e.target.closest?.('input,textarea,select,video,audio,[contenteditable],a,button,summary,[role="button"],[role="tab"]')) return;
    const sens = e.shiftKey ? (e.key === ' ' ? -1 : 0) : touches.get(e.key);
    if (!sens) return;
    e.preventDefault();
    if (!e.repeat) avance(sens);
  });
  // Un défilement au doigt reste natif. Aucune réponse au quiz n'est écrite dans le stockage.
  function actualise() {
    libelles();
    clearTimeout(attente);
    attente = setTimeout(memorise, 140);
  }
  addEventListener('scroll', actualise, { passive: true });
  addEventListener('resize', actualise);
  addEventListener('pagehide', memorise);
  document.addEventListener('visibilitychange', () => { if (document.hidden) memorise(); });
  if ('ResizeObserver' in window) {
    const mesure = new ResizeObserver(actualise);
    for (const e of [barre, pied, cherche('main')]) mesure.observe(e);
  }
  return { entree, memorise, derniere };
}
