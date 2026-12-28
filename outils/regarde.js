// node regarde.js <index.html> <dossier> [toutes]: défauts à 7 tailles, essai des touches, accueil, barre, recherche
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [,,f,out,cap]=process.argv;fs.mkdirSync(out,{recursive:true});const b=await chromium.launch({executablePath:process.env.CHROMIUM || undefined});let bad=0;
await Promise.all([[320,568],[360,640],[390,844,'dark'],[768,1024],[844,390],[1280,720],[1920,1080,'dark']].map(async([w,h,sch])=>{
 const p=await b.newPage({viewport:{width:w,height:h},colorScheme:sch||'light',reducedMotion:'reduce'});const er=[];p.on('pageerror',e=>er.push(e.message));
 await p.goto('file://'+require('path').resolve(f));await p.evaluate(()=>document.fonts.ready);
 const ids=await p.$$eval('.vue',v=>v.map(x=>x.id));
 for(const id of ids){await p.evaluate(i=>{location.hash=i},id);await p.waitForTimeout(15);
  const d=await p.evaluate(()=>{const r=[];const W=innerWidth;if(document.documentElement.scrollWidth>W)r.push('défile à l’horizontale '+document.documentElement.scrollWidth);
   for(const e of document.querySelectorAll('.vue.on *')){if(!e.offsetParent||e.closest('svg'))continue;const q=e.getBoundingClientRect();if(q.width&&(q.right>W+1||q.left<-1))r.push('dépasse '+e.tagName+' '+e.textContent.slice(0,30));const s=getComputedStyle(e);if(e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType==3&&n.data.trim())&&parseFloat(s.fontSize)<16)r.push('petit texte');}
   const li=[...document.querySelectorAll('.vue.on .res li,.vue.on .res .c')].map(e=>e.getBoundingClientRect());for(let i=0;i<li.length;i++)for(let j=i+1;j<li.length;j++){const a=li[i],c=li[j];if(a.left<c.right-1&&c.left<a.right-1&&a.top<c.bottom-1&&c.top<a.bottom-1)r.push('réseau : cases qui se touchent');}
   const box=document.querySelector('.vue.on .res');if(box){const B=box.closest('.sch').getBoundingClientRect();if(li.some(q=>q.top<B.top+20||q.bottom>B.bottom||q.left<B.left||q.right>B.right))r.push('réseau : sort du cadre')}
   return [...new Set(r)]});
  if(d.length){bad+=d.length;console.log(w+'x'+h,id,d.join(' | '))}
  if(cap==='toutes'?[390,1280,1920].includes(w):false)await p.screenshot({path:`${out}/${w}-${String(ids.indexOf(id)).padStart(3,'0')}-${id}.png`,fullPage:w==390});}
 // Les flèches lisent la page jusqu’en bas, puis changent de vue.
 await p.evaluate(()=>{location.hash='accueil'});await p.waitForTimeout(100);
 for(const id of ids){
  const active=await p.$eval('.vue.on',e=>e.id);
  if(active!==id){bad++;console.log(w,'page attendue',id,'page ouverte',active);break}
  if(id===ids.at(-1))break;
  let tournee=false;
  for(let pas=0;pas<100;pas++){
   const avant=await p.evaluate(()=>scrollY);
   await p.keyboard.press('ArrowRight');
   if(await p.$eval('.vue.on',e=>e.id)!==id){tournee=true;break}
   if(await p.evaluate(()=>scrollY)<=avant)break;
  }
  if(!tournee){bad++;console.log(w,'la flèche ne termine pas',id);break}
 }
 await p.evaluate(()=>scrollTo(0,0));
 await p.keyboard.press('ArrowLeft');
 if(await p.$eval('.vue.on',e=>e.id)!==ids.at(-2)){bad++;console.log(w,'la flèche ne recule pas')}
if(er.length){bad++;console.log(w,er)}
 console.log(w+'x'+h,ids.length+' pages, ordre et défilement vérifiés');await p.close()}));
const url='file://'+require('path').resolve(f);
const ouvre=async(w,h,sch)=>{const p=await b.newPage({viewport:{width:w,height:h},colorScheme:sch||'light',reducedMotion:'reduce'});p.er=[];p.on('pageerror',e=>p.er.push(e.message));await p.goto(url);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(60);return p};
const defaut=(...m)=>{bad++;console.log(...m)};
/* L'accueil sur un écran, et la barre : présente, en haut après défilement. Aux 2 dernières tailles, très petites,
   un accueil qui dépasse par le bas est écrit, sans compter. */
