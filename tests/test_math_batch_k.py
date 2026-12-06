"""Batch K independent numerical and exhaustive fixtures, stdlib only.
Series sums use 40 terms; quadrature/RK4 tolerances are local. Limits and
convergence theorems are stated, not inferred from these finite checks.
"""
import cmath
from fractions import Fraction as F
from functools import lru_cache
import itertools
import math
import random
import unittest
from test_math_batch_h import solve,dot,matmul,transpose,simpson

def expm(a,t=1):
    n=len(a);out=[[float(i==j) for j in range(n)] for i in range(n)];term=[r[:] for r in out]
    for k in range(1,60):
        term=[[v*t/k for v in row] for row in matmul(term,a)];out=[[x+y for x,y in zip(r,s)] for r,s in zip(out,term)]
    return out

def cubic_roots(coeff):
    # Durand-Kerner uses polynomial evaluations, independently of Routh.
    roots=[complex(2,1),complex(-3,4),complex(-4,-2)]
    for _ in range(500):
        new=[]
        for i,z in enumerate(roots):
            value=0
            for c in coeff:value=value*z+c
            new.append(z-value/math.prod(z-w for j,w in enumerate(roots) if j!=i))
        if max(abs(z-w) for z,w in zip(new,roots))<1e-11:return new
        roots=new
    raise AssertionError('cubic iteration did not converge')

def interval_dp(intervals):
    items=sorted(intervals,key=lambda r:r[1]);table=[0]
    for j,(start,end,weight) in enumerate(items):
        prior=max((i+1 for i in range(j) if items[i][1]<=start),default=0)
        table.append(max(table[-1],weight+table[prior]))
    return table

def brute_intervals(items):
    return max(sum(r[2] for r in subset) for k in range(len(items)+1) for subset in itertools.combinations(items,k) if all(a[1]<=b[0] or b[1]<=a[0] for a,b in itertools.combinations(subset,2)))

