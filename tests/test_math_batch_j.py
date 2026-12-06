"""Independent batch J fixtures; stdlib only, seed and tolerances local.
Finite checks illustrate stated theorems rather than proving them.
"""
import cmath
from fractions import Fraction as F
import itertools
import math
import random
import unittest
from test_math_batch_h import solve,dot,transpose,matmul,simpson

def jacobi(matrix):
    a=[list(row) for row in matrix];n=len(a);v=[[float(i==j) for j in range(n)] for i in range(n)]
    for _ in range(100*n*n):
        p,q=max(((i,j) for i in range(n) for j in range(i+1,n)),key=lambda ij:abs(a[ij[0]][ij[1]]))
        if abs(a[p][q])<1e-12:break
        theta=.5*math.atan2(2*a[p][q],a[q][q]-a[p][p]);c,s=math.cos(theta),math.sin(theta)
        pp,qq,pq=a[p][p],a[q][q],a[p][q]
        a[p][p]=c*c*pp-2*c*s*pq+s*s*qq;a[q][q]=s*s*pp+2*c*s*pq+c*c*qq;a[p][q]=a[q][p]=0
        for k in range(n):
            if k not in (p,q):
                kp,kq=a[k][p],a[k][q];a[k][p]=a[p][k]=c*kp-s*kq;a[k][q]=a[q][k]=s*kp+c*kq
            vp,vq=v[k][p],v[k][q];v[k][p]=c*vp-s*vq;v[k][q]=s*vp+c*vq
    else:raise AssertionError('Jacobi failed to converge')
    return [a[i][i] for i in range(n)],v

def poisson(rng,rate):
    product=1.;k=0;limit=math.exp(-rate)
    while product>limit:k+=1;product*=rng.random()
    return k-1

