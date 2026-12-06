"""Seeded original data and independent probability/classification fixtures."""
from fractions import Fraction as F
import itertools,json,math,random,unittest
from pathlib import Path
from test_math_batch_h import simpson,dot,matmul,transpose,solve
ROOT=Path(__file__).resolve().parents[1]
EXAMPLES={'random-variables-pmf-pdf-cdf': 'Put mass .3 at −1 and weight .7 uniform on [0,2]. Then F(x)=.3·1{x>−1}+.7·clip(x/2,0,1), E[X]=.4 and P(X<1)=.65. Quantiles at p=.2 and .5 are −1 and 4/7. Seed 2101 generates the independent mixture simulation used to check these values.', 'discrete-distributions-family': 'For five independent trials with p=.4, P(K=2)=.3456, E[K]=2 and Var K=1.2. A geometric waiting count with p=.4 has mean 2.5. A Poisson count with λ=1.7 has mean and variance 1.7. Seed 2102 generates the trial/count fixtures, distinct from these theoretical moments.', 'continuous-distributions-family': 'Use Uniform[−2,3], Exp(.7), Normal(1.2,1.8²), Laplace(.4,.8) and Rayleigh(1.3). Their means are .5,10/7,1.2,.4 and 1.3√(π/2). For the normal law, P(X<3)=Φ(1). Seed 2103 generates the independent sample fixtures.', 'functions-of-random-variables': 'For X uniform on [−1,3] and Y=X², F_Y(y)=√y/2 on 0≤y≤1 and (1+√y)/4 on 1≤y≤9. Thus f_Y=1/(4√y) on (0,1), and 1/(8√y) on (1,9). Bins [0,.25,1,4,9] each have probability .25; seed 2104 checks them by simulation. E[Y]=7/3.', 'joint-marginal-distributions': 'Seed 2105 generates row-major weights [3, 7, 1, 7, 8, 2], normalized by 28, on X=(−1,2),Y=(0,3,5). Summation gives its marginals and covariance. Separately f(x,y)=(2/3)(x+2y) on [0,1]² has f_X=(2/3)(x+1), f_Y=(1+4y)/3 and f_(Y|X)=(x+2y)/(x+1). For the table E[X]=23/28, E[Y]=15/7 and covariance=-51/196.', 'sums-of-random-variables': 'For independent X uniform on [0,2] and Y uniform on [0,3], Z=X+Y has density z/6 on (0,2), 1/3 on (2,3), (5−z)/6 on (3,5), and zero elsewhere. Its mean is 2.5 and variance 13/12; seed 2106 generates the sample check. Normal(−.4,.7²)+Normal(1.3,1.1²) is Normal(.9,1.7), and Poisson(.8)+Poisson(1.6) is Poisson(2.4).', 'bayes-decision-theory': 'Use class means −1.1 and 1.7, common standard deviation .9 and priors .6,.4. Minimum-error classification chooses class 1 above γ=.3+(.81/2.8)ln(1.5). With false-positive cost 3 and false-negative cost 1, γ=.3+(.81/2.8)ln(4.5). Seed 2107 generates original class samples for the fixture.', 'linear-discriminants-perceptron': 'Seed 2108 makes four points near (−2,−1) with label −1 and four near (1,2) with label +1, independently jittering each coordinate uniformly by at most .3. Starting from zero weights and unit step, the perceptron separates this original fixture in finitely many passes; the least-squares label fit also separates it. It takes one update, ending at w≈(1.826470,.812281), b=−1.', 'k-nearest-neighbors': 'Seed 2109 draws nine points uniformly from [−2,2]×[−1,3], labelled 1 when x+y>.5 and 0 otherwise. For query (0,.7), the fixture uses k=3 Euclidean neighbours with ties broken by sample index. Exhaustive three-point subset comparison checks the selected neighbour set. The nearest zero-based sample indices are (0,6,7), with labels (0,1,0), so the predicted class is 0.', 'principal-component-analysis': 'Seed 2110 generates twenty independent latent pairs, first coordinate uniform on [−3,3] and second on [−.6,.6], then rotates each by .6 radians. Centering and a 2×2 covariance eigen-solve give the first component; power iteration independently verifies its direction and explained variance. A first unit direction is approximately (.849227,.528028), with explained fraction .978584.', 'k-means-clustering': 'Seed 2111 makes four points near (−2,1) and four near (2,−1), with independent coordinate jitter uniform in [−.4,.4]. For k=2 initialized at samples 0 and 4, Lloyd’s method recovers the two four-point groups. On this tiny fixture, enumerating every binary assignment confirms the attained minimum. The final centers are approximately (−2.145321,1.006438),(1.953249,−.968401), with objective .496854.', 'classifier-evaluation': 'Seed 2112 generates twelve scores uniformly on [0,1] with independently drawn binary labels. Threshold .55 yields the fixture’s confusion matrix; its ROC AUC is checked both by trapezoids and all positive–negative score pairs. A seeded index shuffle separates eight training indices from four test indices without overlap. Draw scores first, then labels; the counts are TP=1,FP=1,FN=3,TN=7, precision .5, recall .25, error 1/3 and AUC=.40625.'}
class BatchUTests(unittest.TestCase):
    def close(self,a,b,tol=1e-8):self.assertLessEqual(abs(a-b),tol)
    def test_example_fixtures(self):
        records={r['id']:r for r in json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}
        for slug,text in EXAMPLES.items():self.assertEqual(records[slug]['example'],text)
    def test_random_variables(self):
        rng=random.Random(2101);samples=[-1 if rng.random()<.3 else rng.uniform(0,2) for _ in range(20000)]
        self.close(sum(samples)/len(samples),.4,.03);self.close(sum(x<1 for x in samples)/len(samples),.65,.015)
        cdf=lambda x:.3*(x>-1)+.7*min(1,max(0,x/2))
        self.close(cdf(1),.65);self.close(cdf(4/7),.5)
        self.close(cdf(-1+1e-8)-cdf(-1),.3)
    def test_discrete(self):
        p=.4;n=5
        enumeration=[(sum(bits),math.prod(p if b else 1-p for b in bits)) for bits in itertools.product((0,1),repeat=n)]
        pmf=[sum(prob for value,prob in enumeration if value==k) for k in range(n+1)]
        self.close(pmf[2],.3456);self.close(sum(k*v for k,v in enumerate(pmf)),2);self.close(sum((k-2)**2*v for k,v in enumerate(pmf)),1.2)
        geometric=[p*(1-p)**(k-1) for k in range(1,200)];self.close(sum(geometric),1);self.close(sum(k*v for k,v in enumerate(geometric,1)),2.5);self.close(sum((k-2.5)**2*v for k,v in enumerate(geometric,1)),3.75)
        lam=1.7;poisson=[math.exp(-lam)*lam**k/math.factorial(k) for k in range(50)];self.close(sum(poisson),1);self.close(sum(k*v for k,v in enumerate(poisson)),lam)
        self.close(sum((k-lam)**2*v for k,v in enumerate(poisson)),lam)
        uniform=list(range(-2,5));mu=sum(uniform)/len(uniform);self.close(mu,1);self.close(sum((x-mu)**2 for x in uniform)/len(uniform),(len(uniform)**2-1)/12)
        rng=random.Random(2102);draws=[sum(rng.random()<p for _ in range(n)) for _ in range(6000)];self.close(sum(draws)/len(draws),2,.06)
    def test_continuous(self):
        # Split nonsmooth Laplace density at its center and use wide tails.
        families=[(lambda x:1/5,-2,3,.5,25/12),
          (lambda x:.7*math.exp(-.7*x),0,70,1/.7,1/.7**2),
          (lambda x:math.exp(-.5*((x-1.2)/1.8)**2)/(1.8*math.sqrt(2*math.pi)),-20,23,1.2,1.8**2),
          (lambda x:math.exp(-abs(x-.4)/.8)/1.6,-30,30,.4,2*.8**2),
          (lambda x:x/1.3**2*math.exp(-x*x/(2*1.3**2)),0,15,1.3*math.sqrt(math.pi/2),(2-math.pi/2)*1.3**2)]
        for index,(density,a,b,mu,var) in enumerate(families):
            def integrate(f):
                if index==3:return simpson(f,a,.4,8192)+simpson(f,.4,b,8192)
                return simpson(f,a,b,8192)
            self.close(integrate(density),1,1e-7);self.close(integrate(lambda x:x*density(x)),mu,1e-7);self.close(integrate(lambda x:(x-mu)**2*density(x)),var,1e-6)
        rng=random.Random(2103);sample=[rng.gauss(1.2,1.8) for _ in range(10000)];self.close(sum(x<3 for x in sample)/len(sample),.5*(1+math.erf(1/math.sqrt(2))),.02)
    def test_transform(self):
        rng=random.Random(2104);samples=[rng.uniform(-1,3)**2 for _ in range(25000)];bounds=[0,.25,1,4,9]
        for lo,hi in zip(bounds,bounds[1:]):self.close(sum(lo<=x<hi for x in samples)/len(samples),.25,.015)
        self.close(sum(samples)/len(samples),7/3,.06)
        # Square-root substitution removes the endpoint singularity for
        # density quadrature; the two branches have weights 1/2 and 1/4.
        self.close(simpson(lambda u:.5,0,1)+simpson(lambda u:.25,1,3),1)
    def test_joint(self):
        rng=random.Random(2105);w=[rng.randint(1,8) for _ in range(6)];p=[F(v,sum(w)) for v in w];pairs=list(itertools.product((-1,2),(0,3,5)))
        px=[sum(p[i*3+j] for j in range(3)) for i in range(2)];py=[sum(p[i*3+j] for i in range(2)) for j in range(3)];self.assertEqual(sum(px),1);self.assertEqual(sum(py),1)
        ex=sum(pr*x for pr,(x,y) in zip(p,pairs));ey=sum(pr*y for pr,(x,y) in zip(p,pairs));cov=sum(pr*(x-ex)*(y-ey) for pr,(x,y) in zip(p,pairs));self.assertEqual((ex,ey,cov),(F(23,28),F(15,7),F(-51,196)))
        density=lambda x,y:(2/3)*(x+2*y)
        self.close(simpson(lambda x:simpson(lambda y:density(x,y),0,1,128),0,1,128),1)
        for x in (0,.3,1):self.close(simpson(lambda y:(x+2*y)/(x+1),0,1),1)
    def test_sums(self):
        pdf=lambda z:z/6 if 0<z<2 else 1/3 if 2<=z<=3 else (5-z)/6 if 3<z<5 else 0
        self.close(sum(simpson(pdf,a,b) for a,b in ((0,2),(2,3),(3,5))),1)
        for z in (.3,1.4,2.7,4.1):self.close(simpson(lambda x:1/6,max(0,z-3),min(2,z)),pdf(z))
        rng=random.Random(2106);samples=[rng.uniform(0,2)+rng.uniform(0,3) for _ in range(20000)];mu=sum(samples)/len(samples);self.close(mu,2.5,.04);self.close(sum((x-mu)**2 for x in samples)/len(samples),13/12,.04)
    def test_bayes(self):
        density=lambda x,mu:math.exp(-.5*((x-mu)/.9)**2)/(.9*math.sqrt(2*math.pi))
        for false_positive in (1,3):
            threshold=.3+.81/2.8*math.log(.6*false_positive/.4)
            for i in range(-80,81):
                x=i/20
                # Compare conditional risks from raw likelihoods rather than
                # reusing the log-threshold calculation.
                choose1=.6*false_positive*density(x,-1.1)<.4*density(x,1.7)
                self.assertEqual(choose1,x>threshold)
        rng=random.Random(2107);sample=[rng.gauss(-1.1,.9) for _ in range(8)]+[rng.gauss(1.7,.9) for _ in range(8)];self.assertEqual(len(sample),16)
    def test_perceptron(self):
        rng=random.Random(2108);points=[];labels=[]
        for center,label in [((-2,-1),-1),((1,2),1)]:
            for _ in range(4):points.append([v+rng.uniform(-.3,.3) for v in center]);labels.append(label)
        w=[0.,0.];b=0;updates=0
        for epoch in range(100):
            changed=False
            for x,y in zip(points,labels):
                if y*(dot(w,x)+b)<=0:w=[v+y*z for v,z in zip(w,x)];b+=y;updates+=1;changed=True
            if not changed:break
        else:self.fail('separable fixture did not converge')
        self.assertEqual(updates,1);self.assertEqual(b,-1);self.close(w[0],1.826470,1e-6);self.close(w[1],.812281,1e-6)
        self.assertTrue(all(y*(dot(w,x)+b)>0 for x,y in zip(points,labels)))
        rows=[[1]+x for x in points];beta=solve(matmul(transpose(rows),rows),[dot(col,labels) for col in transpose(rows)])
        self.assertTrue(all(y*dot(row,beta)>0 for row,y in zip(rows,labels)))
    def test_knn(self):
        rng=random.Random(2109);points=[(rng.uniform(-2,2),rng.uniform(-1,3)) for _ in range(9)];labels=[int(x+y>.5) for x,y in points];query=(0,.7)
        distances=[sum((a-b)**2 for a,b in zip(x,query)) for x in points];nearest=sorted(range(9),key=lambda i:(distances[i],i))[:3]
        brute=min(itertools.combinations(range(9),3),key=lambda subset:sum(distances[i] for i in subset))
        self.assertEqual(set(nearest),set(brute));self.assertEqual(nearest,[0,6,7]);self.assertEqual([labels[i] for i in nearest],[0,1,0])
    def test_pca(self):
        rng=random.Random(2110);data=[]
        for _ in range(20):
            a,b=rng.uniform(-3,3),rng.uniform(-.6,.6);data.append([a*math.cos(.6)-b*math.sin(.6),a*math.sin(.6)+b*math.cos(.6)])
        mean=[sum(x[j] for x in data)/20 for j in range(2)];centered=[[x[j]-mean[j] for j in range(2)] for x in data];cov=[[sum(x[i]*x[j] for x in centered)/19 for j in range(2)] for i in range(2)]
        a,b,d=cov[0][0],cov[0][1],cov[1][1];eigen=(a+d+math.sqrt((a-d)**2+4*b*b))/2;direction=[b,eigen-a];norm=math.hypot(*direction);direction=[v/norm for v in direction]
        power=[1.,1.]
        for _ in range(100):
            y=[dot(row,power) for row in cov];norm=math.hypot(*y);power=[v/norm for v in y]
        self.close(abs(dot(direction,power)),1);self.close(eigen/(a+d),.978584,1e-6);self.close(direction[0],.849227,1e-6)
        projected=[dot(x,direction) for x in centered];self.close(sum(v*v for v in projected)/19,eigen)
    def test_kmeans(self):
        rng=random.Random(2111);data=[(c[0]+rng.uniform(-.4,.4),c[1]+rng.uniform(-.4,.4)) for c in [(-2,1)]*4+[(2,-1)]*4];centers=[data[0],data[4]];previous=math.inf
        def objective(assignment):
            groups=[[x for x,g in zip(data,assignment) if g==k] for k in range(2)]
            if any(not g for g in groups):return math.inf
            means=[[sum(x[j] for x in group)/len(group) for j in range(2)] for group in groups]
            return sum(sum((v-c)**2 for v,c in zip(x,means[g])) for x,g in zip(data,assignment))
        for _ in range(10):
            assigned=[min(range(2),key=lambda k:sum((a-b)**2 for a,b in zip(x,centers[k]))) for x in data]
            groups=[[x for x,g in zip(data,assigned) if g==k] for k in range(2)];centers=[[sum(x[j] for x in group)/len(group) for j in range(2)] for group in groups]
            value=objective(assigned);self.assertLessEqual(value,previous+1e-12);previous=value
        self.assertEqual(assigned,[0]*4+[1]*4);self.close(value,min(objective(a) for a in itertools.product(range(2),repeat=8)))
        self.close(value,.496854,1e-6)
    def test_evaluation(self):
        rng=random.Random(2112);scores=[rng.random() for _ in range(12)];labels=[rng.randrange(2) for _ in range(12)]
        counts=[sum(y==label and (score>=.55)==prediction for score,y in zip(scores,labels)) for label,prediction in ((1,True),(0,True),(1,False),(0,False))]
        self.assertEqual(counts,[1,1,3,7])
        positives=[s for s,y in zip(scores,labels) if y];negatives=[s for s,y in zip(scores,labels) if not y]
        pairwise=sum((p>n)+.5*(p==n) for p in positives for n in negatives)/(len(positives)*len(negatives))
        roc=[(0.,0.)]
        for threshold in sorted(set(scores),reverse=True):roc.append((sum(n>=threshold for n in negatives)/len(negatives),sum(p>=threshold for p in positives)/len(positives)))
        auc=sum((b[0]-a[0])*(b[1]+a[1])/2 for a,b in zip(roc,roc[1:]));self.close(auc,pairwise);self.close(auc,.40625)
        indices=list(range(12));rng.shuffle(indices);self.assertFalse(set(indices[:8])&set(indices[8:]));self.assertEqual(len(indices[8:]),4)
if __name__=='__main__':unittest.main()
