"""Exhaustive small discrete fixtures; static original-example binding."""
from fractions import Fraction as F
import itertools,json,math,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EXAMPLES={'predicate-logic-quantifiers': 'On D={−2,1,4}, let P(x,y) mean x+y=2. Then ∀x∃y P is true: choose y=2−x. But ∃y∀x P is false, since one fixed y cannot work for all three distinct x values.', 'proof-techniques': 'For integers n, “5n+2 odd implies n odd” follows by contrapositive: an even n makes 5n+2 even. For a contradiction argument, √2=p/q in lowest terms would force p and then q even, contradicting lowest terms. The claim “n²>40 implies n>6” is refuted by n=−7.', 'mathematical-induction': 'For n≥1, Σ_(k=1)^n(5k−2)=n(5n+1)/2; at n=1 both sides are 3, and adding 5(n+1)−2 gives the next formula. Another induction gives 3^n≥2n+1 for n≥0. Strong induction can handle recurrences requiring several earlier indices.', 'relations-equivalence-orders': 'On {a,b,c,d,e}, the blocks {a,c},{b,e},{d} define an equivalence relation with 9 ordered pairs. Divisibility on {1,3,6,15,30} is a partial order with cover edges 1→3,3→6,3→15,6→30,15→30.', 'functions-injective-surjective': 'For X={p,q,r},Y={2,5,9,14}, the map p↦5,q↦14,r↦2 is injective but misses 9. There are 24 injections X→Y and no surjections. In the reverse direction there are 36 surjections Y→X.', 'pigeonhole-principle': 'Eight requests sent to three handlers force one handler to receive at least 3. Allocation (3,3,2) attains that bound, so 4 is not guaranteed.', 'inclusion-exclusion': 'A={a,c,f,h}, B={b,c,e,h,j}, C={a,d,e,h,k} have sizes 4,5,5, each pair intersection size 2 and triple size 1. Their union size is 9. For five labelled objects, the derangement formula gives 44 permutations with no fixed point.', 'gcd-euclidean-algorithm': '544=2·221+102, 221=2·102+17, 102=6·17. Thus gcd(544,221)=17, with Bézout identity −2·544+5·221=17.', 'modular-arithmetic-congruences': 'The inverse of 4 modulo 11 is 3. The system x≡2 mod 7,x≡5 mod 9 gives x≡23 mod 63. Equation 6x≡9 mod 15 has residues 4,9,14 modulo 15. Repeated squaring gives 7^23≡11 mod 19.', 'trees-graph-basics': 'On A–F, edges AB,AC,BD,BE,CF form a tree with 5 edges and degree sum 10. A bipartition is {A,D,E,F} and {B,C}. Separately AB,BC,CA,AD,DE has an Euler trail E-D-A-B-C-A, but the triangle makes it nonbipartite.'}
class BatchTTests(unittest.TestCase):
    def test_example_fixtures(self):
        records={r['id']:r for r in json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}
        for slug,text in EXAMPLES.items():self.assertEqual(records[slug]['example'],text)
    def test_quantifiers(self):
        domain=[-2,1,4];p=lambda x,y:x+y==2
        universal=all(any(p(x,y) for y in domain) for x in domain);existential=any(all(p(x,y) for x in domain) for y in domain)
        self.assertTrue(universal);self.assertFalse(existential)
        for bits in itertools.product((False,True),repeat=4):
            table=lambda x,y:bits[2*x+y]
            self.assertEqual(not all(any(table(x,y) for y in range(2)) for x in range(2)),any(all(not table(x,y) for y in range(2)) for x in range(2)))
    def test_proofs(self):
        for n in range(-100,101):self.assertTrue((5*n+2)%2==0 or n%2==1)
        self.assertTrue((-7)**2>40 and not -7>6)
        # Finite searches support, but do not prove, the irrationality claim.
        self.assertFalse(any(p*p==2*q*q for p in range(1,100) for q in range(1,100)))
    def test_induction(self):
        running=0
        for n in range(1,201):running+=5*n-2;self.assertEqual(running,n*(5*n+1)//2);self.assertGreaterEqual(3**n,2*n+1)
    def test_relations(self):
        blocks=[set('ac'),set('be'),{'d'}];domain=set('abcde');relation={(a,b) for block in blocks for a in block for b in block}
        self.assertEqual(len(relation),9);self.assertTrue(all((x,x) in relation for x in domain));self.assertTrue(all((b,a) in relation for a,b in relation));self.assertTrue(all((a,c) in relation for a,b in relation for bb,c in relation if b==bb))
        nums=[1,3,6,15,30];pairs={(a,b) for a in nums for b in nums if b%a==0}
        covers={(a,b) for a,b in pairs if a!=b and not any((a,c) in pairs and (c,b) in pairs for c in nums if c not in (a,b))}
        self.assertEqual(covers,{(1,3),(3,6),(3,15),(6,30),(15,30)})
    def test_functions(self):
        self.assertEqual(sum(len(set(outputs))==3 for outputs in itertools.product([2,5,9,14],repeat=3)),24)
        self.assertEqual(sum(len(set(outputs))==3 for outputs in itertools.product('pqr',repeat=4)),36)
    def test_pigeonhole(self):
        maximums=[max(assignment.count(i) for i in range(3)) for assignment in itertools.product(range(3),repeat=8)]
        self.assertEqual(min(maximums),3);self.assertIn(3,maximums)
    def test_inclusion(self):
        a,b,c=set('acfh'),set('bcehj'),set('adehk')
        formula=len(a)+len(b)+len(c)-len(a&b)-len(a&c)-len(b&c)+len(a&b&c)
        self.assertEqual((formula,len(a|b|c)),(9,9))
        for n in range(1,8):
            direct=sum(all(i!=v for i,v in enumerate(p)) for p in itertools.permutations(range(n)))
            self.assertEqual(direct,math.factorial(n)*sum((F((-1)**k,math.factorial(k)) for k in range(n+1)),F(0)))
            if n==5:self.assertEqual(direct,44)
    def test_gcd(self):
        def extended(a,b):
            if not b:return a,1,0
            g,x,y=extended(b,a%b);return g,y,x-(a//b)*y
        g,x,y=extended(544,221);self.assertEqual((g,x,y),(17,-2,5));self.assertEqual(544*x+221*y,17)
        for a in range(1,40):
            for b in range(1,40):g,x,y=extended(a,b);self.assertEqual(g,math.gcd(a,b));self.assertEqual(a*x+b*y,g)
    def test_modular(self):
        self.assertEqual(4*3%11,1);self.assertEqual([x for x in range(63) if x%7==2 and x%9==5],[23])
        self.assertEqual([x for x in range(15) if 6*x%15==9],[4,9,14])
        def power(a,n,m):
            result=1
            while n:
                if n&1:result=result*a%m
                a=a*a%m;n//=2
            return result
        for a in range(2,12):
            for n in range(25):self.assertEqual(power(a,n,19),pow(a,n,19))
        self.assertEqual(power(7,23,19),11)
    def test_graphs(self):
        edges=[tuple(e) for e in ['AB','AC','BD','BE','CF']];vertices=set('ABCDEF');seen={'A'}
        while True:
            expanded=seen|{v for a,b in edges for u,v in ((a,b),(b,a)) if u in seen}
            if expanded==seen:break
            seen=expanded
        self.assertEqual(seen,vertices);self.assertEqual(len(edges),len(vertices)-1);self.assertEqual(sum(sum(v in edge for edge in edges) for v in vertices),10)
        left=set('ADEF');right=set('BC');self.assertTrue(all((a in left and b in right) or (b in left and a in right) for a,b in edges))
        trail='EDABCA';walk={frozenset((a,b)) for a,b in zip(trail,trail[1:])};self.assertEqual(walk,{frozenset(e) for e in ['AB','BC','CA','AD','DE']});self.assertEqual(len(walk),len(trail)-1)
if __name__=='__main__':unittest.main()