class BatchJTests(unittest.TestCase):
    def close(self,a,b,tol=1e-9):self.assertLessEqual(abs(a-b),tol)
    def test_omp(self):
        columns=[[1.,0,0,0],[0,1.,0,0],[0,0,1.,0],[0,0,0,1.],[.5]*4,[.5,.5,-.5,-.5]]
        y=[1.4,0,-.9,0];support=[];res=y[:]
        for expected in (0,2):
            j=max((j for j in range(6) if j not in support),key=lambda j:abs(dot(columns[j],res)));self.assertEqual(j,expected);support.append(j)
            gram=[[dot(columns[i],columns[j]) for j in support] for i in support]
            x=solve(gram,[dot(columns[j],y) for j in support]);res=[y[i]-sum(columns[j][i]*v for j,v in zip(support,x)) for i in range(4)]
            for j in support:self.close(dot(columns[j],res),0)
        self.assertEqual(x,[1.4,-.9]);self.close(sum(v*v for v in res),0)
        candidates=[]
        for ss in itertools.combinations(range(6),2):
            values=solve([[dot(columns[i],columns[j]) for j in ss] for i in ss],[dot(columns[i],y) for i in ss])
            err=sum((y[i]-sum(columns[j][i]*v for j,v in zip(ss,values)))**2 for i in range(4));candidates.append((err,ss))
        self.assertEqual(min(candidates)[1],(0,2));self.assertEqual(sum(e<1e-20 for e,_ in candidates),1)
    def test_ista(self):
        a=[[1,0,0,.3,-.4],[0,1,0,.4,.3],[0,0,1,0,0]];y=[1.3,-.8,.1];columns=transpose(a);l=1.25
        def step(x,lam):
            residual=[dot(row,x)-v for row,v in zip(a,y)];z=[v-dot(col,residual)/l for v,col in zip(x,columns)]
            return [math.copysign(max(abs(v)-lam/l,0),v) for v in z]
        x=[0.]*5;f=x[:];z=f[:];t=1
        for k in range(300):
            x=step(x,.2);new=step(z,.2);tn=(1+math.sqrt(1+4*t*t))/2;z=[v+(t-1)/tn*(v-old) for v,old in zip(new,f)];f=new;t=tn
            if k==0:
                for u,v in zip(x,[.88,-.48,0,0,-.448]):self.close(u,v)
            if k==1:
                for u,v in zip(x,[.91264,-.46848,0,0,-.4096]):self.close(u,v)
        for u,v,w in zip(x,f,[1.1,-.6,0,0,0]):self.close(u,v);self.close(v,w)
        gradient=[dot(col,[dot(row,x)-v for row,v in zip(a,y)]) for col in columns]
        for v,g in zip(x,gradient):
            if abs(v)>1e-8:self.close(g+.2*math.copysign(1,v),0)
            else:self.assertLessEqual(abs(g),.2+1e-10)
        self.assertEqual(step([0]*5,1.3),[0]*5)
        # An excessive scalar step really diverges; >1/L alone is not a
        # necessary/sufficient instability test.
        value=1.
        for _ in range(8):value-=3*value
        self.assertGreater(abs(value),100)
    def test_rip(self):
        columns=[[1,0,0],[0,1,0],[0,0,1],[2/3,1/3,2/3],[1/3,-2/3,2/3]]
        self.close(max(abs(dot(v,v)-1) for v in columns),0)
        deviations=[]
        for u,v in itertools.combinations(columns,2):
            aa,bb,dd=dot(u,u),dot(u,v),dot(v,v)
            eigen=[(aa+dd+s*math.sqrt((aa-dd)**2+4*bb*bb))/2 for s in (-1,1)]
            deviations.extend(abs(e-1) for e in eigen)
            # Rayleigh tests independently check the eigenvalue extrema.
            for theta in [i*math.pi/80 for i in range(160)]:
                coeff=[math.cos(theta),math.sin(theta)];image=[coeff[0]*x+coeff[1]*y for x,y in zip(u,v)]
                self.assertTrue(min(eigen)-1e-12<=dot(image,image)<=max(eigen)+1e-12)
        self.close(max(deviations),2/3)
    def test_music(self):
        m=6;freq=[-.84,1.16];powers=[1.4,.65];noise=.18
        steering=lambda w:[cmath.exp(1j*i*w) for i in range(m)]
        ss=[steering(w) for w in freq]
        r=[[sum(p*s[i]*s[j].conjugate() for p,s in zip(powers,ss))+(noise if i==j else 0) for j in range(m)] for i in range(m)]
        embedded=[[r[i%m][j%m].real if (i<m)==(j<m) else (-1 if i<m else 1)*r[i%m][j%m].imag for j in range(2*m)] for i in range(2*m)]
        eigen,v=jacobi(embedded);order=sorted(range(2*m),key=lambda k:eigen[k]);noise_indices=order[:8]
        for k in noise_indices:self.close(eigen[k],noise)
        # Reassemble the complex projector from the real embedding's blocks.
        projector=[[sum(v[i][k]*v[j][k] for k in noise_indices)+1j*sum(v[i+m][k]*v[j][k] for k in noise_indices) for j in range(m)] for i in range(m)]
        def denominator(w):
            s=steering(w);return sum(s[i].conjugate()*projector[i][j]*s[j] for i,j in itertools.product(range(m),repeat=2)).real
        for true in freq:
            peak=min((true+i*.01 for i in range(-20,21)),key=denominator)
            self.close(peak,true,.010001);self.close(denominator(true),0,1e-8)
        # Eigenvectors actually diagonalize the original real covariance.
        for k in order:
            for i in range(2*m):self.close(sum(embedded[i][j]*v[j][k] for j in range(2*m)),eigen[k]*v[i][k],1e-8)
    def test_factorization(self):
        for k in range(201):
            w=-math.pi+2*math.pi*k/200;z=cmath.exp(-1j*w);h=(1+.5*z)/(1-z/3)
            self.close((4/9)*abs(h)**2,(5+4*math.cos(w))/(10-6*math.cos(w)))
            self.close(h*((1-z/3)/(1+.5*z)),1)
        self.assertTrue(abs(-.5)<1 and abs(1/3)<1)
    def test_cramer_rao(self):
        theta=2.7;n=16
        pmf=[math.exp(-theta)*theta**k/math.factorial(k) for k in range(50)]
        self.close(sum((k/theta-1)**2*p for k,p in enumerate(pmf)),1/theta)
        self.close(sum((k/theta-1)*p for k,p in enumerate(pmf)),0)
        rng=random.Random(1006);estimates=[sum(poisson(rng,theta) for _ in range(n))/n for _ in range(6000)];mu=sum(estimates)/len(estimates)
        empirical=sum((x-mu)**2 for x in estimates)/(len(estimates)-1)
        self.close(empirical,theta/n,.012) # variance relative SE ~sqrt(2/6000)
        self.close(mu,theta,.025)
    def test_neyman_pearson(self):
        cdf=lambda x:.5*(1+math.erf(x/math.sqrt(2)));density=lambda x:math.exp(-x*x/2)/math.sqrt(2*math.pi)
        gamma=-.6+1.3*1.64485362695;fa=1-cdf((gamma+.6)/1.3);pd=1-cdf((gamma-1.1)/1.3)
        self.close(fa,.05,1e-10);self.close(pd,.368,1e-4)
        self.close(simpson(density,(gamma+.6)/1.3,12,4096),fa,1e-9)
        self.close(simpson(density,(gamma-1.1)/1.3,12,4096),pd,1e-9)
        lower=-.6-1.3*1.64485362695
        self.close(cdf((lower+.6)/1.3),fa);self.assertGreater(pd,cdf((lower-1.1)/1.3))
        roc=[(1-cdf((g+.6)/1.3),1-cdf((g-1.1)/1.3)) for g in [5-i*.1 for i in range(101)]]
        self.assertTrue(all(a[0]<=b[0] and a[1]<=b[1] for a,b in zip(roc,roc[1:])))
    def test_matched(self):
        s=[.4,-.7,1.1,.2,-.5];h=s[::-1];q=.35;energy=dot(s,s)
        output=[sum(h[i]*s[n-i] for i in range(5) if 0<=n-i<5) for n in range(9)]
        direct=[0.]*9
        for i,a in enumerate(h):
            for j,b in enumerate(s):direct[i+j]+=a*b
        for a,b in zip(output,direct):self.close(a,b)
        self.close(output[4],2.15);self.close(output[4]**2/(q*dot(h,h)),43/7)
        rng=random.Random(1008)
        for _ in range(500):
            f=[rng.uniform(-1,1) for _ in s];self.assertLessEqual(dot(f,s[::-1])**2/(q*dot(f,f)),energy/q+1e-12)
        c=[[2.,.3],[.3,1.]];pulse=[.7,-.4];weight=solve(c,pulse);snr=dot(weight,pulse)**2/dot(weight,[dot(row,weight) for row in c]);self.close(snr,dot(pulse,weight))
    def test_poisson(self):
        rate=2.3;t=1.7;mu=rate*t
        self.close(sum(math.exp(-mu)*mu**k/math.factorial(k) for k in range(60)),1)
        rng=random.Random(1009);counts=[];kept=[];arrivals=[]
        for _ in range(7000):
            time=0;points=[];marked=0
            while True:
                time+=rng.expovariate(rate)
                if time>t:break
                points.append(time);marked+=rng.random()<.4
            counts.append(len(points));kept.append(marked)
            if len(points)==3:arrivals.append(points[0])
        self.close(sum(counts)/len(counts),mu,.08);self.close(sum(kept)/len(kept),.4*mu,.06)
        self.close(sum(c==3 for c in counts)/len(counts),math.exp(-mu)*mu**3/6,.02)
        self.close(sum(arrivals)/len(arrivals),t/4,.05) # conditional first uniform order statistic
        # Convolution of independent count pmfs validates merging.
        for k in range(12):
            a,b=.7,1.2
            merged=sum(math.exp(-a)*a**j/math.factorial(j)*math.exp(-b)*b**(k-j)/math.factorial(k-j) for j in range(k+1))
            self.close(merged,math.exp(-a-b)*(a+b)**k/math.factorial(k))
    def test_walks(self):
        outcomes=[(-2,F(1,5)),(0,F(1,2)),(3,F(3,10))];n=4
        table=[(sum(x for x,p in seq),math.prod(p for x,p in seq)) for seq in itertools.product(outcomes,repeat=n)]
        mu=sum(x*p for x,p in table);var=sum((x-mu)**2*p for x,p in table)
        self.assertEqual((mu,var),(2,13))
        p=F(57,100);q=1-p;size=7
        matrix=[[F(int(i==j))-(p if j==i+1 else q if j==i-1 else 0) for j in range(1,size)] for i in range(1,size)]
        solution=solve(matrix,[p if i==size-1 else F(0) for i in range(1,size)])
        for i,value in enumerate(solution,1):self.assertEqual(value,(1-(q/p)**i)/(1-(q/p)**size))
        self.assertEqual(solution[2]+(1-solution[2]),1)

if __name__=='__main__':unittest.main()
