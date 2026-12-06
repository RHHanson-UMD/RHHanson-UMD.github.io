"""Independent small-instance algorithm checks; standard library only."""
from collections import deque
from fractions import Fraction as F
import itertools
import math
import random
import unittest

def merge_sort(a):
    if len(a)<2:return list(a),0
    k=len(a)//2;x,c=merge_sort(a[:k]);y,d=merge_sort(a[k:]);out=[];i=j=0
    while i<len(x) and j<len(y):
        c+=1
        if x[i]<=y[j]:out.append(x[i]);i+=1
        else:out.append(y[j]);j+=1
    return out+x[i:]+y[j:],c+d

def select(a,k):
    if len(a)<=5:return sorted(a)[k]
    medians=[sorted(a[i:i+5])[len(a[i:i+5])//2] for i in range(0,len(a),5)];p=select(medians,len(medians)//2)
    lo=[x for x in a if x<p];eq=[x for x in a if x==p];hi=[x for x in a if x>p]
    return select(lo,k) if k<len(lo) else p if k<len(lo)+len(eq) else select(hi,k-len(lo)-len(eq))

class Node:
    def __init__(self,key):self.key=key;self.red=True;self.left=self.right=None

def red(n):return n is not None and n.red
def insert(h,key):
    if h is None:return Node(key)
    if key<h.key:h.left=insert(h.left,key)
    elif key>h.key:h.right=insert(h.right,key)
    if red(h.right) and not red(h.left):
        x=h.right;h.right=x.left;x.left=h;x.red=h.red;h.red=True;h=x
    if red(h.left) and red(h.left.left):
        x=h.left;h.left=x.right;x.right=h;x.red=h.red;h.red=True;h=x
    if red(h.left) and red(h.right):h.red=not h.red;h.left.red=not h.left.red;h.right.red=not h.right.red
    return h

class BatchLTests(unittest.TestCase):
    def test_sorting(self):
        for n in range(1,9):
            worst=0
            for a in itertools.permutations(range(n)):
                result,c=merge_sort(a);self.assertEqual(result,list(range(n)));worst=max(worst,c)
            lower=(math.factorial(n)-1).bit_length();self.assertGreaterEqual(worst,lower)
            if n==5:self.assertEqual((lower,worst),(7,8))
        a=[(17,'a'),(4,'b'),(17,'c'),(9,'d'),(4,'e')];buckets=[[] for _ in range(18)]
        for key,tag in a:buckets[key].append((key,tag))
        self.assertEqual(list(itertools.chain.from_iterable(buckets)),sorted(a,key=lambda x:x[0]))
    def test_selection(self):
        rng=random.Random(1202)
        self.assertEqual(select([23,5,41,12,8,29,3],3),12)
        for n in range(1,60):
            a=[rng.randrange(-90,100) for _ in range(n)]
            for k in range(n):self.assertEqual(select(a,k),sorted(a)[k])
        cost=[0]
        for n in range(1,10001):cost.append(n+cost[n//5]+cost[7*n//10])
        self.assertLess(max(cost[n]/n for n in range(1,len(cost))),20)
    def test_hashing(self):
        p,m=17,5;keys=[1,3,8,11,14,16]
        self.assertEqual([((5*k+2)%p)%m for k in keys],[2,0,3,1,4,4])
        for x,y in itertools.combinations(range(p),2):
            collisions=sum(((a*x+b)%p)%m==((a*y+b)%p)%m for a in range(1,p) for b in range(p))
            self.assertLessEqual(F(collisions,p*(p-1)),F(1,m))
    def test_trees(self):
        keys=[19,7,31,4,13,26,38,11];rng=random.Random(1204)
        def inspect(h):
            if h is None:return 1,-1,[]
            lb,lh,ls=inspect(h.left);rb,rh,rs=inspect(h.right);self.assertEqual(lb,rb)
            if h.red:self.assertFalse(red(h.left) or red(h.right))
            self.assertTrue(all(x<h.key for x in ls));self.assertTrue(all(x>h.key for x in rs))
            return lb+int(not h.red),1+max(lh,rh),ls+[h.key]+rs
        for trial in range(50):
            a=keys[:]
            if trial:rng.shuffle(a)
            root=None
            for i,key in enumerate(a,1):
                root=insert(root,key);root.red=False;black,height,order=inspect(root)
                self.assertLessEqual(height,2*math.log2(i+1));self.assertEqual(order,sorted(a[:i]))
            if trial==0:self.assertEqual(inspect(root)[1],3)
    def test_amortized(self):
        size=0;cap=1;actual=[];amort=[];phi=0
        for _ in range(8):
            cost=1
            if size==cap:cost+=size;cap*=2
            size+=1;new=max(0,2*size-cap);actual.append(cost);amort.append(cost+new-phi);phi=new
        self.assertEqual(actual,[1,2,3,1,5,1,1,1]);self.assertEqual(sum(actual),15);self.assertEqual(sum(amort),23)
        flips=[];charges=[]
        for n in range(8):
            flips.append((n^(n+1)).bit_count());charges.append(flips[-1]+(n+1).bit_count()-n.bit_count())
        self.assertEqual(sum(flips),15);self.assertEqual(charges,[2]*8)
    def test_mst(self):
        vertices=set('ABCDE');edges=[('A','B',4),('A','C',9),('B','C',2),('B','D',6),('C','D',5),('C','E',11),('D','E',3)]
        def kruskal(es):
            parent={v:v for v in vertices}
            def root(v):
                while parent[v]!=v:v=parent[v]
                return v
            chosen=[]
            for u,v,w in sorted(es,key=lambda e:e[2]):
                a,b=root(u),root(v)
                if a!=b:parent[a]=b;chosen.append((u,v,w))
            return chosen
        tree=kruskal(edges);self.assertEqual(sum(e[2] for e in tree),14)
        seen={'A'};prim=[]
        while seen!=vertices:
            edge=min((e for e in edges if (e[0] in seen)!=(e[1] in seen)),key=lambda e:e[2]);prim.append(edge);seen.update(edge[:2])
        brute=[sum(e[2] for e in subset) for subset in itertools.combinations(edges,4) if len(kruskal(subset))==4]
        self.assertEqual(sum(e[2] for e in prim),min(brute));self.assertEqual(brute.count(14),1)
    def test_shortest(self):
        vertices='ABCDE';edges=[('A','B',4),('A','C',9),('B','C',-2),('C','D',3),('B','D',8),('D','E',1),('C','E',7)]
        def bf(es):
            d={v:0 if v=='A' else math.inf for v in vertices}
            for _ in range(len(vertices)-1):
                for u,v,w in es:d[v]=min(d[v],d[u]+w)
            return d,any(d[v]>d[u]+w for u,v,w in es if math.isfinite(d[u]))
        d,negative=bf(edges);self.assertFalse(negative);self.assertEqual(list(d.values()),[0,4,2,5,6])
        fw={(u,v):0 if u==v else math.inf for u in vertices for v in vertices}
        for u,v,w in edges:fw[u,v]=min(fw[u,v],w)
        for k,u,v in itertools.product(vertices,repeat=3):fw[u,v]=min(fw[u,v],fw[u,k]+fw[k,v])
        self.assertEqual(d,{v:fw['A',v] for v in vertices});self.assertTrue(bf(edges+[('D','B',-6)])[1])
    def test_flow(self):
        vertices='sabt';capacities={('s','a'):7,('s','b'):4,('a','b'):3,('a','t'):5,('b','t'):6}
        residual={(u,v):capacities.get((u,v),0) for u in vertices for v in vertices};total=0
        while True:
            parent={'s':None};queue=deque(['s'])
            while queue and 't' not in parent:
                u=queue.popleft()
                for v in vertices:
                    if v not in parent and residual[u,v]>0:parent[v]=u;queue.append(v)
            if 't' not in parent:break
            path=[];v='t'
            while parent[v] is not None:path.append((parent[v],v));v=parent[v]
            delta=min(residual[e] for e in path);total+=delta
            for u,v in path:residual[u,v]-=delta;residual[v,u]+=delta
        cuts=[]
        for choices in itertools.product((False,True),repeat=2):
            left={'s'}|{v for v,b in zip('ab',choices) if b};cuts.append(sum(c for (u,v),c in capacities.items() if u in left and v not in left))
        self.assertEqual(total,11);self.assertEqual(total,min(cuts))
        flow={edge:capacity-residual[edge] for edge,capacity in capacities.items()}
        for v in 'ab':self.assertEqual(sum(f for (a,b),f in flow.items() if b==v),sum(f for (a,b),f in flow.items() if a==v))
    def test_reductions(self):
        def sat_clique(clauses):
            occurrences=[(i,literal) for i,c in enumerate(clauses) for literal in c]
            compatible=lambda a,b:a[0]!=b[0] and a[1]!=-b[1]
            clique=any(all(compatible(a,b) for a,b in itertools.combinations(chosen,2)) for chosen in itertools.combinations(occurrences,len(clauses)))
            variables=max(abs(v) for c in clauses for v in c)
            sat=any(all(any(bits[abs(v)-1]==(v>0) for v in c) for c in clauses) for bits in itertools.product((False,True),repeat=variables))
            self.assertEqual(sat,clique)
            if clique:
                chosen=next(ss for ss in itertools.combinations(range(len(occurrences)),len(clauses)) if all(compatible(occurrences[a],occurrences[b]) for a,b in itertools.combinations(ss,2)))
                cover=set(range(len(occurrences)))-set(chosen)
                for a,b in itertools.combinations(range(len(occurrences)),2):
                    if not compatible(occurrences[a],occurrences[b]):self.assertTrue(a in cover or b in cover)
            return sat
        self.assertTrue(sat_clique([[1,-2,3],[-1,2,-3]]));self.assertFalse(sat_clique([[1,1,1],[-1,-1,-1]]))
    def test_parallel(self):
        source=[6,-3,11,2,-8,5,17,1];level=source[:];work=depth=0;dependencies={};ids=list(range(8));next_id=8
        while len(level)>1:
            work+=len(level)//2;depth+=1;new=[];new_ids=[]
            for i in range(0,len(level),2):
                new.append(level[i]+level[i+1]);dependencies[next_id]={v for v in ids[i:i+2] if v>=8};new_ids.append(next_id);next_id+=1
            level,ids=new,new_ids
        self.assertEqual((level,work,depth),([31],7,3))
        for processors in range(1,6):
            done=set();time=0
            while len(done)<len(dependencies):
                ready=[j for j,needs in dependencies.items() if j not in done and needs<=done];self.assertTrue(ready);done.update(ready[:processors]);time+=1
            self.assertLessEqual(max(work/processors,depth),time);self.assertLessEqual(time,work/processors+depth)
            if processors==2:self.assertEqual(time,4)
        a=source[:];ops=levels=0;n=len(a)
        for stride in (2,4,8):
            for right in range(stride-1,n,stride):a[right]+=a[right-stride//2];ops+=1
            levels+=1
        a[-1]=0
        for stride in (8,4,2):
            for right in range(stride-1,n,stride):
                left=right-stride//2;old=a[left];a[left]=a[right];a[right]+=old;ops+=1
            levels+=1
        self.assertEqual(a,[sum(source[:i]) for i in range(n)]);self.assertEqual((ops,levels),(14,6))

if __name__=='__main__':unittest.main()
