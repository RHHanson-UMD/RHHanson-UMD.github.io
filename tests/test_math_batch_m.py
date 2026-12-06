"""Original algebra examples, bound to static text fixtures; stdlib only."""
from fractions import Fraction as F
import json
import math
from pathlib import Path
import unittest
from test_math_batch_h import solve
ROOT=Path(__file__).resolve().parents[1]
EXAMPLES={'real-numbers-absolute-value': 'For |3x−5|<7, −7<3x−5<7 gives −2/3<x<4, the interval (−2/3,4). The condition |3x−5|>7 instead gives x<−2/3 or x>4. Neither strict condition includes the boundary points.', 'linear-equations-inequalities': '−4x+9≥21 becomes −4x≥12, so x≤−3. The compound inequality 1<2x+5≤9 gives −2<x≤2. In contrast 0x=5 has no solution, while 0x=0 has every real solution.', 'functions-domain-range': 'f(x)=√(2x−6) has domain [3,∞) and range [0,∞), with f(7)=2√2. The function g(x)=1/(x−5) excludes x=5 and cannot output zero. For p(x)=x+2 if x<1 and p(x)=x²−1 if x≥1, p(0)=2 and p(1)=0.', 'function-transformations': 'For f(u)=u², g(x)=−3f(2(x−4))+5 has vertex (4,5). The point (2,4) maps to (5,−7). The graph is symmetric about x=4, although g is not even about zero.', 'function-composition-inverses': 'For f(x)=3x−7, f⁻¹(y)=(y+7)/3. With g(x)=√(x+2), the composition f(g(x))=3√(x+2)−7 has domain x≥−2. The inverse of g is y²−2 on y≥0; extending it to negative y would break g(g⁻¹(y))=y.', 'quadratic-functions': '2x²−12x+11=2(x−3)²−7, so its minimum is −7 at x=3. Its discriminant is 56 and its real roots are 3±√14/2. Substituting either root returns zero.', 'polynomial-division-roots': 'P(x)=x³−4x²−7x+10=(x−1)(x−5)(x+2). Dividing by x−1 yields x²−3x−10 with remainder zero. Dividing by x−3 instead has remainder P(3)=−20. The positive leading cubic term gives opposite end directions.', 'rational-functions-asymptotes': '(x²−3x−10)/(x−5)=x+2 for x≠5, giving a hole at (5,7). Separately r(x)=(2x²+x+4)/(x−2)=2x+5+14/(x−2), so x=2 is vertical and y=2x+5 is slant. Its numerator is positive everywhere, hence r(x)>0 exactly when x>2.', 'radical-rational-exponent-equations': 'For √(3x+4)=x, require x≥0. Squaring gives x²−3x−4=0, with candidates 4 and −1. The value 4 works since √16=4; −1 fails since √1=1, not −1.', 'exponential-logarithmic-models': 'A(t)=140e^(−.08t) halves after ln2/.08 time units. Investing 1800 at nominal annual rate .045 for 3 years gives 1800(1+.045/12)^36 with monthly compounding, compared with 1800e^.135 continuously. Also ln(x−1)+ln(x+2)=ln18 gives x=4; the algebraic root −5 is excluded by x>1.', 'systems-of-equations-elimination': '2x−y=7 and x+3y=0 give (x,y)=(3,−1). The system x+y+z=4, 2x−y+z=8, x+2y−z=−3 gives (2,−1,3). For x²+y²=13 with y=x−1, substitution gives (3,2) and (−2,−3).', 'binomial-theorem': 'In (2x−3)^5, the x³ term chooses three factors of 2x and two of −3, giving binom(5,3)·2³·(−3)² x³=720x³. The constant term is (−3)^5=−243.'}

