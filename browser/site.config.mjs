import {readdirSync,readFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../site/',import.meta.url));
const walk=dir=>readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(dir,e.name)):e.name.endsWith('.html')?[path.join(dir,e.name)]:[]);
export const PAGES=walk(root).filter(p=>!/<meta\b[^>]*http-equiv=["']refresh["']/i.test(readFileSync(p,'utf8'))).map(p=>path.relative(root,p).split(path.sep).join('/')).sort();
const concepts=PAGES.filter(p=>/^math\/[^/]+\/index.html$/.test(p)&&!/^math\/(map|graph|tracks|conventions|relationships)\//.test(p));
export const AXE_PAGES=new Set([...PAGES.filter(p=>!p.includes('/')),'math/index.html',...['map','graph','tracks','conventions','relationships'].map(p=>`math/${p}/index.html`),PAGES.find(p=>p.startsWith('math/categories/')),...concepts.filter((_,i)=>i%25===0).slice(0,10)]);
// Exact, page-specific defects only; reasons are recorded alongside each entry.
export const SITE={base:'/',known:{align:{},axe:{},overflow:{}},reasons:{}};
