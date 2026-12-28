const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const { resolve } = require('node:path');
const { chromium } = require('playwright');

async function verifier(page, url, clavier) {
  await page.goto(url);
  await page.evaluate(() => document.fonts.ready);
  const infos = await page.locator('.vue.ouv').evaluateAll(vues => vues.map(v => v.id));
  const courant = () => page.locator('.vue.on').getAttribute('id');
  const ouvre = id => page.evaluate(id => { location.hash = id; }, id);
  const position = () => page.evaluate(() => scrollY);
  const fin = () => page.evaluate(() => scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' }));

  for (const id of infos) {
    await ouvre(id);
    assert.equal(await courant(), id);
    assert.equal(await page.locator('.vue.on .chapitre-question').count(), 1);
    await ouvre(id + '-cas-2');
    assert.equal(await page.locator('.vue.on .activite').count(), 1);
    await page.locator('.vue.on .cas-retour a').click();
    assert.equal(await courant(), id + '-cas');
    await ouvre(id + '-cas-3');
    assert.equal(await page.locator('.vue.on .piste').count(), 1);
    assert.ok(await page.locator('.vue.on .src a').count());
    await ouvre(id + '-retenir');
    assert.equal(await page.locator('.vue.on .msg li').count(), 3);
    await ouvre(id + '-quiz');
    assert.ok(await page.locator('.vue.on input[type="radio"]').count());
    assert.equal(await page.locator('.vue.on [data-b]').count(), 0);
    await ouvre(id + '-quiz-reponses');
    assert.ok(await page.locator('.vue.on .carte .src a').count());
    await ouvre(id + '-cloture');
    assert.equal(await page.locator('.vue.on [aria-current="true"]').getAttribute('href'), '#' + id);
  }

  const id = infos[0];
  const avant = id + '-quiz';
  const suivant = id + '-quiz-reponses';
  for (const touche of ['Space', 'Enter', 'ArrowRight', 'PageDown']) {
    await ouvre(avant);
    await page.keyboard.press(touche);
    assert.equal(await courant(), avant, touche + ' doit laisser lire le quiz');
    assert.ok(await position() > 0, touche + ' doit faire défiler');
    await fin();
    await page.keyboard.press(touche);
    assert.equal(await courant(), suivant, touche + ' doit avancer en fin de page');
  }
  for (const touche of ['Shift+Space', 'ArrowLeft', 'PageUp']) {
    await ouvre(suivant);
    await fin();
    const bas = await position();
    await page.keyboard.press(touche);
    assert.equal(await courant(), suivant, touche + ' doit garder la page');
    assert.ok(await position() < bas, touche + ' doit remonter');
    await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await page.keyboard.press(touche);
    assert.equal(await courant(), avant, touche + ' doit reculer en haut de page');
  }
  const radio = page.locator('.vue.on input[type="radio"]').first();
  await radio.focus();
  await page.keyboard.press('Space');
  await page.keyboard.press('ArrowRight');
  assert.equal(await courant(), avant, 'les commandes de choix gardent leurs touches natives');
  assert.ok(await page.locator('.vue.on input:checked').count());
  await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  await page.locator('.av').evaluate(b => b.click());
  assert.equal(await courant(), avant, 'le bouton laisse lire le quiz');
  assert.ok(await position() > 0);
  await fin();
  await page.locator('.av').focus();
  await page.keyboard.press('Enter');
  assert.equal(await courant(), suivant, 'Entrée active le bouton de navigation');
  assert.ok(await page.locator('.vue.on [data-b]').first().textContent());
  await page.locator('.ici').click();
  await page.keyboard.press('ArrowLeft');
  assert.equal(await courant(), suivant, 'le dialogue garde ses touches');
  await page.keyboard.press('Escape');
  await page.emulateMedia({ media: 'print' });
  assert.equal(await page.locator('.vue').count(), await page.locator('.vue:visible').count());
  assert.equal(await page.locator('.pas').isVisible(), false);
  console.log(`${clavier} px, ${infos.length} chapitres, clavier, cas, quiz et impression`);
}

(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined });
  try {
    const url = pathToFileURL(resolve(process.argv[2] || 'index.html')).href;
    for (const largeur of [320, 1280]) {
      const page = await b.newPage({ viewport: { width: largeur, height: 320 }, reducedMotion: 'reduce' });
      await verifier(page, url, largeur);
      await page.close();
    }
  } finally {
    await b.close();
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