class BatchMTests(unittest.TestCase):
    def close(self,a,b,tol=1e-9):self.assertLessEqual(abs(a-b),tol)
    def test_example_fixtures(self):
        records={c['id']:c for c in json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}
        for slug,text in EXAMPLES.items():self.assertEqual(records[slug]['example'],text,slug)
    def test_absolute(self):
        for i in range(-100,101):
            x=F(i,12);self.assertEqual(abs(3*x-5)<7,F(-2,3)<x<4);self.assertEqual(abs(3*x-5)>7,x<F(-2,3) or x>4)
    def test_linear(self):
        for i in range(-100,101):
            x=F(i,10);self.assertEqual(-4*x+9>=21,x<=-3);self.assertEqual(1<2*x+5<=9,-2<x<=2)
    def test_functions(self):
        self.close(math.sqrt(2*7-6),2*math.sqrt(2))
        for y in (0,.3,1,7):
            x=(y*y+6)/2;self.assertGreaterEqual(x,3);self.close(math.sqrt(2*x-6),y)
        piece=lambda x:x+2 if x<1 else x*x-1
        self.assertEqual((piece(0),piece(1)),(2,0))
        with self.assertRaises(ZeroDivisionError):1/(5-5)
    def test_transformations(self):
        for u in (-3,-1,0,2,5):
            x=4+u/2;expected=5-3*u*u;self.close(-12*x*x+96*x-187,expected)
        self.close(-12*5**2+96*5-187,-7)
    def test_inverses(self):
        f=lambda x:3*x-7;inverse=lambda y:(y+7)/3
        for x in (-7,-.5,0,2,11):self.close(inverse(f(x)),x);self.close(f(inverse(x)),x)
        for x in (-2,-1,0,7):self.close(math.sqrt(x+2)**2-2,x)
        self.assertNotEqual(math.sqrt((-3)**2),-3)
    def test_quadratic(self):
        f=lambda x:2*x*x-12*x+11
        for root in (3-math.sqrt(14)/2,3+math.sqrt(14)/2):self.close(f(root),0)
        self.close(f(3),-7)
        for i in range(-100,101):self.assertGreaterEqual(f(i/10),-7)
    def test_polynomials(self):
        p=lambda x:x**3-4*x*x-7*x+10
        for x in (1,5,-2):self.assertEqual(p(x),0)
        for x in range(-6,7):self.assertEqual(p(x),(x-1)*(x*x-3*x-10))
        coefficients=[1,-4,-7,10];synthetic=[coefficients[0]]
        for v in coefficients[1:]:synthetic.append(v+synthetic[-1])
        self.assertEqual(synthetic,[1,-3,-10,0]);self.assertEqual(p(3),-20)
    def test_rational(self):
        for x in (-100,-3,0,4,6,100):self.close((x*x-3*x-10)/(x-5),x+2)
        r=lambda x:(2*x*x+x+4)/(x-2)
        for x in (-1e5,1e5):self.close(r(x)-(2*x+5),0,.0002)
        self.assertGreater(r(2+1e-5),1e6);self.assertLess(r(2-1e-5),-1e6)
        for x in (-10,0,1,3,7):self.assertEqual(r(x)>0,x>2)
    def test_radicals(self):
        roots=[x for x in range(-4,8) if x*x-3*x-4==0];self.assertEqual(roots,[-1,4])
        valid=[x for x in roots if math.sqrt(3*x+4)==x];self.assertEqual(valid,[4])
    def test_exponentials(self):
        half=math.log(2)/.08;self.close(140*math.exp(-.08*half),70)
        monthly=1800*(1+.045/12)**36;continuous=1800*math.exp(.135);self.assertLess(monthly,continuous)
        self.close(math.log(4-1)+math.log(4+2),math.log(18))
        with self.assertRaises(ValueError):math.log(-5-1)
    def test_systems(self):
        a=[[F(2),F(-1)],[F(1),F(3)]];self.assertEqual(solve(a,[F(7),F(0)]),[3,-1])
        matrix=[[F(v) for v in row] for row in [[1,1,1],[2,-1,1],[1,2,-1]]]
        x=solve(matrix,[F(4),F(8),F(-3)]);self.assertEqual(x,[2,-1,3])
        for x,y in ((3,2),(-2,-3)):self.assertEqual(x*x+y*y,13);self.assertEqual(y,x-1)
    def test_binomial(self):
        for n in range(9):
            coefficients=[1]
            for _ in range(n):
                expanded=[0]*(len(coefficients)+1)
                for k,v in enumerate(coefficients):expanded[k]+=2*v;expanded[k+1]-=3*v
                coefficients=expanded
            expected=[math.comb(n,k)*2**(n-k)*(-3)**k for k in range(n+1)]
            self.assertEqual(coefficients,expected)
        self.assertEqual(math.comb(5,2)*2**3*9,720);self.assertEqual((-3)**5,-243)

if __name__=='__main__':unittest.main()
