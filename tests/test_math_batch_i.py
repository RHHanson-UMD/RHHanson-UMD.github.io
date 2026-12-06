"""Independent batch I fixtures using only the standard library.

Rational table/LP checks are exact. Complex sums use 1e-10. The finite
quadrature/grid and fixed-seed Monte Carlo bounds are stated locally;
no finite experiment is offered as a proof of an infinite-limit theorem.
"""
from fractions import Fraction as F
import cmath
import itertools
import json
import math
from pathlib import Path
import random
import unittest

ROOT=Path(__file__).resolve().parents[1]
IDS=('sigma-fields-measurability','borel-cantelli','lebesgue-decomposition','conditional-independence','vector-norms-lp','subgradients-proximal','linear-programming','stft-spectrogram','periodogram-welch','cantor-function')

def dot(a,b):return sum(x*y for x,y in zip(a,b))
def norm(x,p):return max(map(abs,x)) if p==math.inf else sum(abs(v)**p for v in x)**(1/p)
def simpson(f,a,b,n=2048):
    h=(b-a)/n
    return h/3*(f(a)+f(b)+sum((4 if i%2 else 2)*f(a+i*h) for i in range(1,n)))
def solve2(a,b):
    d=a[0][0]*a[1][1]-a[0][1]*a[1][0]
    if d==0:raise ValueError('singular')
    return [(b[0]*a[1][1]-a[0][1]*b[1])/d,(a[0][0]*b[1]-b[0]*a[1][0])/d]
def dft(x):
    return [sum(v*cmath.exp(-2j*math.pi*k*n/len(x)) for n,v in enumerate(x)) for k in range(len(x))]
def cantor_level(x,n):
    if n==0:return x
    if x<=F(1,3):return cantor_level(3*x,n-1)/2
    if x>=F(2,3):return F(1,2)+cantor_level(3*x-2,n-1)/2
    return F(1,2)
def mean(x):return sum(x)/len(x)
def variance(x):
    m=mean(x)
    return sum((v-m)**2 for v in x)/(len(x)-1)

