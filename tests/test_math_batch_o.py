"""Independent calculus checks; finite differences/quadrature use local tolerances."""
import json,math,unittest
from pathlib import Path
from test_math_batch_h import simpson
ROOT=Path(__file__).resolve().parents[1]
EXAMPLES={'limits-of-functions': 'For f(x)=(x²−10x+21)/(x−3), x≠3, cancellation gives f(x)=x−7. Thus the limit at 3 is −4. Since |f(x)+4|=|x−3|, choosing δ=ε verifies the limit directly, despite the missing value at 3.', 'continuity-ivt': 'f(x)=x³−4x−2 has f(2)=−2 and f(3)=13, so it has a root in (2,3). Bisection locates that root. The derivative 3x²−4 is positive on this interval, so this particular bracket contains only one root.', 'derivative-definition': 'For f(x)=x³−2x at a=2, the difference quotient is 10+6h+h². Thus f′(2)=10 and f(2)=4, giving tangent y=4+10(x−2).', 'implicit-differentiation': 'On 3x²+2y²=35, the point (3,2) satisfies the relation. Differentiation gives 6x+4y y′=0, so y′=−3x/(2y) and the slope there is −9/4. The inverse of f(x)=3x−7 has derivative 1/3.', 'related-rates': 'A cylinder has r=2, h=5, r′=.3 and h′=−.4 at the instant of interest. Its volume rate is π(2·2·.3·5+2²(−.4))=4.4π volume units per time unit. The volume grows despite decreasing height.', 'linear-approximation': 'Approximate √16.3 around a=16: L=4+.3/8=4.0375. On [16,16.3], |f″|≤1/256, so the absolute error is at most .09/512. Concavity makes this tangent approximation an overestimate.', 'mean-value-theorem': 'For f(x)=x³−x on [1,3], the secant slope is 12. Solving 3c²−1=12 gives c=√(13/3), which lies inside (1,3). For g(x)=(x−1)(x−4) on [1,4], Rolle gives c=5/2.', 'curve-sketching-extrema': 'f(x)=x³−6x²+9x+1 on [0,4] has f′=3(x−1)(x−3) and inflection at x=2. Values at 0,1,3,4 are 1,5,1,5, so the absolute maximum is 5 at 1 and 4, and minimum is 1 at 0 and 3.', 'applied-optimization': 'A rectangular enclosure uses 72 length units of fencing on three sides against a straight wall. If depth is x, width is 72−2x and 0≤x≤36. Area A=x(72−2x) is maximized at x=18, width 36, area 648; endpoint areas are zero.', 'lhopital-rule': 'As x→0, (e^(3x)−1)/x tends to 3. As x→0+, x ln x=ln x/(1/x) tends to 0 via derivative quotient −x. Also (1+2x)^(3/x) tends to e^6 after taking logarithms.', 'riemann-sums-definite-integral': 'For f(x)=x²−2 on [0,3], the signed integral is 3. Since the sign changes at √2, total area is 3+8√2/3. Midpoint sums converge to 3 even though part of the graph lies below zero.', 'fundamental-theorem-of-calculus': 'F(x)=∫_1^(x²) (t³+2)dt has derivative 2x((x²)³+2)=2x⁷+4x. Direct integration gives F(x)=(x⁸−1)/4+2(x²−1), confirming that derivative.'}
class BatchOTests(unittest.TestCase):
    def close(self,a,b,tol=1e-8):self.assertLessEqual(abs(a-b),tol)
    def test_example_fixtures(self):
        records={r['id']:r for r in json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}
        for slug,text in EXAMPLES.items():self.assertEqual(records[slug]['example'],text)
    def test_limits(self):
        for h in (.1,.01,.001):
            for sign in (-1,1):
                x=3+sign*h;value=(x*x-10*x+21)/(x-3);self.close(abs(value+4),h,1e-9)
        self.assertLess(abs(math.sin(.001)/.001-1),abs(math.sin(.1)/.1-1))
    def test_continuity(self):
        f=lambda x:x**3-4*x-2;lo,hi=2,3
        self.assertLess(f(lo)*f(hi),0)
        for _ in range(60):
            mid=(lo+hi)/2
            if f(mid)>0:hi=mid
            else:lo=mid
        self.close(f((lo+hi)/2),0);self.assertTrue(2<mid<3)
    def test_derivative(self):
        f=lambda x:x**3-2*x
        for h in (.1,.01,.001):self.close((f(2+h)-f(2))/h,10+6*h+h*h,1e-9)
        self.close((f(2+1e-5)-f(2-1e-5))/(2e-5),10)
    def test_implicit(self):
        y=lambda x:math.sqrt((35-3*x*x)/2);h=1e-5
        self.close(y(3),2);self.close((y(3+h)-y(3-h))/(2*h),-9/4,1e-7)
        self.close(((4+1e-4+7)/3-(4-1e-4+7)/3)/(2e-4),1/3)
    def test_rates(self):
        volume=lambda t:math.pi*(2+.3*t)**2*(5-.4*t);h=1e-4
        self.close((volume(h)-volume(-h))/(2*h),4.4*math.pi,1e-7)
    def test_approximation(self):
        linear=4+.3/8;error=linear-math.sqrt(16.3)
        self.assertGreater(error,0);self.assertLessEqual(error,.09/512)
    def test_mvt(self):
        c=math.sqrt(13/3);self.assertTrue(1<c<3);self.close(3*c*c-1,((3**3-3)-(1-1))/2)
        self.close(2*2.5-5,0)
    def test_extrema(self):
        f=lambda x:x**3-6*x*x+9*x+1
        self.assertEqual([f(x) for x in (0,1,3,4)],[1,5,1,5])
        for i in range(4001):self.assertTrue(1-1e-10<=f(i/1000)<=5+1e-10)
    def test_optimization(self):
        objective=lambda x:x*(72-2*x)
        self.assertEqual(objective(18),648)
        self.assertEqual(max(objective(i/100) for i in range(3601)),648)
    def test_lhopital(self):
        for h in (.1,.01,.001):self.assertLess(abs(math.expm1(3*h)/h-3),6*h)
        self.close(math.expm1(3e-7)/1e-7,3,1e-6)
        self.assertLess(abs(1e-6*math.log(1e-6)),1e-4)
        self.close(3*math.log1p(2e-7)/1e-7,6,1e-6)
    def test_riemann(self):
        errors=[]
        for n in (10,100,1000):
            dx=3/n;value=sum((((i+.5)*dx)**2-2)*dx for i in range(n));errors.append(abs(value-3))
        self.assertTrue(errors[2]<errors[1]<errors[0])
        total=simpson(lambda x:2-x*x,0,math.sqrt(2))+simpson(lambda x:x*x-2,math.sqrt(2),3)
        self.close(total,3+8*math.sqrt(2)/3)
    def test_ftc(self):
        integral=lambda x:simpson(lambda t:t**3+2,1,x*x,256)
        for x in (.7,1.3,1.8):
            h=1e-5;self.close((integral(x+h)-integral(x-h))/(2*h),2*x**7+4*x,1e-6)
            self.close(integral(x),(x**8-1)/4+2*(x*x-1))
if __name__=='__main__':unittest.main()
