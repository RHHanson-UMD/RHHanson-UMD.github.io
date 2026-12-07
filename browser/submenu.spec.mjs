// Math Concepts sub-menu: under the header on math pages only, aligned with the brand at 1280 px, the six section links
// with the right one (or none) current, and inside the screen at 375 px.
import {test,expect} from '@playwright/test';

const LINKS=['All concepts','Knowledge map','Concept graph','Learning tracks','Mathematical conventions','Concept relationships'];
const PAGES=[['math/index.html','All concepts'],['math/map/index.html','Knowledge map'],['math/graph/index.html','Concept graph'],
 ['math/categories/algebra/index.html',null],['math/variance/index.html',null]];
const bar=page=>page.locator('nav.study-tools[aria-label="Math Concepts"]');

for(const [file,current] of PAGES){
 test(`sub-menu: ${file} at 1280 px`,async({page})=>{
  await page.setViewportSize({width:1280,height:900});await page.goto(file);
  await expect(bar(page)).toHaveCount(1);
  const links=bar(page).locator('a');
  expect((await links.allInnerTexts()).map(t=>t.trim())).toEqual(LINKS);
  const cur=await bar(page).locator('a[aria-current="page"]').allInnerTexts();
  expect(cur.map(t=>t.trim())).toEqual(current?[current]:[]);
  const edges=await page.evaluate(()=>{const left=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.left+parseFloat(s.borderLeftWidth)+parseFloat(s.paddingLeft);};
   return {brand:left(document.querySelector('.site-header .brand')),bar:left(document.querySelector('nav.study-tools[aria-label="Math Concepts"]'))};});
  expect(Math.abs(edges.bar-edges.brand),`bar ${edges.bar} vs brand ${edges.brand}`).toBeLessThanOrEqual(1);
 });
 test(`sub-menu: ${file} at 375 px`,async({page})=>{
  await page.setViewportSize({width:375,height:800});await page.goto(file);
  const out=await page.evaluate(()=>{const w=document.documentElement.clientWidth;
   return [...document.querySelectorAll('nav.study-tools[aria-label="Math Concepts"] a')].filter(a=>{const r=a.getBoundingClientRect();return r.left<-0.5||r.right>w+0.5;}).map(a=>a.textContent);});
  expect(out,'links outside the screen').toEqual([]);
  const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
 });
}
test('sub-menu: not on pages outside Math Concepts',async({page})=>{
 for(const file of ['index.html','about.html','resources.html']){await page.goto(file);await expect(bar(page),file).toHaveCount(0);}
});
