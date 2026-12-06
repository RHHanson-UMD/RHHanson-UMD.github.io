"""ODE residuals and independent RK4 checks; local finite-difference tolerances."""
import json,math,unittest
from pathlib import Path
from test_math_batch_k import expm
from test_math_batch_h import dot
ROOT=Path(__file__).resolve().parents[1]
def rk4(rhs,y,a,b,n=800):
    y=list(y);h=(b-a)/n
    for i in range(n):
        t=a+i*h;k1=rhs(t,y);k2=rhs(t+h/2,[v+h*k/2 for v,k in zip(y,k1)]);k3=rhs(t+h/2,[v+h*k/2 for v,k in zip(y,k2)]);k4=rhs(t+h,[v+h*k for v,k in zip(y,k3)])
        y=[v+h*(a+2*b+2*c+d)/6 for v,a,b,c,d in zip(y,k1,k2,k3,k4)]
    return y
def derivative(f,t,h=1e-5):return (f(t+h)-f(t-h))/(2*h)
def second(f,t,h=1e-4):return (f(t+h)-2*f(t)+f(t-h))/(h*h)
EXAMPLES={'ode-classification-solutions': 'y′=2y+3,y(0)=1 has y=(5/2)e^(2t)−3/2. In contrast y′=4√|y|,y(0)=0 has the zero solution and waiting solutions y=0 for t≤a, y=4(t−a)² for t≥a, for any a≥0. The square-root right side fails local Lipschitz behavior at zero.', 'separable-equations': 'y′=2y(1−y/7),y(0)=2 gives y=7/(1+(5/2)e^(−2t)). The equilibrium solutions y=0 and y=7 must also be retained when solving the equation generally; the initial data selects neither of them.', 'first-order-linear-equations': 'y′+3y=6t+2,y(0)=4 has integrating factor e^(3t) and solution y=2t+4e^(−3t). The first term is a particular solution and the second solves the homogeneous equation.', 'exact-equations': '(2xy+3)dx+(x²+4y)dy=0 is exact with F=x²y+3x+2y². Through (0,1), the level is F=2. Near that point, y=(−x²+√(x⁴−24x+16))/4 and y′(0)=−3/4.', 'slope-fields-euler-method': 'For y′=−2y+1,y(0)=3, the stable equilibrium is 1/2 and the exact solution is 1/2+(5/2)e^(−2t). Euler with h=.1 gives y_n=1/2+(5/2)(.8)^n; at t=1 use n=10. Halving h approximately halves the global error.', 'first-order-models': 'Examples: N=18e^(.12t); logistic N=80/(1+3e^(−.3t)) from N(0)=20; cooling T=16+48e^(−.25t) from 64 toward ambient 16. A 40-L tank with 2 L/min inflow at concentration 3 and equal outflow, initially amount 10, gives S=120−110e^(−t/20). For R=4,C=.5,E=12,q(0)=0, charge is q=6(1−e^(−t/2)).', 'undetermined-coefficients': 'y″+4y′+4y=e^(−2t), with y(0)=y′(0)=0, has a double characteristic root −2. The resonant trial is At²e^(−2t), giving y=(t²/2)e^(−2t).', 'variation-of-parameters': 'For y″+y=sec t on (−π/2,π/2), use y₁=cos t,y₂=sin t,W=1. The zero-initial-data solution is y=cos t ln(cos t)+t sin t, which has y(0)=y′(0)=0.', 'spring-mass-vibrations': 'With m=2,c=4,k=10,x(0)=.3,x′(0)=−.1, the roots are −1±2i and x=e^(−t)(.3cos2t+.1sin2t). It is underdamped because 16<80. Removing damping gives natural frequency √5.', 'cauchy-euler-equations': 'x²y″−3xy′+4y=0 has repeated root r=2. With y(1)=2,y′(1)=5, its solution on x>0 is y=x²(2+ln x).', 'power-series-solutions': 'For y″+xy=0,y(0)=1,y′(0)=0, the series begins 1−x³/6+x⁶/180−x⁹/12960+⋯. The coefficients are entire in this example, and the solution extends analytically across every finite x.', 'laplace-step-impulse-convolution': 'For y′+2y=3u(t−1)+5δ(t−2), y(0)=0, the solution is (3/2)(1−e^(−2(t−1)))u(t−1)+5e^(−2(t−2))u(t−2). It is continuous at the step t=1 and jumps by 5 at t=2.', 'systems-of-linear-odes': 'A=[[-2,−3],[3,−2]], x(0)=(2,−1)ᵀ has eigenvalues −2±3i and a stable spiral. Its solution is e^(−2t)(2cos3t+sin3t,2sin3t−cos3t)ᵀ.'}
class BatchRTests(unittest.TestCase):
    def close(self,a,b,tol=1e-7):self.assertLessEqual(abs(a-b),tol)
    def test_example_fixtures(self):
        records={r['id']:r for r in json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}
        for slug,text in EXAMPLES.items():self.assertEqual(records[slug]['example'],text)
    def first(self,f,rhs,initial,end=1):
        self.close(f(0),initial)
        for t in (.1,.3,.7):self.close(derivative(f,t),rhs(t,f(t)),1e-6)
        self.close(rk4(lambda t,y:[rhs(t,y[0])],[initial],0,end)[0],f(end),1e-6)
    def second_order(self,f,a,b,forcing,initial,end=1):
        self.close(f(0),initial[0]);self.close(derivative(f,0),initial[1],1e-6)
        for t in (.1,.3,.7):self.close(second(f,t)+a*derivative(f,t)+b*f(t),forcing(t),2e-6)
        value=rk4(lambda t,y:[y[1],forcing(t)-a*y[1]-b*y[0]],initial,0,end)
        self.close(value[0],f(end),1e-6)
    def test_classification(self):
        self.first(lambda t:2.5*math.exp(2*t)-1.5,lambda t,y:2*y+3,1)
        f=lambda t:4*max(0,t-.4)**2
        for t in (.1,.3,.7):self.close(derivative(f,t),4*math.sqrt(abs(f(t))),1e-6)
        # Nonunique RHS does not select a branch numerically from the zero
        # initial state. Starting on its positive branch avoids that ambiguity.
        y=rk4(lambda t,y:[4*math.sqrt(abs(y[0]))],[f(.5)],.5,1)[0];self.close(y,f(1),1e-6)
    def test_separable(self):self.first(lambda t:7/(1+2.5*math.exp(-2*t)),lambda t,y:2*y*(1-y/7),2)
    def test_first_order(self):self.first(lambda t:2*t+4*math.exp(-3*t),lambda t,y:6*t+2-3*y,4)
    def test_exact(self):
        f=lambda x:(-x*x+math.sqrt(x**4-24*x+16))/4
        for x in (0,.1,.3):
            y=f(x);self.close(x*x*y+3*x+2*y*y,2);self.close(derivative(f,x),-(2*x*y+3)/(x*x+4*y),1e-6)
        value=rk4(lambda x,y:[-(2*x*y[0]+3)/(x*x+4*y[0])],[1],0,.3)[0];self.close(value,f(.3))
    def test_euler(self):
        f=lambda t:.5+2.5*math.exp(-2*t);errors=[]
        for n in (10,20,40):
            y=3.;h=1/n
            for _ in range(n):y+=h*(-2*y+1)
            self.close(y,.5+2.5*(1-2*h)**n);errors.append(abs(y-f(1)))
        for a,b in zip(errors,errors[1:]):self.assertTrue(1.9<a/b<2.2)
        self.first(f,lambda t,y:-2*y+1,3)
    def test_models(self):
        fixtures=[(lambda t:18*math.exp(.12*t),lambda t,y:.12*y,18),
         (lambda t:80/(1+3*math.exp(-.3*t)),lambda t,y:.3*y*(1-y/80),20),
         (lambda t:16+48*math.exp(-.25*t),lambda t,y:-.25*(y-16),64),
         (lambda t:120-110*math.exp(-t/20),lambda t,y:6-y/20,10),
         (lambda t:6*(1-math.exp(-t/2)),lambda t,y:3-y/2,0)]
        for f,rhs,initial in fixtures:self.first(f,rhs,initial)
    def test_undetermined(self):self.second_order(lambda t:.5*t*t*math.exp(-2*t),4,4,lambda t:math.exp(-2*t),[0,0])
    def test_variation(self):self.second_order(lambda t:math.cos(t)*math.log(math.cos(t))+t*math.sin(t),0,1,lambda t:1/math.cos(t),[0,0])
    def test_vibrations(self):self.second_order(lambda t:math.exp(-t)*(.3*math.cos(2*t)+.1*math.sin(2*t)),2,5,lambda t:0,[.3,-.1])
    def test_cauchy(self):
        f=lambda x:x*x*(2+math.log(x));self.close(f(1),2);self.close(derivative(f,1),5)
        for x in (1,1.3,1.7):self.close(x*x*second(f,x)-3*x*derivative(f,x)+4*f(x),0,2e-6)
        y=rk4(lambda x,y:[y[1],(3*x*y[1]-4*y[0])/(x*x)],[2,5],1,2)[0];self.close(y,f(2),1e-6)
    def test_series(self):
        coefficients=[1.,0.,0.]
        for n in range(1,50):coefficients.append(-coefficients[n-1]/((n+2)*(n+1)))
        self.close(coefficients[3],-1/6);self.close(coefficients[6],1/180);self.close(coefficients[9],-1/12960)
        series=lambda x:sum(v*x**n for n,v in enumerate(coefficients))
        for x in (.3,1,1.5):
            y=rk4(lambda t,y:[y[1],-t*y[0]],[1,0],0,x)[0];self.close(series(x),y)
            self.close(second(series,x)+x*series(x),0,1e-6)
    def test_laplace(self):
        solution=lambda t:(1.5*(1-math.exp(-2*(t-1))) if t>=1 else 0)+(5*math.exp(-2*(t-2)) if t>=2 else 0)
        first=rk4(lambda t,y:[3-2*y[0]],[0],1,2)[0];self.close(first,solution(2)-5)
        eps=.001
        pulse=rk4(lambda t,y:[3+5/eps-2*y[0]],[first],2,2+eps,100)[0]
        final=rk4(lambda t,y:[3-2*y[0]],[pulse],2+eps,3)[0];self.close(final,solution(3),.002)
        self.close(solution(2)-solution(2-1e-8),5,1e-7)
    def test_systems(self):
        a=[[-2,-3],[3,-2]];start=[2,-1]
        closed=lambda t:[math.exp(-2*t)*(2*math.cos(3*t)+math.sin(3*t)),math.exp(-2*t)*(2*math.sin(3*t)-math.cos(3*t))]
        for t in (.1,.5,1):
            series=[dot(row,start) for row in expm(a,t)];numerical=rk4(lambda tt,y:[dot(row,y) for row in a],start,0,t)
            for x,y,z in zip(series,numerical,closed(t)):self.close(x,z);self.close(y,z)
if __name__=='__main__':unittest.main()
