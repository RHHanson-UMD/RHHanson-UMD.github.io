"""Independent Batch B fixtures: enumeration, exact recurrences, Decimal targets.

Asymptotic statements are justified in the catalog reasoning. Finite grids
check explicit bounds and examples, not an assertion about all large inputs.
No reusable runtime engine is added. Floating comparisons state tolerances;
counting, truth tables, sets and recurrences use exact arithmetic.
"""
from decimal import Decimal, localcontext
from fractions import Fraction
import itertools
import json
import math
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def subsets(items):
    return [frozenset(c) for k in range(len(items)+1)
            for c in itertools.combinations(items,k)]


class BatchBMathTests(unittest.TestCase):
    def test_combinatorics(self):
        # Enumerating actual tuples/subsets is independent of factorial ratios.
        for n in range(8):
            universe=range(n)
            counts=[]
            for k in range(n+1):
                ordered=sum(1 for _ in itertools.permutations(universe,k))
                unordered=sum(1 for _ in itertools.combinations(universe,k))
                self.assertEqual(ordered,math.factorial(n)//math.factorial(n-k))
                self.assertEqual(unordered,math.factorial(n)//(math.factorial(k)*math.factorial(n-k)))
                self.assertEqual(unordered,math.comb(n,n-k))
                counts.append(unordered)
            self.assertEqual(sum(counts),2**n)
            for x,y in ((2,3),(-2,3),(0,0),(Fraction(1,3),Fraction(-2,5))):
                self.assertEqual(sum(counts[k]*x**(n-k)*y**k for k in range(n+1)),(x+y)**n)
        self.assertEqual(math.perm(7,3),210)
        self.assertEqual(math.comb(7,3),35)
        self.assertEqual(math.factorial(0),1)

    def test_factorial_growth(self):
        # Exact integers feed logs; never compute huge powers just to compare.
        for n in range(1,301):
            logfact=math.log(math.factorial(n))
            self.assertAlmostEqual(logfact,sum(math.log(k) for k in range(1,n+1)),places=10)
            self.assertLessEqual(n*math.log(n)-n+1,logfact+1e-12)
            self.assertLessEqual(logfact,n*math.log(n)+1e-12)
        # Stirling ratio approaches 1 from above in these independent fixtures.
        errors=[]
        for n in (10,100,1000):
            logratio=math.lgamma(n+1)-(.5*math.log(2*math.pi*n)+n*(math.log(n)-1))
            errors.append(abs(math.expm1(logratio)))
        self.assertGreater(errors[0],errors[1])
        self.assertGreater(errors[1],errors[2])
        self.assertLess(errors[2],1e-4)

    def test_complexity_bounds(self):
        # Count the body of a triangular loop; compare explicit all-n bounds.
        for n in range(1,81):
            iterations=sum(1 for i in range(1,n+1) for _ in range(i))
            self.assertEqual(iterations,Fraction(n*(n+1),2))
            self.assertTrue(Fraction(n*n,2)<=iterations<=n*n)
            polynomial=4*n*n-3*n+7
            self.assertTrue(n*n<=polynomial<=11*n*n)
        # Different log bases differ by a constant for all fixture sizes.
        for n in (2,7,100,10000):
            self.assertAlmostEqual(math.log(n,2)/math.log(n,3),math.log(3)/math.log(2),places=12)
        # Dominance witnesses: finite ratios, supplemented by analytic limits.
        for c in (2,3):
            for n in (10,20,40):
                self.assertGreater(Fraction(math.factorial(2*n),c**(2*n)),Fraction(math.factorial(n),c**n))
        # n ∉ Ω(n²): for every constant c > 0 some n has n < c·n² (any n > 1/c).
        for c in (Fraction(1,10),Fraction(1,1000),Fraction(1,10**6)):
            n=int(1/c)+1
            self.assertLess(Fraction(n),c*n*n)

    def test_recurrences(self):
        for r in (Fraction(-2),Fraction(0),Fraction(1),Fraction(3),Fraction(1,2)):
            for c,s in ((2,4),(-2,5),(0,0)):
                value=Fraction(s)
                for n in range(12):
                    expansion=r**n*s+c*sum((r**j for j in range(n)),Fraction(0))
                    closed=s+n*c if r==1 else r**n*s+c*(r**n-1)/(r-1)
                    self.assertEqual(value,expansion)
                    self.assertEqual(value,closed)
                    value=r*value+c
        # The record's simplified closed form against its own recurrence.
        a=4
        for n in range(1,15):
            a=3*a+2
            self.assertEqual(a,5*3**n-1)
        # Compute original recursion bottom-up, independent of tree expansion.
        for a,b,power in ((2,2,1),(3,2,2),(1,3,0),(4,2,1)):
            values={1:7}
            for m in range(8):
                n=b**m
                if m: values[n]=a*values[n//b]+n**power
                tree=a**m*7+sum(a**j*(n//b**j)**power for j in range(m))
                self.assertEqual(values[n],tree)
        t=1
        for m in range(10):
            n=2**m
            if m:t=2*t+n
            self.assertEqual(t,n*(1+m))

    def test_master_theorem(self):
        # Each family is solved by exact recurrence evaluation, then checked
        # against exact independent sums and explicit asymptotic witnesses.
        cases=((4,1),(2,1),(2,2),(4,3))
        for a,power in cases:
            value=1
            for m in range(1,16):
                n=2**m
                value=a*value+n**power
                if (a,power)==(4,1):
                    self.assertEqual(value,2*n*n-n)
                    self.assertTrue(n*n<=value<=2*n*n)
                elif (a,power)==(2,1):
                    self.assertEqual(value,n*(1+m))
                    self.assertTrue(n*m<=value<=2*n*m)
                elif (a,power)==(2,2):
                    self.assertEqual(value,2*n*n-n)
                    self.assertTrue(n*n<=value<=2*n*n)
                else:
                    self.assertEqual(value,2*n**3-n*n)
                    self.assertTrue(n**3<=value<=2*n**3)
            if power>math.log2(a):
                for m in range(1,10):
                    n=2**m
                    self.assertEqual(Fraction(a*(n//2)**power,n**power),Fraction(1,2))
        # Gap case outside the classical theorem: toll n/log2(n).
        value=Fraction(1)
        harmonic=Fraction(0)
        for m in range(1,31):
            n=2**m
            value=2*value+Fraction(n,m)
            harmonic+=Fraction(1,m)
            self.assertEqual(value,n*(1+harmonic))
        # Case 3's polynomial gap does not imply regularity.
        # f(2^m)=n² for odd m and n³ for even m is Ω(n²), p=1,
        # yet a f(n/2)/f(n) is unbounded at odd m.
        def oscillating(m):
            n=2**m
            return n**(2 if m%2 else 3)
        ratios=[]
        for m in (3,5,7,9):
            self.assertGreaterEqual(oscillating(m),(2**m)**2)
            ratios.append(Fraction(2*oscillating(m-1),oscillating(m)))
        self.assertTrue(all(r>1 for r in ratios))
        self.assertEqual(ratios,sorted(ratios))

    def test_boolean_logic(self):
        for p,q,r in itertools.product((False,True),repeat=3):
            implies=(not p) or q
            converse=(not q) or p
            self.assertEqual(implies,not(p and not q))
            self.assertEqual(p==q,implies and converse)
            self.assertEqual(not(p and q),(not p) or (not q))
            self.assertEqual(not(p or q),(not p) and (not q))
            # Contrapositive: build ¬q ⇒ ¬p from the definition of ⇒ and compare.
            contrapositive=(not (not q)) or (not p)
            self.assertEqual(implies,contrapositive)
            self.assertEqual(p and (q or r),(p and q) or (p and r))
            self.assertEqual(p or (q and r),(p or q) and (p or r))
        for size in range(5):
            for values in itertools.product((False,True),repeat=size):
                self.assertEqual(not all(values),any(not v for v in values))
                self.assertEqual(not any(values),all(not v for v in values))
        # Quantifier-order counterexample on a finite domain: equality.
        domain=range(3)
        self.assertTrue(all(any(x==y for y in domain) for x in domain))
        self.assertFalse(any(all(x==y for x in domain) for y in domain))

    def test_set_theory(self):
        U=frozenset(range(4))
        sets=subsets(U)
        for A,B in itertools.product(sets,repeat=2):
            union=frozenset(x for x in U if x in A or x in B)
            intersection=frozenset(x for x in U if x in A and x in B)
            self.assertEqual(A|B,union)
            self.assertEqual(A&B,intersection)
            self.assertEqual(A-B,frozenset(x for x in A if x not in B))
            self.assertEqual(U-(A|B),(U-A)&(U-B))
            self.assertEqual(U-(A&B),(U-A)|(U-B))
            self.assertEqual(A<=B,all(x in B for x in A))
            self.assertEqual(len(A|B),len(A)+len(B)-len(A&B))
            self.assertEqual(len(set(itertools.product(A,B))),len(A)*len(B))
            for C in sets:
                self.assertEqual(A&(B|C),(A&B)|(A&C))
                self.assertEqual(A|(B&C),(A|B)&(A|C))
        for A in sets:
            self.assertEqual(len(subsets(A)),2**len(A))
        self.assertEqual(subsets([]),[frozenset()])
        self.assertEqual(set(itertools.product([],U)),set())
        A,B={1,2,4},{2,3,4,6}
        self.assertEqual(A&B,{2,4})
        self.assertEqual(len(A|B),5)
        self.assertEqual(len(set(itertools.product(A,B))),12)

    def test_numerical_errors(self):
        exact,approx=Fraction(3,2),Fraction(149,100)
        absolute=abs(approx-exact)
        self.assertEqual(absolute,Fraction(1,100))
        self.assertEqual(absolute/abs(exact),Fraction(1,150))
        self.assertLessEqual(absolute,Fraction(1,1000)+Fraction(1,100)*abs(exact))
        with self.assertRaises(ZeroDivisionError): _=Fraction(1,100)/Fraction(0)
        self.assertEqual(math.nextafter(1,math.inf)-1,2**-52)
        self.assertEqual(1+2**-53,1)  # round-to-nearest, tie to even
        # Verify the relative rounding model against exact rational operations.
        u=Fraction(1,2**53)
        for a,b in ((.1,.2),(1.3,.7),(-2.1,3.7),(1e100,3e99)):
            A,B=Fraction(a),Fraction(b)
            for result,target in ((a+b,A+B),(a-b,A-B),(a*b,A*B),(a/b,A/B)):
                self.assertLessEqual(abs(Fraction(result)-target),u*abs(target))
        with localcontext() as context:
            context.prec=80
            x=Decimal('1e-16')
            target=(1+x).sqrt()-1
            naive=math.sqrt(1+float(x))-1
            stable=float(x)/(math.sqrt(1+float(x))+1)
            naive_error=abs(Decimal.from_float(naive)-target)/abs(target)
            stable_error=abs(Decimal.from_float(stable)-target)/abs(target)
            self.assertEqual(naive,0)
            self.assertEqual(naive_error,1)
            self.assertLess(stable_error,Decimal('1e-15'))
            for val in ('-1','-0.5','0','0.2','4'):
                x=Decimal(val)
                self.assertLess(abs(((1+x).sqrt()-1)-x/((1+x).sqrt()+1)),Decimal('1e-75'))
            # Exp truncation: high-precision target independent of finite sum.
            for val in ('-2','0','1','3'):
                x=Decimal(val)
                for n in (0,1,5,12):
                    partial=sum((x**k/Decimal(math.factorial(k)) if k else Decimal(1)
                                 for k in range(n+1)),Decimal(0))
                    bound=abs(x).exp()*abs(x)**(n+1)/Decimal(math.factorial(n+1))
                    self.assertLessEqual(abs(x.exp()-partial),bound)
        # First-order conditioning against relative perturbation of x².
        for x in (.5,3,10):
            h=1e-6
            ratio=(((x*(1+h))**2-x*x)/(x*x))/h
            self.assertAlmostEqual(ratio,2,delta=2e-6)
        # κ_rel of f(x)=√(1+x)−1 from its definition |x f′(x)/f(x)|, with f′ by a
        # high-precision central difference, against the record's (s+1)/(2s) → 1.
        with localcontext() as ctx:
            ctx.prec=60
            f=lambda t:(1+t).sqrt()-1
            for x in (Decimal('1e-2'),Decimal('1e-4'),Decimal('1e-6')):
                h=x*Decimal('1e-20')
                kappa=abs(x*((f(x+h)-f(x-h))/(2*h))/f(x))
                s=(1+x).sqrt()
                self.assertLess(abs(kappa-(s+1)/(2*s)),Decimal('1e-30'))
                self.assertLess(abs(kappa-1),x)

    def test_batch_b_catalog_contract(self):
        # Acceptance metadata and test references must resolve to real checks.
        data=json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))
        wanted={'combinatorics','complexity-analysis','recurrence-relations','master-theorem',
                'boolean-logic','set-theory','numerical-errors'}
        concepts={c['id']:c for c in data['concepts']}
        for slug in wanted:
            c=concepts[slug]
            self.assertEqual(c['publication_status'],'draft')
            self.assertEqual(c['verification_status'],'cross_checked')
            self.assertIsNone(c['demo'])
            self.assertTrue(3<=len(c['derivation'])<=5)
            self.assertTrue(c['references'])
            names=[word.strip('.,') for word in c['verification'].split() if word.startswith('test_')]
            self.assertTrue(names)
            for name in names:self.assertTrue(callable(getattr(self,name,None)),name)


if __name__=='__main__':
    unittest.main()
