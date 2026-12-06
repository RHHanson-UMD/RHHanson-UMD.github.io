"""Exact linear algebra and independent matrix identity fixtures."""
from fractions import Fraction as F
import json,math,random,unittest
from pathlib import Path
from test_math_batch_h import solve,matmul,transpose,dot,simpson
ROOT=Path(__file__).resolve().parents[1]
def rref(matrix):
    a=[[F(v) for v in row] for row in matrix];r=0
    for c in range(len(a[0])):
        pivot=next((i for i in range(r,len(a)) if a[i][c]),None)
        if pivot is None:continue
        a[r],a[pivot]=a[pivot],a[r];value=a[r][c];a[r]=[v/value for v in a[r]]
        for i in range(len(a)):
            if i!=r:
                multiple=a[i][c];a[i]=[x-multiple*y for x,y in zip(a[i],a[r])]
        r+=1
        if r==len(a):break
    return a
def inverse(a):return transpose([solve(a,[F(int(i==j)) for i in range(len(a))]) for j in range(len(a))])
EXAMPLES={'gaussian-elimination-rref': 'The augmented matrix [[1,2,−1,3],[2,4,−2,6],[0,1,3,4]] reduces to [[1,0,−7,−5],[0,1,3,4],[0,0,0,0]]. Thus (x,y,z)=(−5+7t,4−3t,t), with rank 2 and one free parameter.', 'elementary-matrices-lu': 'A=[[3,2,1],[6,5,4],[3,1,5]] has L=[[1,0,0],[2,1,0],[1,−1,1]] and U=[[3,2,1],[0,1,2],[0,0,6]]. For b=(2,8,16), the solution is (1,−2,3). For B=[[0,2],[3,1]], swapping rows gives PB=[[3,1],[0,2]], demonstrating why P may be needed.', 'cramers-rule-adjugate': 'For A=[[4,−1],[2,3]], det A=14 and A⁻¹=(1/14)[[3,1],[−2,4]]. With b=(9,7), replacement determinants are 34 and 10, giving x=(17/7,5/7). The map scales planar area by 14.', 'vector-spaces-subspaces': 'W={(a,b,c):2a−b+c=0} has basis (1,2,0),(0,1,1), so dimension 2. Polynomials of degree at most 2 satisfying p(1)=0 form a subspace spanned by x−1,x²−1. The affine plane 2a−b+c=1 is not a subspace because it excludes zero.', 'linear-independence': 'u=(1,2,−1), v=(2,−1,3), w=(3,1,2) are dependent because w=u+v. The first two are independent. The functions 1,t,t² have constant Wronskian 2 and are independent.', 'fundamental-subspaces-rank-nullity': 'A=[[1,2,−1],[2,4,−2]] has rank 1. A column-space basis is (1,2), a row-space basis is (1,2,−1), null-space basis is (−2,1,0),(1,0,1), and left-null basis is (−2,1). Their dimensions are 1,1,2,1.', 'linear-transformations-kernel-range': 'T(s,t)=(2s−t,s+3t,4s+t) has matrix [[2,−1],[1,3],[4,1]], zero kernel and a two-dimensional range. Its range plane is −11x−6y+7z=0. Composing with a quarter-turn in the input multiplies this matrix on the right by [[0,−1],[1,0]].', 'change-of-basis': 'For basis B=((1,2),(3,−1)), P=[[1,3],[2,−1]] and v=(7,0) has coordinates (1,2). If A=[[2,1],[0,3]], then A_B=[[22/7,−4/7],[2/7,13/7]], with the same trace 5 and determinant 6.', 'inner-product-spaces': 'For G=[[2,1],[1,3]], u=(1,−2),v=(3,1), the inner product is −5 and squared norms are 10 and 27. On [0,1], f=1+t,g=2−t have integral inner product 13/6 and both squared norms 7/3.', 'gram-schmidt-qr': 'For columns (1,2,2) and (2,0,1), q₁=(1,2,2)/3 and q₂=(14,−8,1)/(3√29). The factor R is [[3,4/3],[0,√29/3]], so QR reproduces the original columns.', 'diagonalization': 'A=[[5,2],[0,1]] has P=[[1,−1/2],[0,1]], D=diag(5,1). Thus A^k=[[5^k,(5^k−1)/2],[0,1]]. The matrix [[2,1],[0,2]] instead has only one eigenvector direction and is not diagonalizable.', 'symmetric-matrices-principal-axes': 'A=[[6,2],[2,3]] has eigenvalues 7,2 and Q with columns (2,1)/√5,(−1,2)/√5. Hence 6x²+4xy+3y²=7u²+2v². The level 14 is an ellipse with semiaxes √2 and √7 in those principal directions.', 'markov-matrices-steady-state': 'P=[[.8,.3],[.2,.7]] has steady state (.6,.4) and second eigenvalue .5. Starting from (1,0), p_n=(.6,.4)+(.5)^n(.4,−.4). By contrast [[0,1],[1,0]] has a steady state but its point-mass iterates alternate.'}
class BatchSTests(unittest.TestCase):
    def close(self,a,b,tol=1e-9):self.assertLessEqual(abs(a-b),tol)
    def matrix_close(self,a,b):
        for r,s in zip(a,b):
            for x,y in zip(r,s):self.close(x,y)
    def test_example_fixtures(self):
        records={r['id']:r for r in json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}
        for slug,text in EXAMPLES.items():self.assertEqual(records[slug]['example'],text)
    def test_rref(self):
        a=[[1,2,-1,3],[2,4,-2,6],[0,1,3,4]];self.assertEqual(rref(a),[[1,0,-7,-5],[0,1,3,4],[0,0,0,0]])
        for t in [F(-3,2),F(0),F(4,3)]:
            x=[-5+7*t,4-3*t,t]
            for row in a:self.assertEqual(dot(row[:3],x),row[3])
    def test_lu(self):
        a=[[3,2,1],[6,5,4],[3,1,5]];l=[[1,0,0],[2,1,0],[1,-1,1]];u=[[3,2,1],[0,1,2],[0,0,6]]
        self.assertEqual(matmul(l,u),a);y=solve(l,[F(2),F(8),F(16)]);self.assertEqual(solve(u,y),[1,-2,3])
        self.assertEqual(matmul([[0,1],[1,0]],[[0,2],[3,1]]),[[3,1],[0,2]])
    def test_adjugate(self):
        a=[[4,-1],[2,3]];adj=[[F(3,14),F(1,14)],[F(-2,14),F(4,14)]];self.assertEqual(matmul(a,adj),[[1,0],[0,1]])
        self.assertEqual([dot(row,[9,7]) for row in adj],[F(17,7),F(5,7)])
    def test_spaces(self):
        u=[1,2,0];v=[0,1,1]
        for a in range(-4,5):
            for b in range(-4,5):
                x=[a*s+b*t for s,t in zip(u,v)];self.assertEqual(2*x[0]-x[1]+x[2],0)
                polynomial=[-a-b,a,b];self.assertEqual(sum(polynomial),0)
        self.assertNotEqual(2*0-0+0,1)
    def test_independence(self):
        u=[1,2,-1];v=[2,-1,3];w=[3,1,2];self.assertEqual([a+b for a,b in zip(u,v)],w)
        self.assertEqual(len([row for row in rref(transpose([u,v])) if any(row)]),2)
        for t in (-2,0,3):
            # Wronskian of 1,t,t^2 is triangular with determinant 2.
            matrix=[[1,t,t*t],[0,1,2*t],[0,0,2]];self.assertEqual(math.prod(matrix[i][i] for i in range(3)),2)
    def test_subspaces(self):
        a=[[1,2,-1],[2,4,-2]];rank=sum(any(row) for row in rref(a));self.assertEqual(rank,1)
        null=[[-2,1,0],[1,0,1]]
        for v in null:self.assertEqual([dot(row,v) for row in a],[0,0])
        self.assertEqual([dot(col,[-2,1]) for col in transpose(a)],[0,0,0]);self.assertEqual(rank+len(null),3);self.assertEqual(rank+1,2)
    def test_maps(self):
        a=[[2,-1],[1,3],[4,1]];rng=random.Random(1907)
        for _ in range(50):
            x=[rng.randint(-5,5),rng.randint(-5,5)];image=[dot(row,x) for row in a];self.assertEqual(dot([-11,-6,7],image),0)
        self.assertEqual(sum(any(row) for row in rref(a)),2)
        rotation=[[0,-1],[1,0]];product=matmul(a,rotation)
        for x in ([1,2],[-3,1]):self.assertEqual([dot(row,x) for row in product],[dot(row,[dot(r,x) for r in rotation]) for row in a])
    def test_basis(self):
        p=[[F(1),F(3)],[F(2),F(-1)]];pi=inverse(p);a=[[2,1],[0,3]]
        self.assertEqual(solve(p,[F(7),F(0)]),[1,2]);self.assertEqual(matmul(matmul(pi,a),p),[[F(22,7),F(-4,7)],[F(2,7),F(13,7)]])
        for v in ([F(2),F(-3)],[F(-1),F(4)]):self.assertEqual([dot(row,[dot(r,v) for r in pi]) for row in p],v)
    def test_inner(self):
        g=[[2,1],[1,3]];inner=lambda u,v:dot(u,[dot(row,v) for row in g]);u=[1,-2];v=[3,1]
        self.assertEqual((inner(u,v),inner(u,u),inner(v,v)),(-5,10,27));self.assertLessEqual(inner(u,v)**2,inner(u,u)*inner(v,v))
        self.close(simpson(lambda t:(1+t)*(2-t),0,1),13/6)
        for f in (lambda t:(1+t)**2,lambda t:(2-t)**2):self.close(simpson(f,0,1),7/3)
    def test_qr(self):
        a=[[1,2],[2,0],[2,1]];columns=transpose(a);q=[];r=[[0.,0.],[0.,0.]]
        for j,col in enumerate(columns):
            v=col[:]
            for i,qi in enumerate(q):r[i][j]=dot(qi,v);v=[x-r[i][j]*y for x,y in zip(v,qi)]
            r[j][j]=math.sqrt(dot(v,v));q.append([x/r[j][j] for x in v])
        qq=transpose(q);self.matrix_close(matmul(transpose(qq),qq),[[1,0],[0,1]]);self.matrix_close(matmul(qq,r),a)
        self.matrix_close(r,[[3,4/3],[0,math.sqrt(29)/3]])
    def test_diagonalization(self):
        a=[[5,2],[0,1]];p=[[1,-.5],[0,1]];pi=[[1,.5],[0,1]];self.matrix_close(matmul(matmul(p,[[5,0],[0,1]]),pi),a)
        power=[[1,0],[0,1]]
        for k in range(7):
            self.matrix_close(power,[[5**k,(5**k-1)/2],[0,1]]);power=matmul(power,a)
        defective=[[0,1],[0,0]];self.assertEqual(sum(any(row) for row in rref(defective)),1)
    def test_principal(self):
        q=[[2/math.sqrt(5),-1/math.sqrt(5)],[1/math.sqrt(5),2/math.sqrt(5)]];a=[[6,2],[2,3]]
        self.matrix_close(matmul(matmul(transpose(q),a),q),[[7,0],[0,2]])
        for t in (.1,.7,1.8):
            u=[math.sqrt(2)*math.cos(t),math.sqrt(7)*math.sin(t)];x=[dot(row,u) for row in q];self.close(dot(x,[dot(row,x) for row in a]),14)
    def test_markov(self):
        p=[[.8,.3],[.2,.7]];pi=[.6,.4];self.matrix_close(matmul(p,[[.6],[.4]]),[[.6],[.4]])
        x=[1.,0.]
        for n in range(30):
            for a,b in zip(x,[.6+.4*.5**n,.4-.4*.5**n]):self.close(a,b)
            x=[dot(row,x) for row in p]
        self.close(x[0],pi[0],1e-8)
if __name__=='__main__':unittest.main()
