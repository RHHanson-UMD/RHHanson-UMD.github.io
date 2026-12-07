// Concept graph page: the graph uses the full column and starts on the first screen; on a phone it fills its portrait
// box; labels stay sparse and never overlap; a selection labels only itself and its neighbours; the details card does
// not cover the selection; deep links still work; and nothing overflows on a phone.
import {test,expect} from '@playwright/test';

const PAGE='math/graph/';
async function open(page,url,width,height){
 const problems=[];page.on('pageerror',e=>problems.push(e.message));page.on('console',m=>{if(m.type()==='error')problems.push(m.text());});
 await page.setViewportSize({width,height});await page.goto(url);await page.waitForLoadState('networkidle');
 await expect(page.locator('#graph-status')).not.toBeEmpty();
 return problems;
}
/** Pairs of shown labels whose screen boxes intersect (0.5 px tolerance), by concept id. */
const labelOverlaps=page=>page.evaluate(()=>{
 const ls=[...document.querySelectorAll('.vertex-label.is-shown')].map(t=>({id:t.dataset.id,r:t.getBoundingClientRect()}));
 const out=[];for(let i=0;i<ls.length;i++)for(let j=i+1;j<ls.length;j++){const a=ls[i].r,b=ls[j].r;
  if(a.left<b.right-0.5&&b.left<a.right-0.5&&a.top<b.bottom-0.5&&b.top<a.bottom-0.5)out.push(`${ls[i].id} × ${ls[j].id}`);}
 return {count:ls.length,out};
});
const box=(page,sel)=>page.locator(sel).evaluate(e=>{const r=e.getBoundingClientRect();return {left:r.left,top:r.top,right:r.right,bottom:r.bottom,width:r.width,height:r.height};});

test('graph: full column and on the first screen at 1280×800',async({page})=>{
 const problems=await open(page,PAGE,1280,800);
 const g=await box(page,'#graph-svg');
 expect(g.width,'graph width').toBeGreaterThanOrEqual(1100);
 expect(g.top,'graph top inside the first viewport').toBeLessThan(800);
 expect(g.height,'graph height').toBeGreaterThanOrEqual(560);
 const labels=await page.locator('.vertex-label.is-shown').count();
 expect(labels,'default labels').toBeGreaterThan(0);expect(labels,'default labels').toBeLessThanOrEqual(15);
 await expect(page.locator('#graph-panel')).toBeHidden();
 expect(problems).toEqual([]);
});

test('graph: a selection opens the card without covering the selected circle',async({page})=>{
 const problems=await open(page,PAGE,1280,800);
 await page.getByLabel('Find a concept',{exact:true}).fill('Bayes');
 await page.locator('#graph-results [role="option"]').first().click();
 const panel=page.locator('#graph-panel');await expect(panel).toBeVisible();await expect(panel).toContainText(/Bayes/i);
 await page.waitForTimeout(100);
 const p=await box(page,'#graph-panel'),v=await box(page,'.vertex.is-selected'),g=await box(page,'#graph-svg');
 expect(v.right<=p.left||v.left>=p.right||v.bottom<=p.top||v.top>=p.bottom,`selected circle ${JSON.stringify(v)} under the card ${JSON.stringify(p)}`).toBe(true);
 expect(v.left>=g.left&&v.right<=g.right&&v.top>=g.top&&v.bottom<=g.bottom,'selected circle inside the graph').toBe(true);
 await page.getByRole('button',{name:'Close details'}).click();await expect(panel).toBeHidden();
 expect(problems).toEqual([]);
});

test('graph: deep links select a concept or show a path',async({page})=>{
 await open(page,PAGE+'?concept=bayes-rule',1280,800);
 await expect(page.locator('#graph-panel')).toBeVisible();await expect(page.locator('#graph-panel-title')).toContainText(/Bayes/i);
 await open(page,PAGE+'?from=bayes-rule&to=variance',1280,800);
 await expect(page.locator('#graph-panel')).toContainText(/Path from/);
});

test('graph: full screen button where the browser supports it',async({page})=>{
 await open(page,PAGE,1280,800);
 const supported=await page.evaluate(()=>!!document.fullscreenEnabled);
 await expect(page.locator('#graph-fullscreen')).toBeVisible({visible:supported});
});

for(const [width,height,most] of [[1280,800,15],[375,812,7]]){
 test(`graph: labels never overlap at ${width} px, by default and with a selection`,async({page})=>{
  await open(page,PAGE,width,height);
  const d=await labelOverlaps(page);
  expect(d.count,'default labels').toBeGreaterThan(0);expect(d.count,'default labels').toBeLessThanOrEqual(most);
  expect(d.out,'overlapping labels by default').toEqual([]);
  await page.getByLabel('Find a concept',{exact:true}).fill('Bayes');
  await page.locator('#graph-results [role="option"]').first().click();
  await expect(page.locator('#graph-panel')).toContainText(/Bayes/i);await page.waitForTimeout(150);
  expect((await labelOverlaps(page)).out,'overlapping labels with a selection').toEqual([]);
 });
}

test('graph: with a selection, only it and its neighbours are labelled, at any zoom',async({page})=>{
 await open(page,PAGE+'?concept=eigenvalues-eigenvectors',1280,800);await page.waitForTimeout(150);
 const shown=await page.evaluate(()=>[...document.querySelectorAll('.vertex-label.is-shown')].map(t=>({id:t.dataset.id,ok:t.classList.contains('is-focus')||t.classList.contains('is-near')})));
 expect(shown.length,'labels shown').toBeGreaterThan(0);
 expect(shown.filter(l=>!l.ok).map(l=>l.id),'labels outside the selection and its neighbours').toEqual([]);
 expect((await labelOverlaps(page)).out).toEqual([]);
});

test('graph: on a phone the layout fills the portrait box',async({page})=>{
 await open(page,PAGE,375,812);
 const g=await box(page,'#graph-svg'),v=await box(page,'#graph-vertices');
 expect(g.height,'container is portrait').toBeGreaterThan(g.width);
 expect(v.height/g.height,`drawn graph ${Math.round(v.height)} px of a ${Math.round(g.height)} px box`).toBeGreaterThanOrEqual(0.8);
});

test('graph: fits a 375 px screen',async({page})=>{
 const problems=await open(page,PAGE,375,800);
 const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
 expect(overflow,'horizontal overflow').toBeLessThanOrEqual(0);
 const g=await box(page,'#graph-svg');expect(g.height,'graph at least 70vh').toBeGreaterThanOrEqual(0.7*800-1);
 expect(problems).toEqual([]);
});
