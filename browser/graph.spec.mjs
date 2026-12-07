// Concept graph page: the graph uses the full column and starts on the first screen, labels stay sparse, the details
// card does not cover the selection, deep links still work, and nothing overflows on a phone.
import {test,expect} from '@playwright/test';

const PAGE='math/graph/';
async function open(page,url,width,height){
 const problems=[];page.on('pageerror',e=>problems.push(e.message));page.on('console',m=>{if(m.type()==='error')problems.push(m.text());});
 await page.setViewportSize({width,height});await page.goto(url);await page.waitForLoadState('networkidle');
 await expect(page.locator('#graph-status')).toContainText(/\d/);
 return problems;
}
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

test('graph: fits a 375 px screen',async({page})=>{
 const problems=await open(page,PAGE,375,800);
 const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
 expect(overflow,'horizontal overflow').toBeLessThanOrEqual(0);
 const g=await box(page,'#graph-svg');expect(g.height,'graph at least 70vh').toBeGreaterThanOrEqual(0.7*800-1);
 expect(problems).toEqual([]);
});
