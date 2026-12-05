"""Independent fixtures for the Batch A text formulas.

No runtime math engine is introduced. Simpson quadrature and central finite
differences are independent of the closed forms printed in the catalog.
Smooth bounded fixtures use 1e-8 absolute/relative tolerance (O(h^2) differences,
O(h^4) quadrature); singular endpoints use explicit smooth substitutions.
Infinite integrals use analytic tail bounds and series use remainder bounds.
These fixtures support, but do not replace, the stated analytic hypotheses.
"""
import cmath
from fractions import Fraction
import json
import math
from pathlib import Path
import random
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


def quad(f, a, b, n=2048):
    """Composite Simpson, including complex integrands; n must be even."""
    if n <= 0 or n % 2:
        raise ValueError('positive even subdivision count required')
    h = (b-a)/n
    return h/3*(f(a)+f(b)+4*sum(f(a+k*h) for k in range(1,n,2))
                +2*sum(f(a+k*h) for k in range(2,n,2)))


def diff(f, x, h=1e-5):
    return (f(x+h)-f(x-h))/(2*h)


class BatchAMathTests(unittest.TestCase):
    def close(self, actual, expected, tol=1e-8):
        self.assertLessEqual(abs(actual-expected), tol*(1+abs(expected)))

    def test_exponents(self):
        rng = random.Random(2718)
        for _ in range(40):
            b,c = rng.uniform(.3,3),rng.uniform(.3,3)
            x,y = rng.uniform(-2,2),rng.uniform(-2,2)
            for left,right in [
                (b**x*b**y,b**(x+y)), (b**x/b**y,b**(x-y)),
                ((b**x)**y,b**(x*y)), ((b*c)**x,b**x*c**x),
                ((b/c)**x,b**x/c**x), (b**0,1), (b**(-x),1/b**x),
                (math.sqrt(x*x),abs(x)),
                (math.exp(x)+math.exp(y),math.exp(x)*(1+math.exp(y-x)))]:
                self.close(left,right,1e-12)
            for m in (-3,0,5):
                for n in (1,2,3,4):
                    self.close(b**(m/n),(b**m)**(1/n),1e-12)
        cycle = (1,1j,-1,-1j)
        for n in range(-40,41):
            self.assertEqual(1j**n,cycle[n%4])
            self.assertEqual(1j**(n+4),1j**n)
        self.assertEqual(1/1j,-1j)
        self.assertEqual(4**1.5,8)
        self.assertNotEqual(math.exp(0)+math.exp(0),math.exp(0+0))
        # Negative-base unrestricted power rule is false even for real results.
        self.assertNotEqual(((-1)**2)**.5,(-1)**(2*.5))

    def test_logarithms(self):
        for b in (.5,2,3,math.e):
            log = lambda x: math.log(x,b)
            for x,y,r in ((.2,7,-1.5),(9,27,2),(1,1,0)):
                self.close(log(x*y),log(x)+log(y),1e-12)
                self.close(log(x/y),log(x)-log(y),1e-12)
                self.close(log(x**r),r*log(x),1e-12)
                self.close(log(x),math.log(x)/math.log(b),1e-12)
                self.close(x**log(y),y**log(x),1e-12)
        self.close(math.log(8,.5),-3)
        for invalid in (0,-1):
            with self.assertRaises(ValueError): math.log(invalid)
        with self.assertRaises(ZeroDivisionError): math.log(2,1)

    def test_derivatives(self):
        # Direct finite differences of the original functions, not primitives.
        rules = [
            (lambda x:x**2.7,lambda x:2.7*x**1.7,(.2,.8,2)),
            (lambda x:x**-2,lambda x:-2*x**-3,(-2,-.7,.5)),
            (lambda x:math.log(abs(x)),lambda x:1/x,(-2,-.7,.5)),
            (math.sqrt,lambda x:1/(2*math.sqrt(x)),(.2,1,3)),
            (lambda x:math.exp(1.3*x-.4),lambda x:1.3*math.exp(1.3*x-.4),(-1,0,1)),
            (lambda x:2.4**x,lambda x:2.4**x*math.log(2.4),(-1,0,1)),
            (lambda x:math.exp(-1.7*x*x),lambda x:-3.4*x*math.exp(-1.7*x*x),(-1,0,1)),
            (math.sin,math.cos,(-1,0,1)),
            (math.cos,lambda x:-math.sin(x),(-1,0,1)),
            (math.tan,lambda x:1/math.cos(x)**2,(-.7,0,.7)),
            (math.atan,lambda x:1/(1+x*x),(-2,0,2)),
            (math.asin,lambda x:1/math.sqrt(1-x*x),(-.8,0,.8)),
            (lambda x:math.log(3+x*x),lambda x:2*x/(3+x*x),(-2,0,2)),
            # f=x²+2, g=exp(-2x²): product + nested chain.
            (lambda x:(x*x+2)*math.exp(-2*x*x),
             lambda x:(2*x-4*x*(x*x+2))*math.exp(-2*x*x),(-1,0,1)),
            # Independent quotient fixture f=sin x, g=x²+2.
            (lambda x:math.sin(x)/(x*x+2),
             lambda x:(math.cos(x)*(x*x+2)-2*x*math.sin(x))/(x*x+2)**2,(-1,0,1)),
            # Chain fixture exp(sin x).
            (lambda x:math.exp(math.sin(x)),
             lambda x:math.exp(math.sin(x))*math.cos(x),(-1,0,1)),
            # f=exp, f^{-1}=ln: inverse derivative at y.
            (math.log,lambda y:1/math.exp(math.log(y)),(.3,1,4)),
        ]
        for f,derivative,points in rules:
            for x in points:
                with self.subTest(rule=rules.index((f,derivative,points)),x=x):
                    self.close(diff(f,x),derivative(x))
        self.close(diff(lambda x:(x*x+2)*math.exp(-2*x*x),1),-10*math.exp(-2))
        # Nonzero-derivative hypothesis matters: inverse of x³ has infinite slope at 0.
        self.assertGreater(diff(lambda y:math.copysign(abs(y)**(1/3),y),0),1000)
        with self.assertRaises(ValueError): math.asin(1.1)

    def test_kernel_derivatives(self):
        # k=0..5 via Cauchy's coefficient quadrature, independent of repeated
        # central differences (which become cancellation-prone at high order).
        # Entire kernels: radius .6; 128 trapezoid nodes make alias tails tiny.
        for imaginary in (False,True):
            for x in (-1.3,0,2):
                multiplier = 1j*x if imaginary else x
                for k in range(6):
                    t,r,n=.2,.6,128
                    coefficient=sum(cmath.exp(multiplier*(t+r*cmath.exp(2j*math.pi*m/n)))
                                    *cmath.exp(-2j*math.pi*k*m/n) for m in range(n))/n/r**k
                    self.close(math.factorial(k)*coefficient,
                               multiplier**k*cmath.exp(multiplier*t),1e-9)
                f=lambda u:cmath.exp(multiplier*u)
                self.close(diff(f,.4),multiplier*f(.4))
        # Finite-support expectation: justified derivatives recover moments.
        values,weights=(-2,1,3),(.2,.5,.3)
        for imaginary in (False,True):
            for k in range(4):
                moment=sum(p*x**k for x,p in zip(values,weights))
                def transform(z):
                    return sum(p*cmath.exp((1j if imaginary else 1)*z*x)
                               for x,p in zip(values,weights))
                radius,n=.4,128
                coefficient=sum(transform(radius*cmath.exp(2j*math.pi*m/n))
                                *cmath.exp(-2j*math.pi*k*m/n) for m in range(n))/n/radius**k
                self.close(math.factorial(k)*coefficient,
                           (1j**k if imaginary else 1)*moment,1e-9)

    def test_antiderivatives(self):
        a,b,u=1.7,-.4,1.3
        entries=[
            (lambda x:x**2.3,lambda x:x**3.3/3.3,.4,1.8),
            (lambda x:1/x,lambda x:math.log(abs(x)),-2,-.5),
            (lambda x:math.exp(a*x+b),lambda x:math.exp(a*x+b)/a,-.5,.8),
            (lambda x:2.3**x,lambda x:2.3**x/math.log(2.3),-.5,.8),
            (math.sin,lambda x:-math.cos(x),-.7,1.2),
            (math.cos,math.sin,-.7,1.2),
            (lambda x:1/math.cos(x)**2,math.tan,-.7,.7),
            (lambda x:1/(1+x*x),math.atan,-1,2),
            (lambda x:1/math.sqrt(1-x*x),math.asin,-.7,.8),
            (lambda x:math.log(x)/x,lambda x:math.log(x)**2/2,.4,2.4),
            (lambda x:math.log(x)/x**2,lambda x:-(math.log(x)+1)/x,.4,2.4),
            (lambda x:x*math.exp(-a*x*x),lambda x:-math.exp(-a*x*x)/(2*a),-.5,1.2),
            (lambda x:cmath.exp(1j*u*x),lambda x:cmath.exp(1j*u*x)/(1j*u),-.5,1.2),
        ]
        for i,(f,F,left,right) in enumerate(entries):
            with self.subTest(entry=i):
                self.close(quad(f,left,right),F(right)-F(left))
                self.close(diff(F,(left+right)/2),f((left+right)/2))
        for f,F in [(lambda x:math.exp(b),lambda x:math.exp(b)*x),
                    (lambda x:x,lambda x:x*x/2),(lambda x:1,lambda x:x)]:
            self.close(quad(f,-1,2),F(2)-F(-1))
        self.close(quad(lambda x:math.log(x)/x,1,math.exp(2)),2)
        self.close(quad(lambda x:x*math.exp(-3*x*x),0,1),(1-math.exp(-3))/6)
        # +C leaves derivatives unchanged; distinct half-line constants allowed.
        self.close(diff(lambda x:math.log(abs(x))+7,-2),-.5)

    def test_integration_techniques(self):
        u=lambda x:x*x
        du=lambda x:2*x
        v=math.sin
        dv=math.cos
        left,right=-.4,1.3
        self.close(quad(lambda x:u(x)*dv(x),left,right),
                   u(right)*v(right)-u(left)*v(left)-quad(lambda x:du(x)*v(x),left,right))
        # g=x² reverses orientation on the negative half-line.
        self.close(quad(lambda x:math.exp(x*x)*2*x,-1,-.2),quad(math.exp,1,.04))
        self.close(quad(lambda x:x*math.exp(-2*x),0,1),(1-3*math.exp(-2))/4)
        # Smooth substitutions x=exp(t) at infinity and x=exp(-t) near zero.
        # Tail after T=60 is < 2e-13 for slowest exponent .5.
        T=60
        for p in (1.5,2,3):
            self.close(quad(lambda t:math.exp((1-p)*t),0,T,8192),1/(p-1))
        for p in (-1,0,.5):
            self.close(quad(lambda t:math.exp((p-1)*t),0,T,8192),1/(1-p))
        # Boundary p=1 has truncated integral T; wrong-side cases grow.
        self.close(quad(lambda t:1,0,20),20)
        for p in (.5,1):
            f=lambda t:math.exp((1-p)*t)
            self.assertGreater(quad(f,0,12),quad(f,0,6)+5)
        for p in (1,1.5):
            f=lambda t:math.exp((p-1)*t)
            self.assertGreater(quad(f,0,12),quad(f,0,6)+5)

    def test_leibniz_rule(self):
        # Quadrature original integral; compare finite differences to all 3 terms.
        a=lambda x:x
        b=lambda x:2*x
        f=lambda t,x:t+x*x
        integral=lambda x:quad(lambda t:f(t,x),a(x),b(x))
        for x in (-1,0,2):
            rule=2*f(b(x),x)-f(a(x),x)+quad(lambda t:2*x,a(x),b(x))
            self.close(diff(integral,x),rule)
            self.close(rule,3*x+3*x*x)
        self.close(diff(integral,2),18)
        moving=lambda x:quad(lambda t:math.exp(t*t),1,math.sin(x))
        for x in (-.5,0,.7):
            self.close(diff(moving,x),math.exp(math.sin(x)**2)*math.cos(x))
        self.close(diff(lambda x:quad(lambda t:1,0,x*x),2),4)

    def test_interchanging_limits(self):
        # Nonnegative Tonelli fixture on a compact rectangle, both orders.
        f=lambda x,y:(1+x*y)**2
        xy=quad(lambda x:quad(lambda y:f(x,y),0,1,32),0,2,32)
        yx=quad(lambda y:quad(lambda x:f(x,y),0,2,32),0,1,32)
        self.close(xy,yx)
        # Signed absolutely integrable fixture (Fubini).
        signed=lambda x,y:x-y*y
        self.close(quad(lambda x:quad(lambda y:signed(x,y),0,1,32),0,1,32),1/6)
        self.close(quad(lambda y:quad(lambda x:signed(x,y),0,1,32),0,1,32),1/6)
        # Domination example: tails ≤ (T+1)e^-T for derivative, e^-T for value.
        integral=lambda x:quad(lambda t:math.exp(-x*t),0,40,8192)
        self.close(diff(integral,2),-.25)
        self.close(quad(lambda t:-t*math.exp(-2*t),0,40,8192),-.25)
        self.close(quad(lambda t:t*math.exp(-t),0,40,8192),1)
        # Counterexample: inner integrals resolved analytically using
        # f=∂_y[y/(x²+y²)]=−∂_x[x/(x²+y²)]. Check original kernels numerically
        # away from the singular corner, then integrate the endpoint results.
        kernel=lambda x,y:(x*x-y*y)/(x*x+y*y)**2
        for x in (.2,.5,.9):
            self.close(quad(lambda y:kernel(x,y),0,1),1/(1+x*x))
            self.close(quad(lambda t:kernel(t,x),0,1),-1/(1+x*x))
        self.close(quad(lambda x:1/(1+x*x),0,1),math.pi/4)
        self.close(quad(lambda y:-1/(1+y*y),0,1),-math.pi/4)
        # On the sector 0<θ<π/8, |f| r dr dθ=cos(2θ) dr/r dθ:
        # each halving annulus contributes the same positive mass; no ∫|f|.
        angular=quad(lambda theta:math.cos(2*theta),0,math.pi/8)
        for k in range(1,5):
            mass=angular*quad(lambda r:1/r,2**(-k),2**(1-k))
            self.close(mass,math.sin(math.pi/4)/2*math.log(2))
        # Spike sequence tends to zero at any fixed t>0 but its mass stays 1.
        for n in (4,16,64):
            self.close(quad(lambda t:n,0,1/n),1)
        self.assertEqual(64 if .2 < 1/64 else 0,0)

    def test_exponential_integrals(self):
        for lam in (.7,2,3):
            primitives=[
                (lambda x:x*math.exp(-lam*x),
                 lambda x:-math.exp(-lam*x)*(x/lam+1/lam**2)),
                (lambda x:x*x*math.exp(-lam*x),
                 lambda x:-math.exp(-lam*x)*(x*x/lam+2*x/lam**2+2/lam**3))]
            for f,F in primitives:
                self.close(quad(f,-.4,2),F(2)-F(-.4))
                self.close(diff(F,.8),f(.8))
            for a in (-1,0,2):
                self.close(quad(lambda x:math.exp(-lam*x),a,a+60/lam,8192),math.exp(-lam*a)/lam)
            for n in range(7):
                # Set t=λx. At t=60, remaining gamma tail is
                # e^-60 n! Σ_(k=0)^n 60^k/k!, < 5e-16 for n≤6.
                tail=math.exp(-60)*math.factorial(n)*sum(60**k/math.factorial(k) for k in range(n+1))
                self.assertLess(tail,5e-16)
                val=quad(lambda t:t**n*math.exp(-t),0,60,8192)/lam**(n+1)
                self.close(val,math.factorial(n)/lam**(n+1))
        self.close(quad(lambda x:x**3*math.exp(-2*x),0,30,8192),3/8)
        # λ=0 indefinite cases.
        self.close(quad(lambda x:x,1,3),(3**2-1)/2)
        self.close(quad(lambda x:x*x,1,3),(3**3-1)/3)

    def test_gaussian_integrals(self):
        rng=random.Random(31415)
        for _ in range(12):
            a,b,c=rng.uniform(.5,3),rng.uniform(-2,2),rng.uniform(-1,1)
            for x in (-2,0,3):
                self.close(-a*x*x+b*x+c,-a*(x-b/(2*a))**2+c+b*b/(4*a),1e-12)
            # Standardized endpoints ±9: relative discarded Gaussian tail
            # < e^-81/9. Integral uses original exponent, not completed square.
            center=b/(2*a)
            val=quad(lambda x:math.exp(-a*x*x+b*x+c),center-9/math.sqrt(a),center+9/math.sqrt(a))
            self.close(val,math.sqrt(math.pi/a)*math.exp(c+b*b/(4*a)))
            self.close(quad(lambda x:math.exp(-a*x*x),0,9/math.sqrt(a)),math.sqrt(math.pi/a)/2)
            self.close(quad(lambda x:x*math.exp(-a*x*x),0,9/math.sqrt(a)),1/(2*a))
        self.close(quad(lambda x:math.exp(-2*x*x+8*x-5),-5,9),math.exp(3)*math.sqrt(math.pi/2))
        # Non-diagonal A = [[a,b],[b,c]], integrate original 2D kernel.
        # Tail outside [-10,10]² bounded by a radial Gaussian for λ_min≥1.
        for a,b,c in ((4,1,2),(2,.5,3),(1,0,1)):
            det=a*c-b*b
            value=quad(lambda x:quad(lambda y:math.exp(-(a*x*x+2*b*x*y+c*y*y)/2),-10,10,256),-10,10,256)
            self.close(value,2*math.pi/math.sqrt(det))
        # d=1 and d=3 diagonal cases, product quadrature vs normalization.
        for diagonal in ((3,),(.7,2,4)):
            value=math.prod(quad(lambda x:math.exp(-lam*x*x/2),-12,12) for lam in diagonal)
            self.close(value,(2*math.pi)**(len(diagonal)/2)/math.sqrt(math.prod(diagonal)))
        # det(-I)=1 in 2D, but its integrand grows instead of decaying.
        self.assertEqual((-1)*(-1),1)
        self.assertGreater(math.exp(3**2/2),math.exp(2**2/2))
        # Singular diag(1,0): mass grows linearly with undamped width.
        line=quad(lambda x:math.exp(-x*x/2),-10,10)
        self.close(4*line,2*(2*line))

    def test_jacobians_and_densities(self):
        # Nonlinear h=(u²+v,uv): finite differences of map vs determinant.
        for u,v in ((1,.2),(2,-.4),(.7,.8)):
            xu=diff(lambda t:t*t+v,u)
            xv=diff(lambda t:u*u+t,v)
            yu=diff(lambda t:t*v,u)
            yv=diff(lambda t:u*t,v)
            self.close(xu*yv-xv*yu,2*u*u-v)
        # Orientation-reversing map from unit square; F=x²+y.
        lhs=quad(lambda x:quad(lambda y:x*x+y,-3,0,32),0,2,32)
        rhs=quad(lambda u:quad(lambda v:((2*u)**2-3*v)*6,0,1,32),0,1,32)
        self.close(lhs,rhs)
        self.assertEqual(abs(2*(-3)),6)
        # Polar determinant from numerical map derivatives.
        for r,theta in ((.5,.2),(2,1.3),(0,.8)):
            xr=diff(lambda s:s*math.cos(theta),r)
            xt=diff(lambda t:r*math.cos(t),theta)
            yr=diff(lambda s:s*math.sin(theta),r)
            yt=diff(lambda t:r*math.sin(t),theta)
            self.close(xr*yt-xt*yr,r)
        for R in (0,.7,3):
            self.close(quad(lambda r:2*math.pi*r,0,R),math.pi*R*R)
            slices=quad(lambda z:math.pi*(R*R-z*z),-R,R)
            self.close(slices,4*math.pi*R**3/3)
        # Y=X², X uniform(-2,2). y=s² removes the endpoint singularity:
        # (1/(4√y))dy = (1/2)ds for s>0. Compare mass and first moment
        # to original-variable integration and to CDF event lengths.
        self.close(quad(lambda s:.5,0,2),1)
        self.close(quad(lambda s:.5*s*s,0,2),quad(lambda x:x*x/4,-2,2))
        for y in (.04,1,3,4):
            branch_mass=quad(lambda s:.5,0,math.sqrt(y))
            event_mass=(math.sqrt(y)-(-math.sqrt(y)))/4
            self.close(branch_mass,event_mass)
            self.close((1/4)/(2*math.sqrt(y))+(1/4)/(2*math.sqrt(y)),1/(4*math.sqrt(y)))
        # Flat piece Y=max(X,0): half mass at zero plus half continuous.
        self.close(.5+quad(lambda y:.5,0,1),1)
        self.close(quad(lambda x:max(x,0)/2,-1,1),quad(lambda y:y/2,0,1))

    def test_series_and_sums(self):
        for n in range(51):
            self.assertEqual(sum(range(1,n+1)),n*(n+1)//2)
        for N in range(1,12):
            for M in range(N,30):
                self.assertEqual(sum(range(N,M+1)),M*(M+1)//2-(N-1)*N//2)
                self.assertEqual(sum((Fraction(1,k)-Fraction(1,k+1) for k in range(N,M+1)),Fraction(0)),Fraction(1,N)-Fraction(1,M+1))
                self.assertEqual(math.prod(Fraction(k,k+1) for k in range(N,M+1)),Fraction(N,M+1))
        for n in (0,1,7,20):
            for r in (Fraction(-2),Fraction(0),Fraction(1,3),Fraction(1),Fraction(2)):
                expected=n+1 if r==1 else (1-r**(n+1))/(1-r)
                self.assertEqual(sum(r**k for k in range(n+1)),expected)
        for r in (-.8,-.3,0,.5,.8):
            # 300 terms: geometric tail < 2e-28, weighted < 6e-26.
            self.close(sum(r**k for k in range(300)),1/(1-r),1e-12)
            self.close(sum(k*r**k for k in range(1,300)),r/(1-r)**2,1e-12)
        for n in (1,2,7,30,1000):
            H=sum(Fraction(1,k) for k in range(1,n+1))
            self.assertLessEqual(math.log(n+1),float(H))
            self.assertLessEqual(float(H),1+math.log(n))
        for x in (-5,-1,0,.7,3,5):
            # Degree 60: Taylor remainder ≤ e^5 5^61/61! < 2e-39.
            self.assertLess(math.exp(5)*5**61/math.factorial(61),2e-39)
            self.close(sum(x**k/math.factorial(k) for k in range(61)),math.exp(x),1e-12)
        self.assertEqual(sum(range(6,15)),90)
        self.assertEqual(Fraction(1,4)-Fraction(1,10),Fraction(3,20))
        # Divergent geometric terms fail to vanish at the boundary/outside.
        for r in (-2,-1,1,2):
            self.assertGreaterEqual(abs(r**20),1)

    def test_trigonometry(self):
        for theta in (-7,-math.pi,-.3,0,math.pi/3,9):
            z=cmath.exp(1j*theta)
            self.close(z,math.cos(theta)+1j*math.sin(theta),1e-12)
            self.close((z+z.conjugate())/2,math.cos(theta),1e-12)
            self.close((z-z.conjugate())/(2j),math.sin(theta),1e-12)
            self.close(math.sin(theta)**2+math.cos(theta)**2,1,1e-12)
            for r in (-2,0,.5,1,2):
                self.close(abs(1-r*cmath.exp(-1j*theta))**2,1+r*r-2*r*math.cos(theta),1e-12)
            for b in (-2,0,.7):
                self.close(math.cos(theta)*math.cos(b),(math.cos(theta-b)+math.cos(theta+b))/2,1e-12)
        self.close(abs(1-.5*cmath.exp(-1j*math.pi/3))**2,.75)
        self.close(abs(1-cmath.exp(-1j*math.pi))**2,4)

    def test_floor_ceiling_modulo(self):
        # Exact rational grid, including integer and negative boundaries.
        for numerator in range(-100,101):
            for denominator in (1,2,3,7,10):
                x=Fraction(numerator,denominator)
                # Brute-force order definition, independent of floor division.
                q=max(k for k in range(-102,103) if k<=x)
                c=min(k for k in range(-102,103) if k>=x)
                self.assertEqual(math.floor(x),q)
                self.assertEqual(math.ceil(x),c)
                self.assertTrue(x-1<q<=x<=c<x+1)
                self.assertEqual(c,-math.floor(-x))
        for n in range(-50,51):
            for m in range(1,13):
                candidates=[r for r in range(m) if (n-r)%m==0]
                self.assertEqual(candidates,[n%m])
                self.assertEqual(n,m*math.floor(Fraction(n,m))+n%m)
                self.assertTrue(0<=n%m<m)
        self.assertEqual((-17//5,-17%5),(-4,3))
        with self.assertRaises(ZeroDivisionError): _=1%0
        # Execute the actual JavaScript remainder semantics described in text.
        js='const n=-17,m=5; console.log(JSON.stringify([n%m,((n%m)+m)%m]));'
        result=subprocess.run(['node','-e',js],text=True,capture_output=True,check=True)
        self.assertEqual(json.loads(result.stdout),[-2,3])


if __name__ == '__main__':
    unittest.main()
