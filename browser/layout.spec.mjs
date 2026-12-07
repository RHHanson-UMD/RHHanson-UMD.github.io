import {test,expect} from '@playwright/test';
import {PAGES,SITE} from './site.config.mjs';
for(const file of PAGES)test(`${file}: content alignment at 1280 px`,async({page})=>{
 await page.setViewportSize({width:1280,height:900});await page.goto(file);
 const edges=await page.evaluate(()=>{const box=e=>{if(!e)return null;const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.left+parseFloat(s.borderLeftWidth)+parseFloat(s.paddingLeft);};const main=document.querySelector('main');const first=main?.classList.contains('container')?main:main?.querySelector('.container')||main;return {brand:box(document.querySelector('.site-header .brand')),main:box(first)};});
 expect(edges.brand).not.toBeNull();expect(edges.main).not.toBeNull();
 expect(Math.abs(edges.main-edges.brand)>1,`${file}: content boxes ${JSON.stringify(edges)}`).toBe(!!SITE.known.align[file]);
});
