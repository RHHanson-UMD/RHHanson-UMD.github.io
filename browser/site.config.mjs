import {readdirSync,readFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../site/',import.meta.url));
const walk=dir=>readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(dir,e.name)):e.name.endsWith('.html')?[path.join(dir,e.name)]:[]);
export const PAGES=walk(root).filter(p=>!/<meta\b[^>]*http-equiv=["']refresh["']/i.test(readFileSync(p,'utf8'))).map(p=>path.relative(root,p).split(path.sep).join('/')).sort();
const concepts=PAGES.filter(p=>/^math\/[^/]+\/index.html$/.test(p)&&!/^math\/(map|graph|tracks|conventions|relationships)\//.test(p));
export const AXE_PAGES=new Set([...PAGES.filter(p=>!p.includes('/')),'math/index.html',...['map','graph','tracks','conventions','relationships'].map(p=>`math/${p}/index.html`),PAGES.find(p=>p.startsWith('math/categories/')),...concepts.filter((_,i)=>i%25===0).slice(0,10)]);
// Exact, page-specific defects only; reasons are recorded alongside each entry.
export const SITE={base:'/',known:{align:{},axe:{
  "about.html": [
    "label-content-name-mismatch",
    "link-in-text-block"
  ],
  "index.html": [
    "label-content-name-mismatch"
  ],
  "math/all-pairs-shortest-paths/index.html": [
    "label-content-name-mismatch"
  ],
  "math/categories/abstract-advanced/index.html": [
    "label-content-name-mismatch"
  ],
  "math/change-of-basis/index.html": [
    "label-content-name-mismatch"
  ],
  "math/conventions/index.html": [
    "label-content-name-mismatch"
  ],
  "math/derivative-rules/index.html": [
    "label-content-name-mismatch"
  ],
  "math/fourier-transform/index.html": [
    "label-content-name-mismatch"
  ],
  "math/graph/index.html": [
    "label-content-name-mismatch"
  ],
  "math/index.html": [
    "label-content-name-mismatch"
  ],
  "math/indicator-random-variables/index.html": [
    "label-content-name-mismatch"
  ],
  "math/linear-discriminants-perceptron/index.html": [
    "label-content-name-mismatch"
  ],
  "math/map/index.html": [
    "label-content-name-mismatch"
  ],
  "math/multirate-polyphase/index.html": [
    "label-content-name-mismatch"
  ],
  "math/positive-semidefinite-matrices/index.html": [
    "label-content-name-mismatch"
  ],
  "math/relationships/index.html": [
    "label-content-name-mismatch"
  ],
  "math/riemann-sums-definite-integral/index.html": [
    "label-content-name-mismatch"
  ],
  "math/symbolic-differentiation-algorithm/index.html": [
    "label-content-name-mismatch"
  ],
  "math/tracks/index.html": [
    "label-content-name-mismatch"
  ],
  "open-library.html": [
    "label-content-name-mismatch"
  ],
  "quick-reference.html": [
    "label-content-name-mismatch"
  ],
  "resources.html": [
    "label-content-name-mismatch"
  ]
},overflow:{}},reasons:{
  "about.html": "Existing shared brand/theme accessible names omit visible label text. Inline links rely on colour without sufficient non-colour differentiation.",
  "index.html": "Existing shared brand/theme accessible names omit visible label text. Course-card accessible names also omit visible titles.",
  "math/all-pairs-shortest-paths/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/categories/abstract-advanced/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/change-of-basis/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/conventions/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/derivative-rules/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/fourier-transform/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/graph/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/indicator-random-variables/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/linear-discriminants-perceptron/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/map/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/multirate-polyphase/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/positive-semidefinite-matrices/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/relationships/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/riemann-sums-definite-integral/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/symbolic-differentiation-algorithm/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "math/tracks/index.html": "Existing shared brand/theme accessible names omit visible label text.",
  "open-library.html": "Existing shared brand/theme accessible names omit visible label text.",
  "quick-reference.html": "Existing shared brand/theme accessible names omit visible label text.",
  "resources.html": "Existing shared brand/theme accessible names omit visible label text."
}};
