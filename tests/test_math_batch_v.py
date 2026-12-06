"""Exact symbolic fixtures and independent numerical error-order checks."""
from decimal import Decimal,localcontext
from fractions import Fraction as F
import itertools,json,math,random,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def horner(coeff,x):
    result=coeff[0]
    for c in coeff[1:]:result=result*x+c
    return result
def value(tree,x):
    if isinstance(tree,(int,float)):return tree
    if tree=='x':return x
    op,*a=tree
    if op=='add':return value(a[0],x)+value(a[1],x)
    if op=='mul':return value(a[0],x)*value(a[1],x)
    if op=='pow':return value(a[0],x)**a[1]
    if op=='sin':return math.sin(value(a[0],x))
    if op=='cos':return math.cos(value(a[0],x))
    raise ValueError(op)
def differentiate(tree):
    if isinstance(tree,(int,float)):return 0
    if tree=='x':return 1
    op,*a=tree
    if op=='add':return ('add',differentiate(a[0]),differentiate(a[1]))
    if op=='mul':return ('add',('mul',differentiate(a[0]),a[1]),('mul',a[0],differentiate(a[1])))
    if op=='pow':return ('mul',('mul',a[1],('pow',a[0],a[1]-1)),differentiate(a[0]))
    if op=='sin':return ('mul',('cos',a[0]),differentiate(a[0]))
    raise ValueError(op)
