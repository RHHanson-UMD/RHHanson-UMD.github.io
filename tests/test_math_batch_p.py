"""Independent quadrature, derivative and series fixtures, with static example binding."""
import json,math,unittest
from pathlib import Path
from test_math_batch_h import simpson
ROOT=Path(__file__).resolve().parents[1]
EXAMPLES={'area-between-curves': 'The curves y=3x+2 and y=x²−2x−4 intersect at x=−1 and x=6. Their separation is −x²+5x+6≥0 on this interval, giving area 343/6. Horizontal slicing is an alternative when its boundary expressions are simpler.', 'volumes-of-revolution': 'For the region 0≤x≤2 and 0≤y≤2+3x, rotation about the x-axis gives π∫_0^2(2+3x)²dx=56π. Rotation about the y-axis gives shells 2π∫_0^2 x(2+3x)dx=24π. Horizontal washers give the same 24π after splitting at y=2.', 'arc-length-surface-area': 'The line segment y=2x+1, 0≤x≤3, has length 3√5. Rotating it around the x-axis gives area 2π√5∫_0^3(2x+1)dx=24π√5. Parameterization (t,2t+1) gives the same length.', 'work-fluid-force': 'A spring with k=37 N/m stretched from .2 to .5 m requires 3.885 J. A rectangular tank with area 3 m² and water height 4 m, pumped to height 5 m above its floor at weight density 9800 N/m³, requires 352800 J. A vertical plate of width 2 m from depth 1 to 4 m experiences force 147000 N.', 'integration-by-parts': '∫x cos(2x)dx=(x/2)sin(2x)+(1/4)cos(2x)+C. For a cyclic case, repeating parts gives ∫e^x sin x dx=(e^x/2)(sin x−cos x)+C.', 'trig-integrals-substitution': '∫sin⁵x cos x dx=sin⁶x/6+C by u=sin x. For ∫dx/√(9+x²), x=3tanθ gives ln(x+√(x²+9))+C, equivalently asinh(x/3) plus a constant.', 'partial-fraction-integration': '(5x+7)/((x+1)(x+4))=(2/3)/(x+1)+(13/3)/(x+4). Its antiderivative is (2/3)ln|x+1|+(13/3)ln|x+4|+C on any interval avoiding −1 and −4.', 'improper-integrals': '∫_0^∞ 3/(x+2)²dx=3/2; truncation at R gives 3/2−3/(R+2). Also ∫_0^3 |x−1|^(−1/2)dx=2+2√2, after splitting at the interior singularity x=1.', 'numerical-integration': 'For ∫_0^1 e^(2x)dx=(e²−1)/2, Simpson approximations at n=4,8,16 show error decreasing approximately by 16 when n doubles. Here M₄=16e² supplies the stated fourth-order bound.', 'series-convergence-tests': 'For Σ_(n=0)^∞ (3/5)^n/(n+2), the ratio tends to 3/5, proving convergence. Integrating the geometric series gives sum (−ln(2/5)−3/5)/(3/5)². By contrast Σ1/n diverges although its terms tend to zero.', 'alternating-absolute-convergence': 'Σ_(n=0)^∞ (−1)^n/(2n+3)=1−π/4. It converges conditionally, since the absolute terms compare to a harmonic series. After N terms its error is at most 1/(2N+3).', 'power-series': 'Σ_(n=1)^∞ (x−2)^n/(n3^n)=−ln(1−(x−2)/3) has center 2 and radius 3. At x=−1 it converges alternately, and at x=5 it is harmonic and diverges, giving interval [−1,5). Differentiating inside gives 1/(5−x).'}
class BatchPTests(unittest.TestCase):
    def close(self,a,b,tol=1e-8):self.assertLessEqual(abs(a-b),tol)
    def test_example_fixtures(self):
        records={r['id']:r for r in json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}
        for slug,text in EXAMPLES.items():self.assertEqual(records[slug]['example'],text)
    def test_area(self):self.close(simpson(lambda x:3*x+2-(x*x-2*x-4),-1,6),343/6)
    def test_volumes(self):
        self.close(math.pi*simpson(lambda x:(2+3*x)**2,0,2),56*math.pi)
        shells=2*math.pi*simpson(lambda x:x*(2+3*x),0,2)
        washers=8*math.pi+math.pi*simpson(lambda y:4-((y-2)/3)**2,2,8)
        self.close(shells,24*math.pi);self.close(shells,washers)
    def test_lengths(self):
        self.close(simpson(lambda x:math.hypot(1,2),0,3),3*math.sqrt(5))
        self.close(2*math.pi*simpson(lambda x:(2*x+1)*math.sqrt(5),0,3),24*math.pi*math.sqrt(5))
    def test_work(self):
        self.close(simpson(lambda x:37*x,.2,.5),3.885)
        self.close(simpson(lambda y:9800*3*(5-y),0,4),352800,1e-6)
        self.close(simpson(lambda y:9800*2*y,1,4),147000,1e-6)
    def derivative_check(self,f,df,points):
        for x in points:
            h=1e-5;self.close((f(x+h)-f(x-h))/(2*h),df(x),1e-6)
    def test_parts(self):
        self.derivative_check(lambda x:x*math.sin(2*x)/2+math.cos(2*x)/4,lambda x:x*math.cos(2*x),[-1.3,.2,1.7])
        self.derivative_check(lambda x:math.exp(x)*(math.sin(x)-math.cos(x))/2,lambda x:math.exp(x)*math.sin(x),[-1,.3,2])
    def test_trig_integrals(self):
        self.derivative_check(lambda x:math.sin(x)**6/6,lambda x:math.sin(x)**5*math.cos(x),[-1,.2,1.4])
        self.derivative_check(lambda x:math.log(x+math.sqrt(x*x+9)),lambda x:1/math.sqrt(x*x+9),[-2,.4,3])
    def test_partial_fractions(self):
        f=lambda x:(2/3)*math.log(abs(x+1))+(13/3)*math.log(abs(x+4))
        self.derivative_check(f,lambda x:(5*x+7)/((x+1)*(x+4)),[-6,-2,0,3])
    def test_improper(self):
        errors=[]
        for r in (4,16,64):
            numeric=simpson(lambda x:3/(x+2)**2,0,r,16384);self.close(numeric,1.5-3/(r+2),1e-8);errors.append(1.5-numeric)
        self.assertTrue(errors[2]<errors[1]<errors[0])
        values=[]
        for eps in (.1,.02,.01):
            value=simpson(lambda x:1/math.sqrt(1-x),0,1-eps,16384)+simpson(lambda x:1/math.sqrt(x-1),1+eps,3,16384)
            self.close(value,2+2*math.sqrt(2)-4*math.sqrt(eps),1e-7);values.append(value)
        self.assertTrue(values[0]<values[1]<values[2]<2+2*math.sqrt(2))
    def test_quadrature(self):
        f=lambda x:math.exp(2*x);exact=math.expm1(2)/2;errors=[]
        for n in (4,8,16):
            h=1/n;s=simpson(f,0,1,n);t=h*(.5*f(0)+sum(f(i*h) for i in range(1,n))+.5*f(1));m=h*sum(f((i+.5)*h) for i in range(n))
            errors.append(abs(s-exact));self.assertLessEqual(abs(s-exact),16*math.exp(2)/(180*n**4));self.assertLessEqual(abs(t-exact),4*math.exp(2)/(12*n*n));self.assertLessEqual(abs(m-exact),4*math.exp(2)/(24*n*n))
        for a,b in zip(errors,errors[1:]):self.assertTrue(14<a/b<18)
    def test_series(self):
        z=.6;partial=sum(z**n/(n+2) for n in range(100));self.close(partial,(-math.log1p(-z)-z)/z**2)
        ratios=[(z**(n+1)/(n+3))/(z**n/(n+2)) for n in (10,30,100)]
        self.assertTrue(ratios[0]<ratios[1]<ratios[2]<.6)
    def test_alternating(self):
        exact=1-math.pi/4
        for n in (5,20,100,1000):
            partial=sum((-1)**k/(2*k+3) for k in range(n));self.assertLessEqual(abs(partial-exact),1/(2*n+3))
    def test_power_series(self):
        for x in (-.5,1,2.7,4):
            value=sum((x-2)**n/(n*3**n) for n in range(1,100));self.close(value,-math.log1p(-(x-2)/3))
            derivative=sum((x-2)**(n-1)/3**n for n in range(1,100));self.close(derivative,1/(5-x))
        self.close((1/(100*3**100))/(1/(101*3**101)),3.03)
if __name__=='__main__':unittest.main()