const ECRANS=['2560x1300','1920x950','1536x730','1440x780','1366x641','1280x600','1024x600','1100x700','820x1100','600x800','430x800','390x844','390x664','360x640','360x560','320x568','844x340'];
for(const t of ECRANS){const [w,h]=t.split('x').map(Number),p=await ouvre(w,h),tolere=t==='320x568'||t==='844x340';
 const d=await p.evaluate(()=>{const vus=s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length);
  const fin=Math.max(...vus('.couv .ec-grille,.couv .outils,.couv .debut,.couv .cherchefaux').map(e=>e.getBoundingClientRect().bottom));
  const petites=vus('.barre button,.barre a,.couv button,.couv a').map(e=>[e,e.getBoundingClientRect()]).filter(([,q])=>q.width<43.5||q.height<43.5).map(([e,q])=>e.textContent.slice(0,20)+' '+Math.round(q.width)+'x'+Math.round(q.height));
  const barre=vus('.barre button,.barre a').map(e=>e.getBoundingClientRect());
  const liens=window.matchMedia('(max-width:41.99em)').matches ? document.querySelector('.ici > span').textContent==='Plan' : ['#mots','#sources'].every(h=>{const q=document.querySelector('.barre a[href="'+h+'"]').getBoundingClientRect();return q.width&&q.left>=0&&q.right<=innerWidth&&q.top>=0&&q.bottom<=innerHeight});
  return {fin:Math.ceil(fin),H:innerHeight,large:document.documentElement.scrollWidth,W:innerWidth,petites,liens,serre:document.querySelector('.ec-premier').dataset.serre,barreH:document.querySelector('.barre').offsetHeight,dehors:barre.some(q=>q.right>innerWidth+1||q.left<-1)}});
 if(d.fin>d.H)tolere?console.log(t,'accueil : bas à',d.fin,'pour',d.H,'(toléré)'):defaut(t,'accueil : bas à',d.fin,'pour',d.H);
 if(d.large>d.W)defaut(t,'accueil : défile à l’horizontale',d.large);
 if(d.petites.length)defaut(t,'cibles petites',d.petites);
 if(!d.liens||d.dehors)defaut(t,'barre : Plan ou rubriques hors de l’écran');
 const apres=await p.evaluate(async()=>{location.hash='sources';await new Promise(r=>setTimeout(r,80));scrollTo(0,600);await new Promise(r=>setTimeout(r,80));const q=document.querySelector('.barre').getBoundingClientRect();return {y:scrollY,haut:q.top,fixe:document.documentElement.dataset.barre==='fixe'}});
 if(apres.fixe&&Math.abs(apres.haut)>1)defaut(t,'barre : partie au défilement',apres);
 if(!apres.fixe&&t!=='844x340')defaut(t,'barre : elle ne reste pas en haut',d.barreH);
 if(p.er.length)defaut(t,p.er);
 console.log(t,'accueil : présentation',d.serre+', bas',d.fin,'sur',d.H+', barre',d.barreH);
 await p.close()}
/* Le plan reste utilisable au téléphone. Le mot rend le focus et garde la position de lecture. */
for(const [w,h] of [[320,568],[1280,720]]){const p=await ouvre(w,h);
 await p.click('.ici');
 if(!await p.locator('.plan[open] [href="#sources"]').isVisible())defaut(w,'plan : sources introuvables');
 await p.keyboard.press('Escape');
 const id=await p.$eval('.vue .mot',e=>e.closest('.vue').id);
 await p.evaluate(id=>{location.hash=id},id);await p.waitForSelector('.vue.on .mot');
 const mot=p.locator('.vue.on .mot').first();
 await mot.scrollIntoViewIfNeeded();
 const avant=await p.evaluate(()=>[location.hash,scrollY]);
 await mot.focus();await p.keyboard.press('Enter');
 if(!await p.locator('.def[open]').isVisible())defaut(w,'définition : ne s’ouvre pas');
 await p.keyboard.press('Escape');
 const apres=await mot.evaluate(e=>[location.hash,scrollY,document.activeElement===e]);
 if(avant[0]!==apres[0]||Math.abs(avant[1]-apres[1])>1||!apres[2])defaut(w,'définition : position ou focus perdu',avant,apres);
 await p.emulateMedia({media:'print'});
 if(await p.locator('.vue').count()!==await p.locator('.vue:visible').count()||await p.locator('.pas').isVisible())defaut(w,'impression : pages ou commandes erronées');
 await p.close();}