EXAMPLES={'horner-polynomial-evaluation': 'For P=3x⁴−7x³+2x−5, coefficients are (3,−7,0,2,−5). At x=7/5, Horner returns −6177/625=−9.8832. Synthetic division by x−7/5 yields quotient coefficients (3,−14/5,−98/25,−436/125) and the same remainder.', 'continued-fractions': '491/173=[2;1,5,5,1,1,2]. Its convergents are 2/1,3/1,17/6,88/31,105/37,193/68,491/173. The later convergents improve the approximation and can be checked against all smaller-denominator fractions using the error |qα−p|.', 'finite-fields': 'Over ℤ₃, f=x²+1 has no root and is irreducible. With α²=−1=2, there are 9 elements a+bα. The product (1+2α)(2+α)=2α, while (1+α)⁻¹=2+α. The element 1+α has multiplicative order 8 and is primitive; α itself has order 4.', 'expression-trees-canonical-forms': 'The tree for (x+2)(x−3)+2x expands to x²+x−6, and factors as (x+3)(x−2). Both have coefficient vector (−6,1,1) in ascending powers. Repeatedly expanding products can create many intermediate terms before collection.', 'symbolic-differentiation-algorithm': 'For f(x)=(x²+1)sin(3x), recursive rules give f′=2x sin(3x)+3(x²+1)cos(3x). A plain-Python tree interpreter checks this derivative against central differences at several points.', 'root-finding-bracketing': 'f(x)=x³−3x−4 changes sign on [2,3] and is increasing there. Bisection, secant from 2 and 3, and false position converge to its unique root near 2.1958. Bisection halves its bracket every step; secant approaches its stated local superlinear order.', 'polynomial-interpolation': 'For f=x³−2x+3 at nodes (−2,.5,3), the quadratic interpolant is (3/2)x²+(7/2)x. At x=1 it gives 5 while f(1)=2; the error is (x+2)(x−.5)(x−3)=−3 there. Sampling 1/(1+16x²) on equispaced versus Chebyshev nodes illustrates growing endpoint error in the former.', 'numerical-ode-solvers': 'For y′=−1.7y+cos t,y(0)=.8, the exact solution is (1.7cos t+sin t)/3.89+(.8−1.7/3.89)e^(−1.7t). Euler, Heun and RK4 on [0,1] with h=.1,.05,.025 show approximate error factors 2,4,16 when h halves.'}
class BatchVTests(unittest.TestCase):
    def close(self,a,b,tol=1e-8):self.assertLessEqual(abs(a-b),tol)
    def test_example_fixtures(self):
        records={r['id']:r for r in json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}
        for slug,text in EXAMPLES.items():self.assertEqual(records[slug]['example'],text)
    def test_horner(self):
        coefficients=[3,-7,0,2,-5]
        for x in [F(-3,2),F(0),F(7,5),F(4,3)]:self.assertEqual(horner(coefficients,x),sum(c*x**(4-i) for i,c in enumerate(coefficients)))
        self.assertEqual(horner(coefficients,F(7,5)),F(-6177,625));quotient=[F(3),F(-14,5),F(-98,25),F(-436,125)]
        for x in (F(-2),F(1),F(3)):self.assertEqual((x-F(7,5))*horner(quotient,x)+F(-6177,625),horner(coefficients,x))
    def test_continued(self):
        a,b=491,173;coefficients=[]
        while b:q,r=divmod(a,b);coefficients.append(q);a,b=b,r
        self.assertEqual(coefficients,[2,1,5,5,1,1,2]);p0,p1,q0,q1=0,1,1,0;convergents=[];target=F(491,173)
        for a in coefficients:
            p0,p1=p1,a*p1+p0;q0,q1=q1,a*q1+q0;convergents.append(F(p1,q1))
            if q1>1:
                error=abs(q1*target-p1)
                for q in range(1,q1):
                    nearest=round(q*target);self.assertLessEqual(error,abs(q*target-nearest))
        self.assertEqual(convergents,[F(2),F(3),F(17,6),F(88,31),F(105,37),F(193,68),target])
    def test_fields(self):
        elements=list(itertools.product(range(3),repeat=2));zero=(0,0);one=(1,0)
        add=lambda x,y:((x[0]+y[0])%3,(x[1]+y[1])%3)
        multiply=lambda x,y:((x[0]*y[0]-x[1]*y[1])%3,(x[0]*y[1]+x[1]*y[0])%3)
        for x in elements:
            self.assertEqual(add(x,zero),x);self.assertEqual(multiply(x,one),x)
            if x!=zero:self.assertEqual(sum(multiply(x,y)==one for y in elements),1)
        for a,b,c in itertools.product(elements,repeat=3):
            self.assertEqual(multiply(a,multiply(b,c)),multiply(multiply(a,b),c));self.assertEqual(multiply(a,add(b,c)),add(multiply(a,b),multiply(a,c)))
        self.assertEqual(multiply((1,2),(2,1)),(0,2));self.assertEqual(multiply((1,1),(2,1)),one)
        x=one;seen=set()
        for _ in range(8):seen.add(x);x=multiply(x,(1,1))
        self.assertEqual((len(seen),x),(8,one))
    def test_trees(self):
        tree=('add',('mul',('add','x',2),('add','x',-3)),('mul',2,'x'));rng=random.Random(2204)
        for _ in range(100):
            x=rng.uniform(-4,4);self.close(value(tree,x),x*x+x-6);self.close(value(tree,x),(x+3)*(x-2))
    def test_symbolic(self):
        tree=('mul',('add',('pow','x',2),1),('sin',('mul',3,'x')));derivative=differentiate(tree)
        for x in (-1.3,-.2,0,.7,1.8):
            h=1e-5;finite=(value(tree,x+h)-value(tree,x-h))/(2*h);exact=2*x*math.sin(3*x)+3*(x*x+1)*math.cos(3*x)
            self.close(value(derivative,x),exact);self.close(finite,exact,1e-6)
    def test_roots(self):
        with localcontext() as ctx:
            ctx.prec=70;f=lambda x:x*x*x-3*x-4;lo,hi=Decimal(2),Decimal(3)
            for _ in range(220):
                mid=(lo+hi)/2
                if f(mid)>0:hi=mid
                else:lo=mid
            root=(lo+hi)/2;self.close(float(root),2.1958,.0001)
            # Secant errors against the independent high-precision bracket.
            a,b=Decimal(2),Decimal(3);errors=[]
            for _ in range(12):
                denominator=f(b)-f(a)
                if not denominator: break  # Rounded iterates have reached working precision.
                c=b-f(b)*(b-a)/denominator;errors.append(abs(c-root));a,b=b,c
            orders=[]
            for a,b,c in zip(errors,errors[1:],errors[2:]):
                if a>b>c>Decimal('1e-45'):orders.append(float((c/b).ln()/(b/a).ln()))
            self.assertTrue(any(abs(order-(1+math.sqrt(5))/2)<.05 for order in orders[-4:]))
            a,b=Decimal(2),Decimal(3);previous=b-a
            for _ in range(30):
                mid=(a+b)/2
                if f(mid)>0:b=mid
                else:a=mid
                self.assertEqual(b-a,previous/2);previous=b-a
            a,b=Decimal(2),Decimal(3)
            for _ in range(80):
                x=(a*f(b)-b*f(a))/(f(b)-f(a))
                if f(x)>0:b=x
                else:a=x
            self.assertLess(abs(x-root),Decimal('1e-15'))
    def interpolate(self,xs,ys,x):
        return sum(yi*math.prod((x-xj)/(xi-xj) for j,xj in enumerate(xs) if j!=i) for i,(xi,yi) in enumerate(zip(xs,ys)))
    def test_interpolation(self):
        xs=[-2,.5,3];ys=[x**3-2*x+3 for x in xs]
        for x in xs+[1,1.7]:self.close(self.interpolate(xs,ys,x),1.5*x*x+3.5*x)
        self.close(self.interpolate(xs,ys,1),5)
        errors=[];cheb=[];f=lambda x:1/(1+16*x*x)
        for n in (8,16):
            equi=[-1+2*i/n for i in range(n+1)];nodes=[math.cos((2*i+1)*math.pi/(2*(n+1))) for i in range(n+1)]
            errors.append(max(abs(self.interpolate(equi,list(map(f,equi)),x)-f(x)) for x in [-1+2*j/500 for j in range(501)]))
            cheb.append(max(abs(self.interpolate(nodes,list(map(f,nodes)),x)-f(x)) for x in [-1+2*j/500 for j in range(501)]))
        self.assertGreater(errors[1],errors[0]);self.assertLess(cheb[1],errors[1])
    def test_odes(self):
        f=lambda t,y:-1.7*y+math.cos(t)
        exact=lambda t:(1.7*math.cos(t)+math.sin(t))/3.89+(.8-1.7/3.89)*math.exp(-1.7*t)
        for method,order in [('Euler',1),('Heun',2),('RK4',4)]:
            errors=[]
            for n in (10,20,40):
                y=.8;h=1/n
                for i in range(n):
                    t=i*h;k1=f(t,y)
                    if method=='Euler':y+=h*k1
                    elif method=='Heun':y+=h*(k1+f(t+h,y+h*k1))/2
                    else:
                        k2=f(t+h/2,y+h*k1/2);k3=f(t+h/2,y+h*k2/2);k4=f(t+h,y+h*k3);y+=h*(k1+2*k2+2*k3+k4)/6
                errors.append(abs(y-exact(1)))
            for a,b in zip(errors,errors[1:]):self.assertTrue(.8*2**order<a/b<1.25*2**order)
        self.assertGreater(abs((1-.04*80)**20),1);self.assertLess(abs((1-.01*80)**20),1)
if __name__=='__main__':unittest.main()
