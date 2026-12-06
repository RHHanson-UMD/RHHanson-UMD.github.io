"""Batch H independent checks, stdlib only; no runtime mathematical engine.

Small complex reconstruction checks use absolute 1e-9 unless stated. Rational
solves use Fraction. Quadrature and fixed-seed Monte Carlo have local bounds;
finite simulations support examples, never proofs of the stated theorems.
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
IDS=('probability-inequalities','characteristic-functions','stationarity-ergodicity','lti-filtering-random-processes','ar-ma-arma-models','orthogonality-principle','linear-prediction-levinson','kalman-filter','toeplitz-matrices','lagrange-multipliers','sparse-recovery','filter-banks-perfect-reconstruction','allpass-minimum-phase')

def solve(a,b):
    rows=[list(row)+[v] for row,v in zip(a,b)]
    for k in range(len(rows)):
        p=max(range(k,len(rows)),key=lambda i:abs(rows[i][k]))
        if abs(rows[p][k])<1e-13: raise ValueError('singular system')
        rows[k],rows[p]=rows[p],rows[k]
        pivot=rows[k][k];rows[k]=[v/pivot for v in rows[k]]
        for i in range(len(rows)):
            if i!=k:
                m=rows[i][k];rows[i]=[x-m*y for x,y in zip(rows[i],rows[k])]
    return [row[-1] for row in rows]

def dot(a,b): return sum(x*y for x,y in zip(a,b))
def matmul(a,b): return [[dot(row,col) for col in zip(*b)] for row in a]
def transpose(a): return [list(row) for row in zip(*a)]
def conj(x): return complex(x).conjugate()
def simpson(f,a,b,n=2048):
    h=(b-a)/n
    return h/3*(f(a)+f(b)+sum((4 if i%2 else 2)*f(a+i*h) for i in range(1,n)))
def conv(a,b):
    y={}
    for (i,x),(j,v) in itertools.product(a.items(),b.items()):y[i+j]=y.get(i+j,0)+x*v
    return {i:v for i,v in y.items() if abs(v)>1e-14}
def zvalue(a,z):return sum(v*z**(-i) for i,v in a.items())
def response(a,w):return zvalue(a,cmath.exp(1j*w))
def autocorr(h,k,q=1):return q*sum(v*conj(h.get(i-k,0)) for i,v in h.items())
def golden(f,a,b):
    ratio=(math.sqrt(5)-1)/2
    for _ in range(100):
        c=b-ratio*(b-a);d=a+ratio*(b-a)
        if f(c)<f(d):b=d
        else:a=c
    return (a+b)/2

def levinson(r,order):
    a=[];power=r[0].real;powers=[];ks=[]
    for m in range(1,order+1):
        if power<=0:raise ValueError('nonpositive prediction power')
        k=-(r[m]+sum(a[j-1]*r[m-j] for j in range(1,m)))/power
        if abs(k)>=1:raise ValueError('non-PD reflection coefficient')
        a=[a[j-1]+k*conj(a[m-j-1]) for j in range(1,m)]+[k]
        power*=1-abs(k)**2;ks.append(k);powers.append(power)
    return a,powers,ks

class BatchHTests(unittest.TestCase):
    def close(self,a,b,tol=1e-9):self.assertLessEqual(abs(a-b),tol)
    def test_probability_inequalities(self):
        tail=lambda a:math.exp(-a/1.5)*sum((a/1.5)**k/math.factorial(k) for k in range(4))
        for a in (7,9,12,15,21):
            exact=tail(a);t=a-6
            for bound in (6/a,9/t**2,9/(9+t*t)):
                self.assertLessEqual(exact,bound+1e-12)
            logbound=lambda s:-s*a-4*math.log1p(-1.5*s)
            numeric=golden(logbound,1e-10,2/3-1e-8)
            closed=(1-6/a)/1.5
            self.close(numeric,closed,1e-7)
            self.assertLessEqual(exact,math.exp(logbound(numeric)))
        self.close(tail(15),(683/3)*math.exp(-10))
        rng=random.Random(801)
        for _ in range(100):
            weights=[rng.randint(1,9) for _ in range(5)];total=sum(weights)
            p=[F(v,total) for v in weights];x=[F(rng.randint(-4,7)) for _ in p]
            mean=dot(p,x)
            self.assertLessEqual(mean*mean,dot(p,[v*v for v in x]))
        # Gamma tail independently integrated from its density, not just another
        # evaluation of the finite-tail polynomial. Upper endpoint >40 scales.
        density=lambda x:x**3*math.exp(-x/1.5)/(6*1.5**4)
        self.close(simpson(density,15,90,8192),tail(15),1e-8)
    def test_characteristic_functions(self):
        xs=[-1.7,.4,2.6];p=[.2,.5,.3]
        phi=lambda u:sum(a*cmath.exp(1j*u*x) for x,a in zip(xs,p))
        h=1e-4
        self.close((phi(h)-phi(-h))/(2*h),1j*.64,1e-7)
        self.close((phi(h)-2*phi(0)+phi(-h))/h**2,-2.686,1e-6)
        for u in (-2,-.3,0,.7,2):
            self.assertLessEqual(abs(phi(u)),1+1e-12)
            affine=sum(a*cmath.exp(1j*u*(1.3*x-.8)) for x,a in zip(xs,p))
            self.close(affine,cmath.exp(-.8j*u)*phi(1.3*u))
            summed=sum(a*b*cmath.exp(1j*u*(x+y)) for x,a in zip(xs,p) for y,b in zip(xs,p))
            self.close(summed,phi(u)**2)
            difference=sum(a*b*cmath.exp(1j*u*(x-y)) for x,a in zip(xs,p) for y,b in zip(xs,p))
            self.close(difference,abs(phi(u))**2)
        # Integrable Gaussian CF inversion uses numerical frequency quadrature.
        for x in (-2,.6,1.8):
            inverted=simpson(lambda u:cmath.exp(.6j*u-.85*u*u)*cmath.exp(-1j*u*x),-12,12,4096)/(2*math.pi)
            target=math.exp(-(x-.6)**2/(2*1.7))/math.sqrt(2*math.pi*1.7)
            self.close(inverted,target,1e-8)
        for u in (.2,.7,1):
            # Finite-variance Gaussian laws tending to a constant have CFs
            # tending to that constant's phase; CDF tails also concentrate.
            values=[cmath.exp(.7j*u-u*u/(2*n)) for n in (2,20,200)]
            self.assertLess(abs(values[-1]-cmath.exp(.7j*u)),abs(values[0]-cmath.exp(.7j*u)))
        symmetric=lambda u:sum(math.cos(u*x)/3 for x in (0,1,2))
        for u in (.1,.8):self.close(symmetric(u),symmetric(-u))
    def test_stationarity_ergodicity(self):
        a=.47;q=.8;c=lambda k:q*a**abs(k)/(1-a*a)
        rng=random.Random(803)
        for n in (3,15,60):
            direct=sum(c(i-j) for i,j in itertools.product(range(n),repeat=2))/n**2
            lag=sum((1-abs(k)/n)*c(k) for k in range(-n+1,n))/n
            self.close(direct,lag)
            averages=[]
            for _ in range(5000):
                x=rng.gauss(0,math.sqrt(c(0)));total=0
                for _ in range(n):total+=x;x=a*x+rng.gauss(0,math.sqrt(q))
                averages.append(total/n)
            empirical=sum(v*v for v in averages)/len(averages)
            self.close(empirical,direct,max(.005,.15*direct))
            self.close(sum((1-abs(k)/n)*3 for k in range(-n+1,n))/n,3)
        values=rng.choices([-2,1,3],weights=[.2,.5,.3],k=20000)
        mean=sum(values)/len(values)
        self.close(sum((x-mean)**2 for x in values)/len(values),3,.1)
        # Distinguished-index WSS/SSS counterexample: exact moments differ
        # from a unit Gaussian's fourth moment despite matching mean/variance.
        masses=[F(1,5),F(4,5)];points=[F(-2),F(1,2)]
        self.assertEqual(dot(masses,points),0)
        self.assertEqual(dot(masses,[x*x for x in points]),1)
        self.assertNotEqual(dot(masses,[x**4 for x in points]),3)
    def test_lti_filtering(self):
        h={0:.7,1:-.25+.15j,2:.12};q=1.6
        rx=lambda k:.6**abs(k)
        ht={-i:conj(v) for i,v in h.items()}
        hh=conv(h,ht)
        for k in range(-8,9):
            direct=sum(a*conj(b)*rx(k-i+j) for i,a in h.items() for j,b in h.items())
            combined=sum(v*rx(k-i) for i,v in hh.items())
            self.close(direct,combined)
            cross=sum(v*rx(k-i) for i,v in h.items())
            g={i:math.sqrt(1-.6**2)*.6**i for i in range(120)}
            yg=conv(h,g)
            self.close(cross,sum(yg.get(i+k,0)*conj(v) for i,v in g.items()))
        for w in [i*math.pi/20 for i in range(-20,21)]:
            spectrum=sum(autocorr(h,k,q)*cmath.exp(-1j*w*k) for k in range(-2,3))
            self.close(spectrum,q*abs(response(h,w))**2)
            syx=sum(q*v*cmath.exp(-1j*w*i) for i,v in h.items())
            self.close(syx,q*response(h,w))
        power=simpson(lambda w:q*abs(response(h,w))**2,-math.pi,math.pi)/(2*math.pi)
        self.close(power,.94304)
        self.close(autocorr(h,1,q),-.328+.1392j)
        self.close(autocorr(h,2,q),.1344)
    def test_arma_models(self):
        a1,a2,q=F(-189,250),F(3969,10000),F(7,10)
        r0,r1,r2=solve([[a1,1+a2,0],[a2,a1,1],[1,a1,a2]],[F(0),F(0),q])
        recovered=solve([[r0,r1],[r1,r0]],[-r1,-r2])
        self.assertEqual(recovered,[a1,a2])
        # Independently accumulate the AR impulse response into correlations.
        impulse=[1.,-float(a1)]
        for _ in range(798):impulse.append(-float(a1)*impulse[-1]-float(a2)*impulse[-2])
        for k,target in enumerate((r0,r1,r2)):
            self.close(float(q)*sum(impulse[i+k]*impulse[i] for i in range(len(impulse)-k)),float(target))
        corr=[float(r0),float(r1)]
        for k in range(2,200):corr.append(-float(a1)*corr[-1]-float(a2)*corr[-2])
        for w in [i*math.pi/23 for i in range(24)]:
            direct=corr[0]+2*sum(corr[k]*math.cos(w*k) for k in range(1,len(corr)))
            model=float(q)/abs(1+float(a1)*cmath.exp(-1j*w)+float(a2)*cmath.exp(-2j*w))**2
            self.close(direct,model)
            self.close(abs(1-1.75*cmath.exp(-1j*w))**2,(49/16)*abs(1-(4/7)*cmath.exp(-1j*w))**2)
        for k in range(-6,7):
            value=autocorr({0:1,1:.23,2:-.17},k)
            if abs(k)>2:self.close(value,0)
        for pole in (.378+.504j,.378-.504j):
            self.close(pole*pole+float(a1)*pole+float(a2),0)
    def test_orthogonality_principle(self):
        xs=[F(-2),F(1),F(3)];p=[F(1,5),F(1,2),F(3,10)];ys=[x*x for x in xs]
        ex,ey=dot(p,xs),dot(p,ys)
        vx=dot(p,[(x-ex)**2 for x in xs]);cyx=dot(p,[(x-ex)*(y-ey) for x,y in zip(xs,ys)])
        slope=solve([[vx]],[cyx])[0];intercept=ey-slope*ex
        prediction=[intercept+slope*x for x in xs];residual=[y-v for y,v in zip(ys,prediction)]
        self.assertEqual((slope,intercept),(1,3))
        self.assertEqual(dot(p,residual),0);self.assertEqual(dot(p,[e*(x-ex) for e,x in zip(residual,xs)]),0)
        mse=dot(p,[e*e for e in residual]);self.assertEqual(mse,9)
        for b in [F(i,10) for i in range(-10,61)]:
            for s in [F(i,10) for i in range(-10,31)]:
                self.assertLessEqual(mse,dot(p,[(y-(b+s*x))**2 for x,y in zip(xs,ys)]))
        self.assertEqual(dot(p,[(y-x*x)**2 for x,y in zip(xs,ys)]),0)
        # Multi-coordinate weighted least squares, computed from raw samples.
        rows=[[1,-1,2],[1,2,0],[1,0,-2],[1,3,1]];target=[2,-1,3,4]
        gram=matmul(transpose(rows),rows);rhs=matmul(transpose(rows),[[y] for y in target])
        beta=solve(gram,[v[0] for v in rhs]);err=[y-dot(row,beta) for row,y in zip(rows,target)]
        for column in transpose(rows):self.close(dot(column,err),0)
    def test_levinson(self):
        rng=random.Random(807)
        for _ in range(20):
            h={i:complex(rng.uniform(-1,1),rng.uniform(-1,1)) for i in range(6)}
            r=[autocorr(h,k)+(.3 if k==0 else 0) for k in range(6)]
            for order in range(1,6):
                a,powers,ks=levinson(r,order)
                lag=lambda k:r[k] if k>=0 else conj(r[-k])
                direct=solve([[lag(i-j) for j in range(1,order+1)] for i in range(1,order+1)],[-r[i] for i in range(1,order+1)])
                for u,v in zip(a,direct):self.close(u,v)
                coefficients=[1]+a
                residual=sum(u*conj(v)*lag(j-i) for i,u in enumerate(coefficients) for j,v in enumerate(coefficients))
                self.close(residual,powers[-1]);self.assertTrue(all(abs(k)<1 for k in ks));self.assertTrue(all(v>0 for v in powers))
        a,powers,ks=levinson([2,.6,.1],2)
        self.close(ks[0],-.3);self.close(ks[1],4/91);self.close(a[0],-57/182)
        with self.assertRaisesRegex(ValueError,'non-PD'):levinson([1,1.2],1)
        # Lattice forward/backward identities on a fixed complex sample block.
        x=[1+.2j,-.3+1j,2-.4j,.7+.1j]
        a1,_,k1=levinson([2,.6,.1],1)
        e1=x[3]+a1[0]*x[2]
        b1_shift=x[1]+conj(a1[0])*x[2]
        e2=x[3]+a[0]*x[2]+a[1]*x[1]
        self.close(e2,e1+ks[1]*b1_shift)
    def test_kalman_filter(self):
        f,q,r=.6,.4,.7;initial=.9;n=7
        # State covariance recursively assembled on a complete finite horizon.
        state=[[0.]*n for _ in range(n)]
        for i in range(n):
            state[i][i]=initial if i==0 else f*f*state[i-1][i-1]+q
            for j in range(i):state[i][j]=state[j][i]=f*state[i-1][j]
        observations=[.3,-1.1,.7,.2,-.6,.9,.4]
        mean=0;posterior=initial
        for i,y in enumerate(observations):
            prior=posterior if i==0 else f*f*posterior+q
            predicted=mean if i==0 else f*mean
            gain=prior/(prior+r);mean=predicted+gain*(y-predicted);posterior=(1-gain)**2*prior+gain*gain*r
            covariance=[[state[a][b]+(r if a==b else 0) for b in range(i+1)] for a in range(i+1)]
            weights=solve(covariance,state[i][:i+1])
            self.close(mean,dot(weights,observations[:i+1]));self.close(posterior,state[i][i]-dot(weights,state[i][:i+1]))
        fixed=(-.848+math.sqrt(.848**2+4*.36*.28))/(2*.36)
        p=.2
        for _ in range(200):p=r*(f*f*p+q)/(f*f*p+q+r)
        self.close(p,fixed)
        rng=random.Random(808);count=12000;innovations=[]
        for _ in range(count):
            x=rng.gauss(0,math.sqrt(initial));estimate=0;cov=initial;row=[]
            for i in range(6):
                if i:x=f*x+rng.gauss(0,math.sqrt(q));estimate=f*estimate;cov=f*f*cov+q
                y=x+rng.gauss(0,math.sqrt(r));v=y-estimate;row.append(v/math.sqrt(cov+r));gain=cov/(cov+r);estimate+=gain*v;cov*=1-gain
            innovations.append(row)
        for i in range(6):
            self.close(sum(row[i]**2 for row in innovations)/count,1,.06)
            for j in range(i):self.close(sum(row[i]*row[j] for row in innovations)/count,0,.04)
    def test_toeplitz(self):
        t=[[2 if i==j else .4 if abs(i-j)==1 else 0 for j in range(3)] for i in range(3)]
        for eigen in (2,2+.4*math.sqrt(2),2-.4*math.sqrt(2)):
            shifted=[[t[i][j]-(eigen if i==j else 0) for j in range(3)] for i in range(3)]
            a,b,c=shifted
            determinant=a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
            self.close(determinant,0)
        # Circulant action on Fourier vectors checks eigenvalue sign/index.
        c=[2,.3+.2j,-.1,.3-.2j];n=len(c)
        for k in range(n):
            v=[cmath.exp(2j*math.pi*k*i/n) for i in range(n)]
            eigen=sum(c[j]*cmath.exp(-2j*math.pi*k*j/n) for j in range(n))
            for i in range(n):self.close(sum(c[(i-j)%n]*v[j] for j in range(n)),eigen*v[i])
        rng=random.Random(809)
        for _ in range(100):
            v=[rng.uniform(-2,2) for _ in range(3)];energy=dot(v,[dot(row,v) for row in t]);norm=dot(v,v)
            self.assertGreaterEqual(energy,1.2*norm-1e-12);self.assertLessEqual(energy,2.8*norm+1e-12)
        inverse=transpose([solve(t,[int(i==j) for i in range(3)]) for j in range(3)])
        self.assertGreater(abs(inverse[0][0]-inverse[1][1]),1e-3)
        # A complex Hermitian Toeplitz example checks conjugate reversal.
        r={0:2,1:.3+.4j,-1:.3-.4j,2:-.1j,-2:.1j}
        a=[[r[i-j] for j in range(3)] for i in range(3)]
        for i,j in itertools.product(range(3),repeat=2):self.close(conj(a[2-i][2-j]),a[i][j])
    def test_lagrange_kkt(self):
        q=[[F(5),F(1)],[F(1),F(3)]];a=[F(2),F(-1)]
        # Solve the bordered KKT system independently of the inverse formula.
        x,y,lam=solve([[F(v) for v in row] for row in [[5,1,2],[1,3,-1],[2,-1,0]]],[F(0),F(0),F(1)])
        self.assertEqual([x,y],[F(1,3),F(-1,3)])
        cost=lambda z:dot(z,[dot(row,z) for row in q])
        self.assertEqual(cost([x,y]),F(2,3))
        for k in range(-100,101):
            z=[x+F(k,30),y+F(2*k,30)]
            self.assertGreaterEqual(cost(z),cost([x,y]))
        # Projection onto 2x-y=5 by feasible-line enumeration.
        for k in range(-100,101):
            xx=F(k,10);yy=2*xx-5
            self.assertGreaterEqual((xx-1)**2+(yy-2)**2,5)
        self.assertEqual((F(3)-1)**2+(F(1)-2)**2,5)
        # min (x-2)^2 subject to x<=1: lambda=2, stationarity and slackness.
        self.assertEqual(2*(1-2)+2,0);self.assertEqual(2*(1-1),0)
    def test_sparse_recovery(self):
        # Helmert contrasts yield eight normalized simplex columns in R^7.
        n=8;rows=[]
        for k in range(1,n):
            denominator=math.sqrt(k*(k+1))
            rows.append([(1 if j<k else -k if j==k else 0)/denominator*math.sqrt(n/(n-1)) for j in range(n)])
        columns=transpose(rows);gram=matmul(transpose(rows),rows)
        self.close(max(abs(gram[i][j]) for i in range(n) for j in range(n) if i!=j),1/7)
        for i in range(n):self.close(gram[i][i],1)
        truth=[0,1.1,0,0,-.6,0,.35,0];b=[dot(row,truth) for row in rows]
        residual=b[:];support=[];estimate=[0.]*n
        for _ in range(3):
            chosen=max((j for j in range(n) if j not in support),key=lambda j:abs(dot(columns[j],residual)))
            support.append(chosen);sub=[[row[j] for j in support] for row in rows]
            coeff=solve(matmul(transpose(sub),sub),[dot(col,b) for col in transpose(sub)])
            residual=[y-dot(row,coeff) for row,y in zip(sub,b)]
        for j,v in zip(support,coeff):estimate[j]=v
        for a,c in zip(estimate,truth):self.close(a,c)
        # Every feasible vector is truth+t*1: weighted median minimizes l1.
        objectives=[sum(abs(v+t) for v in truth) for t in (-1.1,-.35,0,.6)]
        self.close(min(objectives),sum(abs(v) for v in truth))
        # ISTA solves a separate penalized objective and is checked by its KKT
        # residual, not by comparing it with the planted exact sparse vector.
        lam=.07;step=7/8;x=[0.]*n
        soft=lambda v,t:math.copysign(max(abs(v)-t,0),v)
        objective=lambda z:.5*sum((dot(row,z)-y)**2 for row,y in zip(rows,b))+lam*sum(abs(v) for v in z)
        previous=objective(x)
        for _ in range(600):
            error=[dot(row,x)-y for row,y in zip(rows,b)];gradient=[dot(col,error) for col in columns]
            x=[soft(v-step*g,step*lam) for v,g in zip(x,gradient)]
            current=objective(x);self.assertLessEqual(current,previous+1e-12);previous=current
        gradient=[dot(col,[dot(row,x)-y for row,y in zip(rows,b)]) for col in columns]
        for v,g in zip(x,gradient):
            if abs(v)>1e-8:self.close(g+math.copysign(lam,v),0,1e-7)
            else:self.assertLessEqual(abs(g),lam+1e-7)
        for center in (-1.7,-.2,.1,.9,2.3):
            prox=soft(center,.35)
            value=lambda v:.5*(v-center)**2+.35*abs(v)
            self.assertLessEqual(value(prox),min(value(i/1000) for i in range(-3000,3001))+1e-12)
        self.assertLess(abs(.5),abs(1))  # [1,2]x=1: l1 can prefer the second column
    def test_filter_banks(self):
        a=1/math.sqrt(2);s=2/5;t=-3/7
        banks=[({0:a,1:a},{0:a,1:-a},{0:a,1:a},{0:-a,1:a},1),
               ({0:1,1:s},{1:1,2:t,3:s*t},{2:1,3:-t,4:s*t},{1:1,2:-s},2)]
        rng=random.Random(812)
        for h0,h1,f0,f1,delay in banks:
            for w in [i*math.pi/31 for i in range(63)]:
                z=cmath.exp(1j*w)
                transfer=.5*(zvalue(f0,z)*zvalue(h0,z)+zvalue(f1,z)*zvalue(h1,z))
                alias=.5*(zvalue(f0,z)*zvalue(h0,-z)+zvalue(f1,z)*zvalue(h1,-z))
                self.close(transfer,z**(-delay));self.close(alias,0)
            # Full convolution/downsample/upsample reconstruction: independent
            # of the modulation-domain identity and includes boundary tails.
            source={i:rng.uniform(-1,1) for i in range(21)};output={}
            for h,f in ((h0,f0),(h1,f1)):
                analyzed=conv(source,h);decimated={i:v for i,v in analyzed.items() if i%2==0}
                for i,v in conv(decimated,f).items():output[i]=output.get(i,0)+v
            for i in range(-2,35):self.close(output.get(i,0),source.get(i-delay,0))
        # Lifting polyphase matrix: R includes the delayed odd synthesis row.
        for w in (.1,.8,2.2):
            z=cmath.exp(1j*w);e=[[1,s],[t/z,1+s*t/z]]
            r=[[(1+s*t/z)/z,-s/z],[-t/z**2,1/z]]
            product=matmul(r,e)
            for i,j in itertools.product(range(2),repeat=2):self.close(product[i][j],(1/z if i==j else 0))
        h0,h1,f0,f1,_=banks[1];g={0:1,1:.2}
        f0,f1=conv(f0,g),conv(f1,g)
        self.assertGreater(abs(.5*(response(f0,.4)*response(h0,.4)+response(f1,.4)*response(h1,.4))-cmath.exp(-.8j)),.1)
    def test_allpass_minimum_phase(self):
        a=4/7
        for w in [i*math.pi/53 for i in range(107)]:
            z=cmath.exp(1j*w);original=1-1.75/z;minimum=1.75-1/z;ap=(a-1/z)/(1-a/z)
            self.close(original,minimum*ap);self.close(abs(ap),1)
            # Derivative of log phase via centered differences avoids unwrap.
            eps=1e-5;func=lambda v:(cmath.exp(-1j*v)-a)/(1-a*cmath.exp(-1j*v))
            derivative=(func(w+eps)-func(w-eps))/(2*eps)
            delay=-(derivative/func(w)).imag
            self.close(delay,(1-a*a)/abs(1-a/z)**2,2e-8)
        energy_original=[1,1.75**2];energy_min=[1.75**2,1]
        self.assertGreater(sum(energy_min[:1]),sum(energy_original[:1]));self.close(sum(energy_min),65/16)
        # Convolution with a long allpass impulse response recovers the FIR.
        impulse={0:a,**{n:-(1-a*a)*a**(n-1) for n in range(1,100)}}
        actual=conv({0:1.75,1:-1},impulse)
        for n in range(100):self.close(actual.get(n,0),1 if n==0 else -1.75 if n==1 else 0)
        self.close(sum(abs(v)**2 for v in impulse.values()),1)
    def test_record_contract(self):
        data=json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'));records={r['id']:r for r in data['concepts']}
        for identifier in IDS:
            record=records[identifier]
            self.assertEqual(record['verification_status'],'cross_checked');self.assertIsNone(record['demo'])
            self.assertEqual(record['url'],f'/math/{identifier}/')
            self.assertTrue(record['example']);self.assertTrue(record['pitfall']);self.assertTrue(record['question'])
            self.assertGreaterEqual(len(record['derivation']),3);self.assertLessEqual(len(record['derivation']),5)
            self.assertTrue(all(r['target'] in records for r in record['relationships']))

if __name__=='__main__':unittest.main()
