"""Independent trigonometry fixtures with static published-example binding."""
import cmath,itertools,json,math,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EXAMPLES={'unit-circle-radian-measure': 'At θ=7π/6, the unit point is (−√3/2,−1/2). On a circle of radius 9/2, the corresponding arc length is 21π/4. The tangent there is 1/√3.', 'trig-function-graphs': 'y=−2sin(3x−π/2)+4 has amplitude 2, period 2π/3, shift π/6 and midline 4. At x=π/6 the value is 4; at x=π/3 it is 2. Its range is [2,6]. The graph tan(3x) has asymptotes x=π/6+kπ/3.', 'inverse-trig-functions': 'sin(arccos(−3/5))=4/5 because arccos returns a second-quadrant angle. Also arcsin(sin(5π/6))=π/6, not 5π/6, since the principal sine-inverse range is [−π/2,π/2].', 'trig-equations': '2sin²x−sin x−1=(2sin x+1)(sin x−1). On [0,2π), solutions are π/2,7π/6,11π/6. The full real solution adds 2πk to each representative.', 'law-of-sines-cosines': 'For A=35°, a=8 and b=11, sin B=11sin35°/8. Both B=arcsin(11sin35°/8) and 180°−arcsin(11sin35°/8) give valid triangles. For each choose C=145°−B and c=8sin C/sin35°; their areas are 44sin C.', 'polar-coordinates': '(r,θ)=(−4,π/3) gives (x,y)=(−2,−2√3), also represented by (4,4π/3). The cardioid r=2(1+cosθ) passes through (0,2) at θ=π/2. The rose r=3cos(2θ) has four petals.', 'parametric-equations': 'x(t)=1+6t, y(t)=2+9t−4t², t≥0 until landing at y=0. Eliminating t gives y=2+(3/2)(x−1)−(x−1)²/9. The highest point occurs at t=9/8, with x=31/4 and y=113/16. Landing is at t=(9+√113)/8.', 'conic-sections': '(x−2)²/25+(y+1)²/9=1 has foci (−2,−1),(6,−1) and eccentricity 4/5; its focus-distance sum is 10. The hyperbola (x+1)²/16−(y−2)²/9=1 has foci (−6,2),(4,2). The parabola (y−1)²=12(x+2) has focus (1,1) and directrix x=−5.', 'vectors-in-the-plane': 'A force F=(−6,8) has magnitude 10 and unit direction (−3/5,4/5). For v=(7,2), F·v=−26 and proj_v F=(−26/53)(7,2). Their angle is arccos(−26/(10√53)).', 'complex-polar-de-moivre': 'Let z=2cis(.7), w=3cis(−.4). Their product is 6cis(.3), and z⁴=16cis(2.8). The three cube roots of z have magnitude 2^(1/3) and arguments (.7+2πk)/3 for k=0,1,2.', 'arithmetic-geometric-sequences': 'With a₁=7,d=−3, the eighth arithmetic term is −14 and the first eight sum to −28. With a₁=5,r=−.4, the first six geometric terms sum to 3.5568 and the infinite sum is 25/7.'}
class BatchNTests(unittest.TestCase):
    def close(self,a,b,tol=1e-9):self.assertLessEqual(abs(a-b),tol)
    def test_example_fixtures(self):
        records={r['id']:r for r in json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}
        for slug,text in EXAMPLES.items():self.assertEqual(records[slug]['example'],text)
    def test_circle(self):
        angles=[0,math.pi/6,math.pi/4,math.pi/3,math.pi/2];sin=[0,.5,math.sqrt(2)/2,math.sqrt(3)/2,1];cos=sin[::-1]
        for a,s,c in zip(angles,sin,cos):self.close(math.sin(a),s);self.close(math.cos(a),c)
        self.close(math.sin(7*math.pi/6),-.5);self.close(math.cos(7*math.pi/6),-math.sqrt(3)/2);self.close(4.5*7*math.pi/6,21*math.pi/4)
    def test_graphs(self):
        f=lambda x:-2*math.sin(3*x-math.pi/2)+4
        self.close(f(math.pi/6),4);self.close(f(math.pi/3),2)
        for x in [-2+i*.07 for i in range(70)]:self.close(f(x+2*math.pi/3),f(x));self.assertTrue(2-1e-12<=f(x)<=6+1e-12)
        self.assertGreater(abs(math.tan(3*(math.pi/6-1e-6))),1e5)
    def test_inverse_trig(self):
        self.close(math.sin(math.acos(-3/5)),4/5);self.close(math.asin(math.sin(5*math.pi/6)),math.pi/6)
        for x in [-1+i/20 for i in range(41)]:self.close(math.sin(math.asin(x)),x);self.close(math.cos(math.acos(x)),x)
    def test_equations(self):
        base=[math.pi/2,7*math.pi/6,11*math.pi/6]
        for x,k in itertools.product(base,range(-4,5)):
            s=math.sin(x+2*math.pi*k);self.close(2*s*s-s-1,0)
        self.assertEqual(len({round(x,8) for x in base}),3)
    def test_triangles(self):
        a,b,A=8,11,math.radians(35);B=math.asin(b*math.sin(A)/a);sides=[]
        for angle in (B,math.pi-B):
            C=math.pi-A-angle;self.assertGreater(C,0);c=a*math.sin(C)/math.sin(A);sides.append(c)
            self.close(c*c,a*a+b*b-2*a*b*math.cos(C));self.close(a*a,b*b+c*c-2*b*c*math.cos(A))
            sem=(a+b+c)/2;area=math.sqrt(sem*(sem-a)*(sem-b)*(sem-c));self.close(area,.5*a*b*math.sin(C))
        self.assertGreater(abs(sides[0]-sides[1]),1)
    def test_polar(self):
        r,theta=-4,math.pi/3;x,y=r*math.cos(theta),r*math.sin(theta);self.close(x,-2);self.close(y,-2*math.sqrt(3))
        for r in (1,3,7):
            for theta in (-2,-.7,.4,2.8):
                x,y=r*math.cos(theta),r*math.sin(theta);rr=math.hypot(x,y);tt=math.atan2(y,x);self.close(rr,r);self.close(rr*math.cos(tt),x);self.close(rr*math.sin(tt),y)
        self.close(2*(1+math.cos(math.pi/2)),2)
    def test_parametric(self):
        for t in (0,.3,1,1.9):
            x,y=1+6*t,2+9*t-4*t*t;self.close(y,2+1.5*(x-1)-(x-1)**2/9)
        top=9/8;self.close(1+6*top,31/4);self.close(2+9*top-4*top*top,113/16)
        land=(9+math.sqrt(113))/8;self.close(2+9*land-4*land*land,0)
    def test_conics(self):
        for t in [.2*i for i in range(30)]:
            x,y=2+5*math.cos(t),-1+3*math.sin(t);self.close(math.hypot(x+2,y+1)+math.hypot(x-6,y+1),10)
            x,y=-1+4*math.cosh(t/4),2+3*math.sinh(t/4);self.close(abs(math.hypot(x+6,y-2)-math.hypot(x-4,y-2)),8)
        for y in (-4,0,1,5):
            x=(y-1)**2/12-2;self.close(math.hypot(x-1,y-1),abs(x+5))
    def test_vectors(self):
        f=[-6,8];v=[7,2];inner=sum(a*b for a,b in zip(f,v));self.assertEqual(inner,-26);self.close(math.hypot(*f),10)
        proj=[inner/53*x for x in v];res=[a-b for a,b in zip(f,proj)];self.close(sum(a*b for a,b in zip(res,v)),0)
        theta=math.acos(inner/(10*math.sqrt(53)));self.assertGreater(theta,math.pi/2)
    def test_complex(self):
        z=2*cmath.exp(.7j);w=3*cmath.exp(-.4j);self.close(z*w,6*cmath.exp(.3j));self.close(z*z*z*z,16*cmath.exp(2.8j))
        roots=[2**(1/3)*cmath.exp(1j*(.7+2*math.pi*k)/3) for k in range(3)]
        for r in roots:self.close(r*r*r,z)
        self.assertTrue(all(abs(a-b)>1 for a,b in itertools.combinations(roots,2)))
    def test_sequences(self):
        arithmetic=[7-3*k for k in range(8)];self.assertEqual((arithmetic[-1],sum(arithmetic)),(-14,-28))
        self.close(sum(5*(-.4)**k for k in range(6)),3.5568)
        for n in range(1,30):self.close(sum(5*(-.4)**k for k in range(n)),5*(1-(-.4)**n)/1.4)
        self.close(sum(5*(-.4)**k for k in range(100)),25/7)
if __name__=='__main__':unittest.main()
