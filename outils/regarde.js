// node regarde.js <index.html> <dossier> [toutes]: défauts à 7 tailles, essai des touches, captures
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [,,f,out,cap]=process.argv;fs.mkdirSync(out,{recursive:true});const b=await chromium.launch();let bad=0;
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
 // touches : tout lire à l'espace, chaque diapositive vue une fois, aucun bloc sauté
 await p.evaluate(()=>{location.hash='accueil'});await p.waitForTimeout(400);let vus=[],n=0;const touches=['Space','Enter','ArrowRight','PageDown'];
 while(n<2000){const id=await p.evaluate(()=>{document.activeElement?.blur?.();const m=document.querySelector('.pas').getBoundingClientRect(),fin=m.width>=innerWidth-2?m.top:innerHeight;document.querySelectorAll('.vue.on h1,.vue.on h2,.vue.on h3,.vue.on p,.vue.on li,.vue.on label').forEach(e=>{const q=e.getBoundingClientRect();if(q.top<fin-2&&q.bottom>44)e.dataset.vu=1});return document.querySelector('.vue.on').id});if(vus.at(-1)!==id)vus.push(id);if(id===ids.at(-1))break;await p.keyboard.press(touches[n++%4]);await p.waitForTimeout(4)}
 const saut=await p.evaluate(()=>[...document.querySelectorAll('.vue:not(.on) :is(h1,h2,h3,p,li,label)')].filter(e=>!e.dataset.vu&&!e.closest('details')&&e.textContent.trim()).map(e=>e.closest('.vue').id+':'+e.textContent.slice(0,30)));
 if(vus.join()!==ids.join()){bad++;console.log(w,'ordre',vus.length,ids.length)}if(saut.length){bad++;console.log(w,'sautés',saut.length,saut.slice(0,3))}
 await p.keyboard.press('ArrowLeft');if(er.length){bad++;console.log(w,er)}
 console.log(w+'x'+h,ids.length+' diapositives,',n,'appuis');await p.close()}));
await b.close();console.log(bad+' défauts');process.exit(bad?1:0)})();