/* La recherche, au large et à l'étroit. */
for(const [w,h] of [[1366,641],[360,640]]){const p=await ouvre(w,h),t=w+'x'+h;
 const mot=await p.$$eval('.gloss dt',d=>{const m=d.map(x=>x.textContent);return m.find(x=>x.normalize('NFD')!==x)||m[0]});
 await p.click('.loupe');await p.fill('#cherche-q',mot.normalize('NFD').replace(/\p{M}/gu,'').toUpperCase());
 const lien=p.locator('.trouve a[href^="#mot-"]').first();
 if(!await lien.count())defaut(t,'recherche : « '+mot+' » sans accents ne donne rien');
 else{await lien.click();await p.waitForTimeout(80);
  const v=await p.evaluate(()=>{const e=document.querySelector('.vise');if(!e)return null;const q=e.getBoundingClientRect();return {haut:q.top,barre:document.querySelector('.barre').getBoundingClientRect().bottom,H:innerHeight,vue:e.closest('.vue').classList.contains('on'),ouverte:!!document.querySelector('dialog[open]')}});
  if(!v||!v.vue||v.ouverte||v.haut<v.barre-1||v.haut>v.H-20)defaut(t,'recherche : entrée mal amenée',v);}
 const avant=await p.evaluate(()=>[document.images.length,location.hash]);
 await p.evaluate(()=>scrollTo(0,0));await p.click('.loupe');await p.fill('#cherche-q','<img src=x onerror="window.pris=1">');
 const s=await p.evaluate(()=>({img:document.images.length,pris:window.pris||0,dit:document.querySelector('.combien').textContent}));
 if(s.img!==avant[0]||s.pris||!s.dit.startsWith('Aucun'))defaut(t,'recherche : saisie interprétée',s);
 await p.fill('#cherche-q','de');for(const k of ['ArrowRight','ArrowLeft','ArrowRight','PageDown','End',' '])await p.press('#cherche-q',k);
 if(await p.evaluate(()=>location.hash)!==avant[1])defaut(t,'recherche : une touche du champ change la vue');
 await p.press('#cherche-q','Escape');
 const r=await p.evaluate(()=>({ouverte:!!document.querySelector('dialog[open]'),focus:document.activeElement.className}));
 if(r.ouverte||!r.focus.includes('loupe'))defaut(t,'recherche : Échap',r);
 await p.click('.loupe');await p.fill('#cherche-q','le');await p.press('#cherche-q','Enter');await p.waitForTimeout(60);
 if(await p.evaluate(()=>!!document.querySelector('dialog[open]')||location.hash==='#accueil'))defaut(t,'recherche : Entrée n’ouvre rien');
 if(p.er.length)defaut(t,p.er);await p.close()}
/* Reprendre : après une lecture, puis un rechargement. */
{const p=await ouvre(390,844),lu=await p.$$eval('.vue',v=>v[3].id);
 const dit=()=>p.textContent('.debut');
 if(await dit()!=='Commencer')defaut('Reprendre avant toute lecture');
 await p.evaluate(i=>{location.hash=i},lu);await p.waitForTimeout(60);await p.goto(url.split('#')[0]);await p.reload();await p.waitForTimeout(100);
 if(await dit()!=='Reprendre'||await p.getAttribute('.debut','href')!=='#'+lu)defaut('Reprendre : absent après rechargement');
 /* Une adresse qui vise une source ouvre sa vue. */
 const src=await p.$eval('.refs li',e=>e.id);await p.goto('about:blank');await p.goto(url+'#'+src);await p.waitForTimeout(300);
 if(!await p.evaluate(i=>{const e=document.getElementById(i),q=e.getBoundingClientRect();return e.closest('.vue').classList.contains('on')&&q.top>=0&&q.top<innerHeight},src))defaut('adresse d’une source : entrée non montrée');
 await p.close()}
await b.close();console.log(bad+' défauts');process.exit(bad?1:0)})();
