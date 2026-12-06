"""Independent vector-calculus fixtures, seeded sampling and explicit orientation."""
import json,math,random,unittest
from pathlib import Path
from test_math_batch_h import simpson,dot,solve
ROOT=Path(__file__).resolve().parents[1]
def cross(u,v):return [u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
def norm(x):return math.sqrt(dot(x,x))
EXAMPLES={'vectors-3d-dot-cross': 'For u=(2,−1,3), v=(1,4,−2), u·v=−8 and u×v=(−10,7,9). The parallelogram area is √230. With w=(3,2,1), the signed triple product is −7 and the volume is 7.', 'lines-planes-space': 'The plane through (2,0,−1) with normal (3,−1,2) is 3x−y+2z−4=0. The point p=(1,−2,3) is at distance 7/√14. Lines p+t(2,1,−1) and (−1,2,4)+s(1,−1,2) are skew with distance 25/√35, attained at t=−2/7,s=5/7.', 'vector-valued-functions': 'r(t)=(3cos2t,3sin2t,4t) has constant speed 2√13, curvature 3/13 and length 2π√13 over 0≤t≤π. Its acceleration is (−12cos2t,−12sin2t,0), perpendicular to velocity.', 'partial-derivatives': 'f(x,y)=x²y+3xy² has value 2 at (2,−1), with f_x=−1,f_y=−8. Its tangent plane is z=2−(x−2)−8(y+1). Both mixed second partials equal −2 there.', 'multivariable-chain-rule': 'For f=x²+xy, x=t²+1,y=e^t, the derivative is (2x+y)2t+xe^t; at t=0 it equals 1. For x²+y²+z²=14 near (1,2,3), z_x=−1/3 and z_y=−2/3.', 'directional-derivatives-tangent-planes': 'For f=2x²+xy+4y at (1,−2), ∇f=(2,5). Along u=(3/5,4/5), the directional derivative is 26/5. The steepest unit-direction rate is √29, and the level-curve tangent is 2(x−1)+5(y+2)=0.', 'multivariable-extrema': 'f=2(x−1)²+2(x−1)(y+2)+3(y+2)²+4 has Hessian [[4,2],[2,6]] with determinant 20. On [0,2]×[−3,−1], its minimum is 4 at (1,−2); its maximum is 11 at (0,−3) and (2,−1).', 'double-integrals': 'For D={0≤x≤2,x≤y≤3}, ∫∫_D(x+2y)dA=56/3. Reversing gives 0≤y≤2,0≤x≤y plus 2≤y≤3,0≤x≤2. As a polar example, ∫_(x²+y²≤4)(x²+y²)dA=8π.', 'triple-integrals-cylindrical-spherical': 'A cylinder r≤2,0≤z≤3 with constant density 2 has mass 24π and centroid (0,0,3/2). A ball ρ≤3 with density 1 has mass 36π using the spherical factor ρ²sinφ.', 'line-integrals-conservative-fields': 'φ=x²y+2y² gives F=(2xy,x²+4y). Along r(t)=(t,1+t²),0≤t≤2, the work is φ(2,5)−φ(0,1)=70−2=68. Direct parameter quadrature gives the same result.', 'greens-theorem': 'For F=(−2y,3x) on the rectangle −1≤x≤2,0≤y≤4, the scalar curl is 5 and area is 12, giving CCW circulation 60. Divergence is zero, so outward flux is zero. The area boundary formula gives 12.', 'divergence-stokes-theorems': 'F=(2x,−y,4z) on 0≤x≤2,−1≤y≤1,0≤z≤3 has divergence 5 and outward flux 60. Separately A=(−3y/2,3x/2,0) has curl (0,0,3); on the upward rectangle −1≤x≤2,0≤y≤4,z=1 its CCW boundary circulation and curl flux are both 36.'}
class BatchQTests(unittest.TestCase):
    def close(self,a,b,tol=1e-8):self.assertLessEqual(abs(a-b),tol)
    def test_example_fixtures(self):
        records={r['id']:r for r in json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}
        for slug,text in EXAMPLES.items():self.assertEqual(records[slug]['example'],text)
    def test_cross(self):
        u=[2,-1,3];v=[1,4,-2];w=[3,2,1];c=cross(u,v);self.assertEqual(c,[-10,7,9]);self.assertEqual(dot(u,c),0);self.assertEqual(dot(v,c),0);self.assertEqual(dot(w,c),-7)
        # Determinant expanded independently along the first row.
        determinant=w[0]*(u[1]*v[2]-u[2]*v[1])-w[1]*(u[0]*v[2]-u[2]*v[0])+w[2]*(u[0]*v[1]-u[1]*v[0]);self.assertEqual(determinant,-7)
    def test_distances(self):
        self.close(abs(3*1-(-2)+2*3-4)/math.sqrt(14),7/math.sqrt(14))
        p=[1,-2,3];q=[-1,2,4];u=[2,1,-1];v=[1,-1,2]
        t,s=solve([[6.,1.],[1.,6.]],[-1.,4.]);self.close(t,-2/7);self.close(s,5/7)
        distance=lambda t,s:norm([a+t*b-c-s*d for a,b,c,d in zip(p,u,q,v)])
        self.close(distance(t,s),25/math.sqrt(35))
        for i in range(-15,16):
            for j in range(-15,16):self.assertGreaterEqual(distance(i/7,j/7),distance(t,s)-1e-10)
    def test_curvature(self):
        velocity=lambda t:[-6*math.sin(2*t),6*math.cos(2*t),4]
        tangent=lambda t:[v/math.sqrt(52) for v in velocity(t)]
        for t in (.2,.9,2):
            a=[-12*math.cos(2*t),-12*math.sin(2*t),0];self.close(norm(cross(velocity(t),a))/norm(velocity(t))**3,3/13)
            h=1e-5;turn=norm([(x-y)/(2*h) for x,y in zip(tangent(t+h),tangent(t-h))])/norm(velocity(t));self.close(turn,3/13)
        self.close(simpson(lambda t:norm(velocity(t)),0,math.pi),2*math.pi*math.sqrt(13))
    def test_partials(self):
        f=lambda x,y:x*x*y+3*x*y*y;h=1e-4
        self.close((f(2+h,-1)-f(2-h,-1))/(2*h),-1);self.close((f(2,-1+h)-f(2,-1-h))/(2*h),-8)
        mixed=(f(2+h,-1+h)-f(2+h,-1-h)-f(2-h,-1+h)+f(2-h,-1-h))/(4*h*h);self.close(mixed,-2,1e-6)
    def test_chain(self):
        composed=lambda t:(t*t+1)**2+(t*t+1)*math.exp(t);h=1e-5
        self.close((composed(h)-composed(-h))/(2*h),1)
        z=lambda x,y:math.sqrt(14-x*x-y*y)
        self.close((z(1+h,2)-z(1-h,2))/(2*h),-1/3);self.close((z(1,2+h)-z(1,2-h))/(2*h),-2/3)
    def test_directional(self):
        f=lambda x,y:2*x*x+x*y+4*y;h=1e-5;u=[.6,.8]
        self.close((f(1+h*u[0],-2+h*u[1])-f(1-h*u[0],-2-h*u[1]))/(2*h),26/5)
        for k in range(300):self.assertLessEqual(2*math.cos(k*.1)+5*math.sin(k*.1),math.sqrt(29)+1e-12)
    def test_extrema(self):
        f=lambda x,y:2*(x-1)**2+2*(x-1)*(y+2)+3*(y+2)**2+4
        values=[f(i/50,-3+j/50) for i in range(101) for j in range(101)];self.close(min(values),4);self.close(max(values),11)
        self.assertEqual(4*6-2*2,20)
    def test_double(self):
        one=simpson(lambda x:simpson(lambda y:x+2*y,x,3,64),0,2,64)
        two=simpson(lambda y:simpson(lambda x:x+2*y,0,y,64),0,2,64)+simpson(lambda y:simpson(lambda x:x+2*y,0,2,64),2,3,64)
        self.close(one,56/3);self.close(one,two)
        rng=random.Random(1708);sample=[(rng.uniform(0,2),rng.uniform(0,3)) for _ in range(40000)]
        mc=6*sum(x+2*y if y>=x else 0 for x,y in sample)/len(sample);self.close(mc,one,.4)
        self.close(2*math.pi*simpson(lambda r:r**3,0,2),8*math.pi)
    def test_triple(self):
        radial=simpson(lambda r:r,0,2);height=simpson(lambda z:2,0,3);mass=2*math.pi*radial*height;self.close(mass,24*math.pi)
        moment=2*math.pi*radial*simpson(lambda z:2*z,0,3);self.close(moment/mass,1.5)
        sphere=2*math.pi*simpson(lambda r:r*r,0,3)*simpson(math.sin,0,math.pi);self.close(sphere,36*math.pi)
    def test_line(self):
        integrand=lambda t:2*t*(1+t*t)+(t*t+4*(1+t*t))*2*t
        self.close(simpson(integrand,0,2),68)
        potential=lambda x,y:x*x*y+2*y*y;self.close(potential(2,5)-potential(0,1),68)
    def boundary(self,p,q):
        return simpson(lambda x:p(x,0),-1,2)+simpson(lambda y:q(2,y),0,4)-simpson(lambda x:p(x,4),-1,2)-simpson(lambda y:q(-1,y),0,4)
    def test_green(self):
        self.close(self.boundary(lambda x,y:-2*y,lambda x,y:3*x),60)
        self.close(self.boundary(lambda x,y:-y/2,lambda x,y:x/2),12)
        # Outward flux is circulation of (-Q,P).
        self.close(self.boundary(lambda x,y:-3*x,lambda x,y:-2*y),0)
    def test_surface(self):
        faces=[simpson(lambda y:simpson(lambda z:4,0,3,32),-1,1,32),-6,-6,48,0,0]
        self.close(sum(faces),60);self.close(5*2*2*3,60)
        circulation=self.boundary(lambda x,y:-1.5*y,lambda x,y:1.5*x)
        surface=simpson(lambda x:simpson(lambda y:3,0,4,32),-1,2,32);self.close(circulation,surface);self.close(surface,36)
if __name__=='__main__':unittest.main()