class BatchITests(unittest.TestCase):
    def close(self,a,b,tol=1e-10):self.assertLessEqual(abs(a-b),tol)
    def test_sigma_fields_measurability(self):
        # Bit masks enumerate all subsets of a six-outcome universe.
        omega=(1<<6)-1;blocks=[0b000011,0b000100,0b011000,0b100000]
        expected={0}
        for block in blocks:expected|={event|block for event in list(expected)}
        # Compute generated algebra by closure of three generators, rather
        # than building it with the fourth block supplied explicitly.
        generated={0,omega,*blocks[:3]}
        while True:
            expanded=generated|{omega^a for a in generated}|{a|b for a in generated for b in generated}
            if expanded==generated:break
            generated=expanded
        self.assertEqual(generated,expected);self.assertEqual(len(generated),16)
        values=[-1,-1,2,4,4,7]
        gblocks=[0b010101,0b101010];gfield={0,omega,*gblocks}
        for partition,field in ((blocks,generated),(gblocks,gfield)):
            constant=all(len({values[i] for i in range(6) if block>>i&1})==1 for block in partition)
            thresholds=[-2,0,3,5,8]
            measured=all(sum(1<<i for i,x in enumerate(values) if x<a) in field for a in thresholds)
            self.assertEqual(measured,constant)
        self.assertTrue(all(sum(1<<i for i,x in enumerate(values) if x<a) in generated for a in (-2,0,3,5,8)))
        self.assertNotIn(0b000011,gfield)
        weights=list(map(F,[1,2,3,4,5,7]));self.assertEqual(sum(weights[:3])/sum(weights),F(3,11))
    def test_borel_cantelli(self):
        p=lambda n:F(2,5*n*n)
        # Integral-test bounds support the summable series independently
        # of a closed zeta value. Divergent square-root blocks have a lower
        # bound proportional to sqrt(N), not a harmonic construction.
        for n in (10,100,1000):
            partial=sum((p(k) for k in range(1,n+1)),F(0))
            self.assertLess(partial,F(4,5))
            self.assertLess(F(2,5*n),F(1,n))
            divergent=sum(.3/math.sqrt(k) for k in range(n+1,4*n+1))
            self.assertGreaterEqual(divergent,.45*math.sqrt(n)-1e-12)
        for m,n in ((1,8),(4,18)):
            probabilities=[p(k) for k in range(m,n+1)]
            # Exact enumeration of independent Bernoulli outcomes validates
            # the no-occurrence product for the shorter block.
            product=math.prod(1-v for v in probabilities)
            self.assertLessEqual(float(product),math.exp(-float(sum(probabilities))))
            if n==8:
                table={bits:math.prod(v if bit else 1-v for v,bit in zip(probabilities,bits)) for bits in itertools.product((0,1),repeat=len(probabilities))}
                self.assertEqual(sum(table.values()),1);self.assertEqual(table[(0,)*len(probabilities)],product)
        # For the divergent family, the square-index subsequence has exact
        # rational probabilities. Full finite blocks are also checked below.
        square_probs=[F(3,10*k) for k in range(2,12)]
        exact=math.prod(1-v for v in square_probs)
        self.assertLessEqual(float(exact),math.exp(-float(sum(square_probs))))
        for m,n in ((2,30),(20,200)):
            qs=[.3/math.sqrt(k) for k in range(m,n+1)]
            self.assertLessEqual(math.prod(1-q for q in qs),math.exp(-sum(qs)))
        # Nested events for the mixed law from the record. Their limit
        # support is U<=0: the atom contributes, the uniform interval has
        # zero length. Evaluate that measure exactly from the two components.
        measure=lambda upper:F(3,20)*(-F(1,5)<=upper)+F(17,20)*max(F(0),min(F(1),upper))
        limiting_probability=measure(F(0))
        self.assertEqual(limiting_probability,F(3,20))
        for k in (2,20,200,2000):
            endpoint=F(3,10*k)  # n=k^2 gives an exact rational endpoint
            self.assertEqual(measure(endpoint),F(3,20)+F(51,200*k))
            self.assertGreater(measure(endpoint),limiting_probability)
            self.assertLessEqual(measure(endpoint)-limiting_probability,F(1,k))
        # Finite event masks independently check liminf subset limsup:
        events=[{0,1},{1,2},{1,3},{1,4}]
        tail_union=set.union(*events[1:]);tail_intersection=set.intersection(*events[1:])
        self.assertLessEqual(tail_intersection,tail_union)
    def test_lebesgue_decomposition(self):
        cdf=lambda x:F(9,50)*(x>F(-13,10))+F(27,100)*(x>F(11,5))+F(11,20)*min(F(1),max(F(0),x/F(7,5)))
        grid=[F(i,8) for i in range(-16,25)];atoms=[]
        for left,right in zip(grid,grid[1:]):
            if cdf(right)-cdf(left)>F(1,10):
                lo,hi=left,right;level=(cdf(left)+cdf(right))/2
                for _ in range(50):
                    mid=(lo+hi)/2
                    if cdf(mid)>level:hi=mid
                    else:lo=mid
                location=(lo+hi)/2
                mass=cdf(hi)-cdf(lo)
                atoms.append((location,mass))
        self.assertEqual([mass for _,mass in atoms],[F(9,50),F(27,100)])
        for (location,_),target in zip(atoms,(F(-13,10),F(11,5))):self.close(float(location-target),0,1e-12)
        self.assertEqual(sum(mass for _,mass in atoms),F(9,20))
        remainder=lambda x:float(cdf(F(x))-F(9,50)*(x>-1.3)-F(27,100)*(x>2.2))
        for x in (.2,.6,1.,1.2):
            eps=1e-5;derivative=(remainder(x+eps)-remainder(x-eps))/(2*eps)
            self.close(derivative,11/28,1e-10)
        # Integrate an independently differentiated CDF, away from the two
        # density endpoints, whose sets have zero Lebesgue measure.
        derivative=lambda x:(remainder(x+1e-6)-remainder(x-1e-6))/(2e-6)
        interior=simpson(derivative,1e-4,1.4-1e-4,128)
        self.close(interior+(2e-4)*(11/28),.55,1e-9)
        for t,mass in ((F(-13,10),F(9,50)),(F(11,5),F(27,100))):
            self.assertEqual(cdf(t+F(1,10**8))-cdf(t),mass)
    def test_conditional_independence(self):
        py=[F(1,5),F(3,10),F(1,2)]
        px=[[F(v,10) for v in row] for row in ((6,3,1),(2,5,3),(1,2,7))]
        pz=[[F(v,10) for v in row] for row in ((5,2,3),(1,7,2),(2,3,5))]
        cause={(x,z,y):py[y]*px[y][x]*pz[y][z] for x,z,y in itertools.product(range(3),repeat=3)}
        xp=[F(1,5),F(1,2),F(3,10)];zp=[F(2,5),F(7,20),F(1,4)]
        effect={(x,z,y):xp[x]*zp[z] if y==(0 if x+z<=1 else 1 if x+z==2 else 2) else F(0) for x,z,y in itertools.product(range(3),repeat=3)}
        def gaps(table):
            marginal={(x,z):sum(table[x,z,y] for y in range(3)) for x,z in itertools.product(range(3),repeat=2)}
            unconditional=[marginal[x,z]-sum(marginal[x,j] for j in range(3))*sum(marginal[i,z] for i in range(3)) for x,z in itertools.product(range(3),repeat=2)]
            conditional=[]
            for y in range(3):
                total=sum(table[x,z,y] for x,z in itertools.product(range(3),repeat=2));self.assertGreater(total,0)
                for x,z in itertools.product(range(3),repeat=2):
                    conditional.append(table[x,z,y]/total-(sum(table[x,j,y] for j in range(3))/total)*(sum(table[i,z,y] for i in range(3))/total))
            return unconditional,conditional
        for table in (cause,effect):self.assertEqual(sum(table.values()),1)
        marginal,conditional=gaps(cause)
        self.assertTrue(all(v==0 for v in conditional));self.assertEqual(marginal[0],F(231,10000))
        marginal,conditional=gaps(effect)
        self.assertTrue(all(v==0 for v in marginal));self.assertTrue(any(v!=0 for v in conditional))
        slice_mass=sum(effect[x,z,1] for x,z in itertools.product(range(3),repeat=2))
        self.assertEqual(effect[0,2,1]/slice_mass,F(10,69))
        self.assertEqual(conditional[9+2],F(590,4761))
    def test_vector_norms_lp(self):
        rng=random.Random(905)
        for n in (1,2,4,9):
            for _ in range(80):
                x=[rng.uniform(-3,3) for _ in range(n)];y=[rng.uniform(-3,3) for _ in range(n)]
                chain=[norm(x,math.inf),norm(x,2),norm(x,1),math.sqrt(n)*norm(x,2),n*norm(x,math.inf)]
                self.assertTrue(all(a<=b+1e-12 for a,b in zip(chain,chain[1:])))
                for p,q in ((1,math.inf),(2,2),(1.5,3),(4,F(4,3))):self.assertLessEqual(abs(dot(x,y)),norm(x,p)*norm(y,q)+1e-10)
                # Equality-achieving dual vectors validate the supremum value.
                if norm(y,math.inf)>0:
                    u=[math.copysign(1,v) for v in y]
                    self.close(dot(y,u),norm(y,1))
        a=[[2,1],[0,3]];ata=[[sum(a[k][i]*a[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
        x=[.7,1.1]
        for _ in range(100):
            y=[dot(row,x) for row in ata];x=[v/norm(y,2) for v in y]
        sigma=norm([dot(row,x) for row in a],2)
        self.close(sigma,math.sqrt(7+math.sqrt(13)))
        self.close(max(sum(abs(a[i][j]) for i in range(2)) for j in range(2)),4)
        self.close(max(sum(map(abs,row)) for row in a),3)
        self.assertGreater(norm([1,1],.5),norm([1,0],.5)+norm([0,1],.5))
        self.close(norm([-1.2,2.7,.4,-.9],2)**2,9.7)
    def test_subgradients_proximal(self):
        soft=lambda x,t:math.copysign(max(abs(x)-t,0),x)
        for center in (-1.8,-.35,0,.2,.9,2.1):
            value=lambda z:.5*(z-center)**2+.35*abs(z)
            computed=soft(center,.35)
            self.assertLessEqual(value(computed),min(value(k/1000) for k in range(-3000,3001))+1e-12)
            # Subgradient interval at zero or stationarity off zero.
            if computed==0:self.assertLessEqual(abs(center),.35)
            else:self.close(computed-center+.35*math.copysign(1,computed),0)
        objective=lambda x,y:.5*(x-1.8)**2+(y+.4)**2+.3*(abs(x)+abs(y))
        optimum=(1.5,-.25);value=objective(*optimum);self.close(value,.5925)
        grid_min=min(objective(i/100,j/100) for i in range(-30,231) for j in range(-120,61))
        self.close(value,grid_min)
        self.close(optimum[0]-1.8+.3,0);self.close(2*(optimum[1]+.4)-.3,0)
        for center in (-3,-.7,.2,1.1,4):
            projected=min(1.1,max(-.7,center))
            self.assertLessEqual((center-projected)**2,min((center-(-.7+i*.001))**2 for i in range(1801))+1e-12)
        self.assertGreater(abs(.1-.4),abs(.1))
        # Lipschitz L=2, t=1/2: proximal gradient objective descends to the
        # separately known minimizer, preserving the nonsmooth penalty.
        x,y=-1.,1.;previous=objective(x,y)
        for _ in range(100):
            x=soft(x-.5*(x-1.8),.15);y=soft(y-.5*2*(y+.4),.15)
            current=objective(x,y);self.assertLessEqual(current,previous+1e-12);previous=current
        self.close(x,optimum[0]);self.close(y,optimum[1])
    def test_linear_programming(self):
        # Boundary line intersections, then feasibility filtering.
        lines=[([F(2),F(1)],F(5)),([F(1),F(3)],F(6)),([F(1),F(0)],F(0)),([F(0),F(1)],F(0))]
        feasible=lambda x,y:x>=0 and y>=0 and 2*x+y>=5 and x+3*y>=6
        vertices=[]
        for (a,b),(c,d) in itertools.combinations(lines,2):
            x,y=solve2([a,c],[b,d])
            if feasible(x,y):vertices.append((x,y))
        self.assertEqual(set(vertices),{(F(0),F(5)),(F(9,5),F(7,5)),(F(6),F(0))})
        value=min(3*x+2*y for x,y in vertices);self.assertEqual(value,F(41,5))
        grid=min(3*F(i,20)+2*F(j,20) for i in range(121) for j in range(101) if feasible(F(i,20),F(j,20)))
        self.assertEqual(grid,value)
        u,v=F(7,5),F(1,5);self.assertEqual(5*u+6*v,value)
        x,y=F(9,5),F(7,5)
        self.assertTrue(u>=0 and v>=0 and 2*u+v<=3 and u+3*v<=2)
        for product in (u*(2*x+y-5),v*(x+3*y-6),x*(3-2*u-v),y*(2-u-3*v)):self.assertEqual(product,0)
        # A=[1,0,1;0,1,1], b=(1.4,.3). Enumerate all bases
        # of the six-column split LP independently of scalar minimization.
        a=[[F(1),F(0),F(1)],[F(0),F(1),F(1)]];b=[F(7,5),F(3,10)]
        split=[row+[-v for v in row] for row in a];costs=[]
        for j,k in itertools.combinations(range(6),2):
            try:coeff=solve2([[row[j],row[k]] for row in split],b)
            except ValueError:continue
            if all(v>=0 for v in coeff):costs.append(sum(coeff))
        direct=lambda t:abs(b[0]-t)+abs(b[1]-t)+abs(t)
        grid=min(direct(F(i,1000)) for i in range(-1000,2001))
        self.assertEqual(min(costs),grid);self.assertEqual(grid,F(7,5))
        # Explicit certificates for the stated failure types.
        lower,upper=F(2),F(1)
        self.assertFalse(any(lower<=F(i,10)<=upper for i in range(-30,41)))
        objective=lambda x:-x
        for x in (F(0),F(10),F(100)):
            self.assertGreaterEqual(x+1,0)
            self.assertLess(objective(x+1),objective(x))
    def test_stft_spectrogram(self):
        source={n:math.cos(2*math.pi*5*n/36)+(.6*math.cos(2*math.pi*7*n/36) if n>=29 else 0) for n in range(90)}
        for length in (18,36):
            hop=length//2;window=[.5-.5*math.cos(2*math.pi*r/length) for r in range(length)]
            output={};weights={}
            for start in range(-length,90+length,hop):
                samples=[source.get(start+r,0)*window[r] for r in range(length)]
                local=dft(samples)
                for k in range(length):
                    global_sum=sum(source.get(n,0)*window[n-start]*cmath.exp(-2j*math.pi*k*n/length) for n in range(start,start+length))
                    self.close(local[k]*cmath.exp(-2j*math.pi*k*start/length),global_sum,1e-11)
                # Direct inverse of full complex columns, unit synthesis.
                for r in range(length):
                    restored=sum(local[k]*cmath.exp(2j*math.pi*k*r/length) for k in range(length))/length
                    output[start+r]=output.get(start+r,0)+restored
                    weights[start+r]=weights.get(start+r,0)+window[r]
            for n in range(90):
                self.close(weights[n],1,1e-12);self.close(output[n],source[n],1e-12)
            # Window zero locations verify width conventions independently
            # of any tone peak interpolation or zero-padding assertion.
            rect_null=sum(cmath.exp(-2j*math.pi*r/length) for r in range(length))
            hann_null=sum(window[r]*cmath.exp(-4j*math.pi*r/length) for r in range(length))
            self.close(rect_null,0,1e-12);self.close(hann_null,0,1e-12)
    def test_periodogram_welch(self):
        q=.9;coefficient=-.34
        r=lambda k:q*(1+coefficient**2) if k==0 else q*coefficient if abs(k)==1 else 0
        spectrum=lambda w:q*abs(1+coefficient*cmath.exp(-1j*w))**2
        n=17
        for w in (.1,.7,1.9,math.pi):
            # Covariance of the direct Fourier sum is an independent N² sum.
            pairs=sum(r(i-j)*cmath.exp(-1j*w*(i-j)) for i,j in itertools.product(range(n),repeat=2))/n
            target=1.00404-.612*(1-1/n)*math.cos(w)
            self.close(pairs,target)
            kernel=lambda theta:abs(sum(cmath.exp(-1j*theta*j) for j in range(n)))**2/n
            convolution=simpson(lambda lam:spectrum(lam)*kernel(w-lam),-math.pi,math.pi)/(2*math.pi)
            self.close(convolution,target,1e-9)
        rng=random.Random(909);trials=2500;k_segments=4;n=32;omega=2*math.pi*3/n
        window=[.5-.5*math.cos(2*math.pi*i/n) for i in range(n)];energy=dot(window,window)
        phases=[cmath.exp(-1j*omega*i) for i in range(n)]
        singles=[];welch=[];long=[]
        for _ in range(trials):
            segments=[[rng.gauss(0,math.sqrt(q)) for _ in range(n)] for _ in range(k_segments)]
            estimates=[abs(sum(x*w*z for x,w,z in zip(segment,window,phases)))**2/energy for segment in segments]
            singles.append(estimates[0]);welch.append(mean(estimates))
            flat=list(itertools.chain.from_iterable(segments))
            long.append(abs(sum(x*phases[i%n] for i,x in enumerate(flat)))**2/len(flat))
        # 2500 independent Gaussian realizations: mean SE ~q/sqrt(2500),
        # variance relative SE ~sqrt(8/2500). Bounds exceed three SE.
        self.close(mean(singles),q,.06)
        self.close(variance(singles),q*q,.15)
        self.close(variance(long),q*q,.15) # increasing N did not kill variance
        self.close(variance(welch)/variance(singles),1/k_segments,.06)
    def test_cantor_function(self):
        for n in range(1,8):
            for bits in itertools.product((0,1),repeat=n):
                x=sum((F(2*b,3**k) for k,b in enumerate(bits,1)),F(0))
                binary=sum((F(b,2**k) for k,b in enumerate(bits,1)),F(0))
                self.assertEqual(cantor_level(x,n),binary)
            # Deep approximation is only a finite comparison, not proof of
            # the global uniform bound. Fractions avoid endpoint roundoff.
            grid=[F(i,729) for i in range(730)]
            self.assertLessEqual(max(abs(cantor_level(x,n)-cantor_level(x,11)) for x in grid),F(1,2**n))
            intervals=[(F(0),F(1))];removed=[]
            for _ in range(n):
                next_level=[]
                for left,right in intervals:
                    third=(right-left)/3;removed.append((left+third,right-third));next_level.extend(((left,left+third),(right-third,right)))
                intervals=next_level
            self.assertEqual(sum(right-left for left,right in removed),1-F(2,3)**n)
            for left,right in removed:
                self.assertEqual(cantor_level(left,n),cantor_level((left+right)/2,n));self.assertEqual(cantor_level(left,n),cantor_level(right,n))
        self.assertEqual(cantor_level(F(20,81),4),F(5,16));self.assertEqual(cantor_level(F(20,27),3),F(5,8))
        values=[cantor_level(F(i,243),8) for i in range(244)]
        self.assertTrue(all(a<=b for a,b in zip(values,values[1:])));self.assertEqual((values[0],values[-1]),(0,1))
    def test_record_contract(self):
        data=json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'));records={r['id']:r for r in data['concepts']}
        for identifier in IDS:
            r=records[identifier]
            self.assertEqual(r['publication_status'],'draft');self.assertEqual(r['verification_status'],'cross_checked')
            self.assertIsNone(r['demo']);self.assertIsNone(r['engine']);self.assertEqual(r['url'],f'/math/{identifier}/')
            for field in ('formula','example','assumptions','pitfall','question','answer','references'):self.assertTrue(r[field])
            self.assertTrue(3<=len(r['derivation'])<=5)
            self.assertTrue(all(edge['target'] in records for edge in r['relationships']))
            self.assertIn('test_math_batch_i.py',r['verification'])
        self.assertEqual(records['cantor-function']['category'],'calculus')

if __name__=='__main__':unittest.main()