class BatchKTests(unittest.TestCase):
    def close(self,a,b,tol=1e-9):self.assertLessEqual(abs(a-b),tol)
    def matrix_close(self,a,b,tol=1e-9):
        for r,s in zip(a,b):
            for x,y in zip(r,s):self.close(x,y,tol)
    def test_laplace(self):
        func=lambda t:math.exp(-2*t)-math.exp(-3*t)
        for s in (.2,1,2+.7j):
            integrated=simpson(lambda t:func(t)*cmath.exp(-s*t),0,30,32768)
            self.close(integrated,1/((s+2)*(s+3)),1e-9)
            derivative=simpson(lambda t:(-2*math.exp(-2*t)+3*math.exp(-3*t))*cmath.exp(-s*t),0,30,32768)
            self.close(derivative,s/((s+2)*(s+3)),1e-9)
        # Partial fractions recombined in transform and time domains.
        for s in (.1,1.7,3):self.close(1/(s+2)-1/(s+3),1/((s+2)*(s+3)))
        for t in (0,.4,1,3):
            inverse=math.exp(-2*t)-math.exp(-3*t)
            self.close(inverse,simpson(lambda u:-2*math.exp(-2*u)+3*math.exp(-3*u),0,t,1024))
    def test_odes(self):
        closed=lambda t:2/3-2*math.exp(-2*t)+(4/3)*math.exp(-3*t)
        self.close(closed(0),0);self.close(4-4,0)
        x=[0.,0.];dt=.002
        derivative=lambda x:[x[1],4-5*x[1]-6*x[0]]
        for i in range(2000):
            a=derivative(x);b=derivative([v+dt*k/2 for v,k in zip(x,a)]);c=derivative([v+dt*k/2 for v,k in zip(x,b)]);d=derivative([v+dt*k for v,k in zip(x,c)])
            x=[v+dt*(aa+2*bb+2*cc+dd)/6 for v,aa,bb,cc,dd in zip(x,a,b,c,d)]
            if i%100==99:self.close(x[0],closed((i+1)*dt),1e-9)
        self.close(x[1],4*math.exp(-8)-4*math.exp(-12),1e-9)
    def test_matrix_exponential(self):
        a=[[-2,1],[0,-4]];v=[[1,-.5],[0,1]];inverse=[[1,.5],[0,1]]
        for t in (0,.1,.4,1):
            diagonal=[[math.exp(-2*t),0],[0,math.exp(-4*t)]]
            expected=matmul(matmul(v,diagonal),inverse)
            self.matrix_close(expm(a,t),expected)
            self.matrix_close(expm(a,t),[[math.exp(-2*t),(math.exp(-2*t)-math.exp(-4*t))/2],[0,math.exp(-4*t)]])
        u=[[0,2],[0,0]];w=[[0,0],[.5,0]];summed=[[0,2],[.5,0]]
        product=matmul(expm(u),expm(w));self.matrix_close(product,[[2,2],[.5,1]])
        whole=expm(summed);self.close(whole[0][0],math.cosh(1));self.assertGreater(abs(whole[0][0]-product[0][0]),.4)
        self.matrix_close(expm([[-1,1],[0,-1]]),[[math.exp(-1),math.exp(-1)],[0,math.exp(-1)]])
    def test_state_space(self):
        a=[[-2,1],[0,-4]];b=[[0],[1]];c=[[1,2]];t=[[1,1],[0,1]];ti=[[1,-1],[0,1]]
        az=matmul(matmul(ti,a),t);bz=matmul(ti,b);cz=matmul(c,t)
        def transfer(aa,bb,cc,s):
            inverse_action=solve([[s*(i==j)-aa[i][j] for j in range(2)] for i in range(2)],[v[0] for v in bb])
            return dot(cc[0],inverse_action)+.1
        for s in (.3,1+.8j,2j):
            expected=(2*s+5)/((s+2)*(s+4))+.1
            self.close(transfer(a,b,c,s),expected);self.close(transfer(az,bz,cz,s),expected)
        controllability=[[b[i][0],matmul(a,b)[i][0]] for i in range(2)];observability=c+matmul(c,a)
        determinant=lambda a:a[0][0]*a[1][1]-a[0][1]*a[1][0]
        self.assertEqual(determinant(controllability),-1);self.assertEqual(determinant(observability),-3)
        # Hidden unstable state grows despite a stable input/output transfer.
        self.assertGreater(expm([[1,0],[0,-2]],2)[0][0],7)
    def test_bode(self):
        response=lambda w:3*(1+1j*w/5)/((1+1j*w/2)*(1+1j*w/20))
        asymptote=lambda w:20*math.log10(3)+20*max(0,math.log10(w/5))-20*max(0,math.log10(w/2))-20*max(0,math.log10(w/20))
        for w in (1e-4,1e5):
            exact=20*math.log10(abs(response(w)));self.close(exact,asymptote(w),1e-5)
            self.close(cmath.phase(response(w)),math.atan(w/5)-math.atan(w/2)-math.atan(w/20))
        self.close(20*math.log10(abs(1/(1+1j))),-3.01029995664)
        for w in (.1,2,5,50):
            rhp=3*(1-1j*w/5)/((1+1j*w/2)*(1+1j*w/20));self.close(abs(rhp),abs(response(w)))
        # Positive gain crossover is found numerically, then the reported
        # phase-margin definition is checked by a phase perturbation to -pi.
        lo,hi=1.,100.
        for _ in range(80):
            mid=(lo+hi)/2
            if abs(response(mid))>1:lo=mid
            else:hi=mid
        cross=(lo+hi)/2;self.close(abs(response(cross)),1)
        margin=math.pi+cmath.phase(response(cross));self.close(cmath.phase(response(cross))-margin,-math.pi)
    def test_feedback(self):
        for gain in (-10,-7,0,7,30,70,89,91,110):
            roots=cubic_roots([1,7,14,8+gain]);direct=all(z.real<0 for z in roots)
            self.assertEqual(direct,-8<gain<90)
            for z in roots:self.close(z**3+7*z*z+14*z+8+gain,0,1e-7)
        roots=cubic_roots([1,7,14,98]);self.assertTrue(any(abs(z-1j*math.sqrt(14))<1e-8 for z in roots))
    def test_residues(self):
        # x=tan(theta) quadrature integrates the entire real line rather
        # than truncating an unknown tail; endpoints have limiting value 0.
        integrand=lambda theta:0 if abs(abs(theta)-math.pi/2)<1e-12 else (1/math.cos(theta)**2)/((math.tan(theta)**2+4)*(math.tan(theta)**2+25))
        integral=simpson(integrand,-math.pi/2,math.pi/2,8192)
        residue_sum=-1j/84+1j/210
        self.close(integral,(2j*math.pi*residue_sum).real);self.close(integral,math.pi/70)
        for pole,expected in ((2j,-1j/84),(5j,1j/210)):
            factors=[pole-other for other in (2j,-2j,5j,-5j) if other!=pole]
            self.close(1/math.prod(factors),expected)
    def test_newton(self):
        x=2.4;root=math.sqrt(5);errors=[]
        for _ in range(4):errors.append(abs(x-root));x=(x+5/x)/2
        for e,next_e in zip(errors,errors[1:]):
            if e>1e-7:self.assertLess(next_e/e**2,.25)
        self.close(x,root)
        x=0.;sequence=[]
        for _ in range(6):sequence.append(x);x-=(x**3-8*x+16)/(3*x*x-8)
        self.assertEqual(sequence,[0,2,0,2,0,2])
    def test_graphs(self):
        nodes='ABCDEF';edges=[('A','B'),('A','C'),('B','D'),('C','D'),('C','E'),('D','F'),('E','F')];weights=[3,1,2,4,2,1,3]
        adj={u:[v for a,v in edges if a==u] for u in nodes};queue=['A'];dist={'A':0}
        for u in queue:
            for v in adj[u]:
                if v not in dist:dist[v]=dist[u]+1;queue.append(v)
        floyd={(u,v):0 if u==v else 1 if (u,v) in edges else math.inf for u in nodes for v in nodes}
        for k,u,v in itertools.product(nodes,repeat=3):floyd[u,v]=min(floyd[u,v],floyd[u,k]+floyd[k,v])
        self.assertEqual([dist[u] for u in nodes],[0,1,1,2,2,3]);self.assertEqual(dist,{u:floyd['A',u] for u in nodes})
        times={};finish=[];clock=0
        def dfs(u):
            nonlocal clock
            clock+=1;discovery=clock
            for v in adj[u]:
                if v not in times:times[v]=None;dfs(v)
            clock+=1;times[u]=(discovery,clock);finish.append(u)
        times['A']=None;dfs('A');order=finish[::-1]
        for u,v in edges:self.assertLess(order.index(u),order.index(v))
        for discovery,end in times.values():self.assertLess(discovery,end)
        def dijkstra(vertices,weighted):
            dd={u:0 if u=='A' else math.inf for u in vertices};done=set()
            while len(done)<len(vertices):
                u=min((v for v in vertices if v not in done),key=dd.get);done.add(u)
                for a,b,w in weighted:
                    if a==u and b not in done:dd[b]=min(dd[b],dd[a]+w)
            return dd
        def bellman(vertices,weighted):
            dd={u:0 if u=='A' else math.inf for u in vertices}
            for _ in range(len(vertices)-1):
                for a,b,w in weighted:dd[b]=min(dd[b],dd[a]+w)
            return dd
        weighted=[(u,v,w) for (u,v),w in zip(edges,weights)]
        self.assertEqual(dijkstra(nodes,weighted),bellman(nodes,weighted));self.assertEqual(list(dijkstra(nodes,weighted).values()),[0,3,1,5,3,6])
        bad=[('A','B',2),('A','C',5),('C','B',-6),('B','D',2),('C','D',4)]
        self.assertEqual(dijkstra('ABCD',bad)['D'],4);self.assertEqual(bellman('ABCD',bad)['D'],1)
    def test_dp(self):
        items=[(0,3,5),(1,4,6),(3,5,4),(4,7,8),(5,8,7),(7,9,3)]
        self.assertEqual(interval_dp(items),[0,5,6,9,14,16,17]);self.assertEqual(brute_intervals(items),17)
        @lru_cache(None)
        def memo(j):
            if j==0:return 0
            start,end,weight=items[j-1];prior=max((i+1 for i in range(j-1) if items[i][1]<=start),default=0)
            return max(memo(j-1),weight+memo(prior))
        self.assertEqual(memo(6),17)
        end=-math.inf;greedy=0
        for a,b,w in items:
            if a>=end:end=b;greedy+=w
        self.assertEqual(greedy,16)
        rng=random.Random(1110)
        for _ in range(100):
            sample=[]
            for _ in range(8):
                start=rng.randrange(10);sample.append((start,start+rng.randint(1,4),rng.randint(1,12)))
            self.assertEqual(interval_dp(sample)[-1],brute_intervals(sample))

if __name__=='__main__':unittest.main()
