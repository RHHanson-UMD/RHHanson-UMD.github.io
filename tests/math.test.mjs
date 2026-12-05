import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {project,bayes,convolve,quadraticDescent,complexOperation,unitPhasor} from '../site/assets/vendor/learning-core/foundations.js';
import {isClique} from '../site/assets/vendor/learning-core/graph.js';
import {evaluateSubsetSum,NUMBERS} from '../site/assets/vendor/learning-core/subset-sum.js';

test('vendored sources match the recorded immutable byte hashes', () => {
  const pin = JSON.parse(readFileSync(new URL('../site/assets/vendor/learning-core/provenance.json',import.meta.url)));
  assert.match(pin.commit,/^[a-f0-9]{40}$/);
  for (const [file,hash] of Object.entries(pin.files)) {
    const bytes = readFileSync(new URL(`../site/assets/vendor/learning-core/${file}`,import.meta.url));
    assert.equal(createHash('sha256').update(bytes).digest('hex'),hash);
  }
});
test('projection, probability, convolution and descent match independent page examples', () => {
  const p = project([5,0],[3,4]);
  assert.ok(Math.abs(p.projection[0]-1.8)<1e-12);
  assert.ok(Math.abs(p.residual[1]+2.4)<1e-12);
  assert.ok(Math.abs(bayes(.1,.9,.2).posterior - 90/270)<1e-12);
  assert.throws(()=>bayes(0,0,0),RangeError);
  assert.throws(()=>project([1,2],[0,0]),RangeError);
  assert.deepEqual(convolve([1,2,3],[1,-1]),[1,1,1,-3]);
  assert.deepEqual(quadraticDescent(8,.5,3),[8,4,2,1]);
  assert.deepEqual(quadraticDescent(2,3,3),[2,-4,8,-16]);
});
test('every demo graph selection agrees with an independent adjacency matrix', () => {
  const vertices=['A','B','C','D'];
  const edges=[['A','B'],['A','C'],['B','C'],['C','D']];
  const matrix=[[0,1,1,0],[1,0,1,0],[1,1,0,1],[0,0,1,0]];
  for(let mask=0;mask<16;mask++) {
    const indices=[0,1,2,3].filter(i=>mask&(1<<i));
    const expected=indices.every(i=>indices.every(j=>i===j||matrix[i][j]===1));
    assert.equal(isClique(vertices,edges,indices.map(i=>vertices[i])),expected);
  }
});
test('SAT model agrees with a separate truth table and actual decimal sums', () => {
  const expected=[false,true,true,false,true,true,false,false];
  for(let n=0;n<8;n++) {
    const a=[(n>>2)&1,(n>>1)&1,n&1];
    const r=evaluateSubsetSum(a);
    assert.equal(r.formulaSatisfied,expected[n],`assignment ${a}`);
    assert.equal(r.matchesTarget,expected[n]);
    assert.equal(r.selected.reduce((s,row)=>s+Number(row.digits),0),Number(r.digits.join('')));
  }
  for(let i=0;i<7;i++) assert.ok(NUMBERS.reduce((s,row)=>s+Number(row.digits[i]),0)<10);
});

test('Euler and rectangular arithmetic match the portal examples', () => {
  const diagonal = unitPhasor(-Math.PI / 4);
  assert.ok(Math.abs(diagonal[0] - 1 / Math.sqrt(2)) < 1e-12);
  assert.ok(Math.abs(diagonal[1] + 1 / Math.sqrt(2)) < 1e-12);
  assert.ok(Math.abs(Math.hypot(...diagonal) - 1) < 1e-12);
  assert.deepEqual(complexOperation('multiply', [2, 3], [1, -2]), [8, -1]);
  assert.deepEqual(complexOperation('divide', [2, 3], [1, -2]), [-4/5, 7/5]);
  assert.throws(() => complexOperation('divide', [2, 3], [0, 0]), RangeError);
});
