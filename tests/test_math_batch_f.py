"""Batch F checks using only the Python standard library.

Small matrices use absolute 1e-11 reconstruction tolerance (entries < 25).
Central differences use h=1e-3 and 2e-5 tolerance to allow truncation/roundoff.
Simpson quadrature uses 8000 panels; Gaussian tails are truncated at 10
standard deviations (probability < 2e-23), with 1e-8 integral tolerance.
Grid optimization bounds are fixture checks, not general optimality proofs.
All grids/seeds are deterministic. No runtime engine or dependency is added.
"""
import itertools
import json
import math
from pathlib import Path
import random
import unittest

ROOT = Path(__file__).resolve().parents[1]
IDS = {'matrix-decompositions', 'singular-value-decomposition', 'hessian',
       'convexity', 'maximum-likelihood', 'bayesian-estimation',
       'entropy-mutual-information'}


def transpose(a):
    return [list(row) for row in zip(*a)]


def matmul(a, b):
    return [[sum(x*y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def subtract(a, b):
    return [[x-y for x, y in zip(ar, br)] for ar, br in zip(a, b)]


def identity(n):
    return [[float(i == j) for j in range(n)] for i in range(n)]


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def lu(a, pivot=True):
    """Doolittle elimination with row swaps, not prescribed example factors."""
    u = [list(map(float, row)) for row in a]
    n = len(a)
    p, l = identity(n), identity(n)
    for k in range(n):
        q = max(range(k, n), key=lambda i: abs(u[i][k])) if pivot else k
        if abs(u[q][k]) < 1e-14:
            raise ValueError('zero pivot')
        u[k], u[q] = u[q], u[k]
        p[k], p[q] = p[q], p[k]
        l[k][:k], l[q][:k] = l[q][:k], l[k][:k]
        for i in range(k+1, n):
            l[i][k] = u[i][k]/u[k][k]
            for j in range(k, n):
                u[i][j] -= l[i][k]*u[k][j]
    return p, l, u


def triangular(a, b, lower):
    n = len(a)
    x = [0.0]*n
    for i in (range(n) if lower else reversed(range(n))):
        known = range(i) if lower else range(i+1, n)
        x[i] = (b[i]-sum(a[i][j]*x[j] for j in known))/a[i][i]
    return x


def cholesky(a):
    n = len(a)
    if any(abs(a[i][j]-a[j][i]) > 1e-14 for i in range(n) for j in range(n)):
        raise ValueError('not symmetric')
    l = [[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            residual = a[i][j]-sum(l[i][k]*l[j][k] for k in range(j))
            if i == j:
                if residual <= 0:
                    raise ValueError('not positive definite')
                l[i][j] = math.sqrt(residual)
            else:
                l[i][j] = residual/l[j][j]
    return l


def qr(a):
    """Modified Gram-Schmidt, enough for well-conditioned small fixtures."""
    columns = []
    n = len(a[0])
    r = [[0.0]*n for _ in range(n)]
    for j, column in enumerate(transpose(a)):
        v = list(column)
        for i, q in enumerate(columns):
            r[i][j] = dot(q, v)
            v = [x-r[i][j]*y for x, y in zip(v, q)]
        r[j][j] = math.sqrt(dot(v, v))
        if r[j][j] < 1e-14:
            raise ValueError('dependent columns')
        columns.append([x/r[j][j] for x in v])
    return transpose(columns), r


def eigenvalues2(a):
    """Characteristic-polynomial roots, independent of supplied factors."""
    trace = a[0][0]+a[1][1]
    determinant = a[0][0]*a[1][1]-a[0][1]*a[1][0]
    disc = math.sqrt(max(0, trace*trace-4*determinant))
    return ((trace+disc)/2, (trace-disc)/2)


def spectral2(a):
    return math.sqrt(max(0, eigenvalues2(matmul(transpose(a), a))[0]))


def simpson(f, a, b, n=8000):
    h = (b-a)/n
    return h/3*(f(a)+f(b)+sum((4 if i % 2 else 2)*f(a+i*h) for i in range(1, n)))


def maximize(f, a, b):
    """Golden-section search, including endpoints for boundary maxima."""
    left, right = a, b
    ratio = (math.sqrt(5)-1)/2
    c, d = b-ratio*(b-a), a+ratio*(b-a)
    fc, fd = f(c), f(d)
    for _ in range(100):
        if fc > fd:
            b, d, fd = d, c, fc
            c = b-ratio*(b-a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a+ratio*(b-a)
            fd = f(d)
    return max((left, right, (a+b)/2), key=f)


def hessian(f, x, h=1e-3):
    def shifted(i, si, j=None, sj=0):
        y = list(x)
        y[i] += si*h
        if j is not None:
            y[j] += sj*h
        return f(*y)
    return [[(shifted(i, 1)-2*f(*x)+shifted(i, -1))/h**2 if i == j else
             (shifted(i, 1, j, 1)-shifted(i, 1, j, -1)
              -shifted(i, -1, j, 1)+shifted(i, -1, j, -1))/(4*h*h)
             for j in range(len(x))] for i in range(len(x))]


def soft(y, lam):
    return math.copysign(max(abs(y)-lam, 0), y)


def entropy(p):
    return -sum(x*math.log2(x) for x in p if x)


def kl(p, q):
    if any(x > 0 and y == 0 for x, y in zip(p, q)):
        return math.inf
    return sum(x*math.log2(x/y) for x, y in zip(p, q) if x)


class BatchFMathTests(unittest.TestCase):
    def assertMatrixClose(self, a, b, tol=1e-11):
        self.assertEqual(len(a), len(b))
        for ar, br in zip(a, b):
            self.assertEqual(len(ar), len(br))
            for x, y in zip(ar, br):
                self.assertAlmostEqual(x, y, delta=tol)

    def test_decompositions(self):
        for a in ([[0, 2], [1, 3]], [[0, 2, 1], [1, 0, 3], [4, 5, 6]]):
            p, l, u = lu(a)
            self.assertMatrixClose(matmul(p, a), matmul(l, u))
            self.assertMatrixClose(matmul(p, transpose(p)), identity(len(a)))
            self.assertTrue(all(abs(u[i][j]) < 1e-11 for i in range(len(a)) for j in range(i)))
            self.assertTrue(all(l[i][i] == 1 for i in range(len(a))))
        with self.assertRaises(ValueError):
            lu([[0, 2], [1, 3]], pivot=False)
        with self.assertRaises(ValueError):
            lu([[1, 2], [2, 4]])
        a, b = [[0, 2], [1, 3]], [4, 7]
        p, l, u = lu(a)
        pb = [row[0] for row in matmul(p, [[v] for v in b])]
        x = triangular(u, triangular(l, pb, True), False)
        self.assertMatrixClose([[v] for v in x], [[1], [2]])
        self.assertMatrixClose(matmul(a, [[v] for v in x]), [[v] for v in b])
        for a in ([[4, 2], [2, 3]], [[4, 2, 0], [2, 5, 1], [0, 1, 3]]):
            l = cholesky(a)
            self.assertMatrixClose(matmul(l, transpose(l)), a)
            self.assertTrue(all(l[i][i] > 0 for i in range(len(a))))
        for a in ([[1, 2], [2, 1]], [[1, 1], [1, 1]], [[1, 2], [0, 1]]):
            with self.assertRaises(ValueError):
                cholesky(a)
        self.assertMatrixClose(cholesky([[4, 2], [2, 3]]), [[2, 0], [1, math.sqrt(2)]])
        for a, b in (([[1, 1], [1, -1], [0, 1]], [2, 0, 1]),
                     ([[1, 0], [1, 1], [1, 2]], [1, 2, 2])):
            q, r = qr(a)
            self.assertMatrixClose(matmul(q, r), a)
            self.assertMatrixClose(matmul(transpose(q), q), identity(2))
            rhs = [dot(col, b) for col in transpose(q)]
            x = triangular(r, rhs, False)
            residual = [dot(row, x)-v for row, v in zip(a, b)]
            self.assertTrue(all(abs(dot(col, residual)) < 1e-11 for col in transpose(a)))
            if b == [2, 0, 1]:
                self.assertMatrixClose([[v] for v in x], [[1], [1]])
        with self.assertRaises(ValueError):
            qr([[1, 2], [2, 4]])
        a = [[2, 1], [1, 2]]
        q = [[1/math.sqrt(2), 1/math.sqrt(2)], [1/math.sqrt(2), -1/math.sqrt(2)]]
        self.assertMatrixClose(matmul(matmul(q, [[3, 0], [0, 1]]), transpose(q)), a)
        self.assertEqual(eigenvalues2(a), (3, 1))

    def test_svd_spectrum_and_approximation(self):
        a = [[9/5, 12/5], [-4/5, 3/5]]
        v = [[3/5, -4/5], [4/5, 3/5]]
        sigma = [[3, 0], [0, 1]]
        self.assertMatrixClose(matmul(sigma, transpose(v)), a)
        self.assertMatrixClose(matmul(transpose(v), v), identity(2))
        eig = eigenvalues2(matmul(transpose(a), a))
        self.assertAlmostEqual(eig[0], 9, delta=1e-12)
        self.assertAlmostEqual(eig[1], 1, delta=1e-12)
        self.assertAlmostEqual(sum(x*x for row in a for x in row), 10, delta=1e-12)
        # Operator norm independently sampled on the unit circle, then compare
        # with characteristic roots. Grid includes the leading right vector.
        directions = [[math.cos(i*math.pi/2000), math.sin(i*math.pi/2000)] for i in range(4000)]
        directions.append([3/5, 4/5])
        sampled = max(math.sqrt(sum(dot(row, z)**2 for row in a)) for z in directions)
        self.assertAlmostEqual(sampled, math.sqrt(eig[0]), delta=1e-11)
        self.assertAlmostEqual(math.sqrt(eig[0]/eig[1]), 3, delta=1e-12)
        a1 = [[9/5, 12/5], [0, 0]]
        optimum = spectral2(subtract(a, a1))
        self.assertAlmostEqual(optimum, 1, delta=1e-12)
        # Enumerate outer products: every candidate has rank ≤1. The grid
        # includes the proposed truncation; none can beat its spectral error.
        best = math.inf
        for u in itertools.product(range(-2, 3), repeat=2):
            for w in itertools.product(range(-15, 16), repeat=2):
                candidate = [[ui*wi/5 for wi in w] for ui in u]
                error = spectral2(subtract(a, candidate))
                self.assertGreaterEqual(error, optimum-1e-11)
                best = min(best, error)
        self.assertAlmostEqual(best, optimum, delta=1e-11)
        # Equal singular values: two distinct optimal approximants.
        for b in ([[2, 0], [0, 0]], [[0, 0], [0, 2]]):
            self.assertEqual(spectral2(subtract([[2, 0], [0, 2]], b)), 2)
        nonnormal = [[0, 2], [0, 0]]
        self.assertEqual(eigenvalues2(nonnormal), (0, 0))
        self.assertEqual(eigenvalues2(matmul(transpose(nonnormal), nonnormal)), (4, 0))
        # Full-space conditioning detects lost directions despite κ_eff=1.
        for eps in (1e-2, 1e-4, 1e-6):
            b = [[3, 0], [0, eps]]
            self.assertAlmostEqual(spectral2(b)*spectral2([[1/3, 0], [0, 1/eps]]), 3/eps)

    def test_pseudoinverse(self):
        fixtures = [([[1, 2], [2, 4]], [[1/25, 2/25], [2/25, 4/25]]),
                    ([[1, 2, 0], [2, 4, 0]], [[1/25, 2/25], [2/25, 4/25], [0, 0]]),
                    ([[0, 0], [0, 0]], [[0, 0], [0, 0]])]
        for a, plus in fixtures:
            aa, pa = matmul(a, plus), matmul(plus, a)
            self.assertMatrixClose(matmul(aa, a), a)
            self.assertMatrixClose(matmul(pa, plus), plus)
            self.assertMatrixClose(transpose(aa), aa)
            self.assertMatrixClose(transpose(pa), pa)
        a, plus = fixtures[0]
        for b in ([3, 6], [3, 0]):  # consistent and inconsistent
            x = [dot(row, b) for row in plus]
            residual = [dot(row, x)-bi for row, bi in zip(a, b)]
            self.assertTrue(all(abs(dot(col, residual)) < 1e-11 for col in transpose(a)))
            if b == [3, 6]:
                self.assertMatrixClose([[v] for v in x], [[3/5], [6/5]])
            # Null shifts preserve residual but cannot reduce norm.
            for t in (-3, -.1, 0, .1, 3):
                shifted = [x[0]+2*t, x[1]-t]
                self.assertGreaterEqual(dot(shifted, shifted), dot(x, x)-1e-11)
                self.assertMatrixClose([[dot(row, shifted)] for row in a], [[dot(row, x)] for row in a])

    def test_hessian(self):
        f = lambda x, y: 2*x*x+x*y+3*y*y-5*x-7*y
        for point in ((1, 1), (0, 2), (-1, -.5)):
            self.assertMatrixClose(hessian(f, point), [[4, 1], [1, 6]], tol=2e-5)
        self.assertAlmostEqual(f(1, 1), -6)
        for u, v in ((.1, .2), (-1, 2), (3, -2)):
            self.assertAlmostEqual(f(1+u, 1+v)-f(1, 1), 2*u*u+u*v+3*v*v)
            self.assertGreater(f(1+u, 1+v), f(1, 1))
        # Nonquadratic checks also exercise second-order remainder scaling.
        g = lambda x, y: math.exp(x)+x*y+y**4
        self.assertMatrixClose(hessian(g, (.3, .7)), [[math.exp(.3), 1], [1, 12*.7**2]], tol=2e-5)
        x, y = .3, .7
        grad = [math.exp(x)+y, x+4*y**3]
        h = [[math.exp(x), 1], [1, 12*y*y]]
        errors = []
        for scale in (.01, .005, .0025):
            d = [scale, -2*scale]
            model = g(x, y)+dot(grad, d)+.5*dot(d, [dot(row, d) for row in h])
            errors.append(abs(g(x+d[0], y+d[1])-model)/dot(d, d))
        self.assertTrue(errors[2] < errors[1] < errors[0])
        for sign in (1, -1):
            fun = lambda x, y: sign*(x*x+2*y*y)
            ev = eigenvalues2(hessian(fun, (0, 0)))
            self.assertTrue(all(sign*e > 0 for e in ev))
            self.assertTrue(all(sign*(fun(*p)-fun(0, 0)) > 0 for p in ((.1, 0), (0, -.1))))
        saddle = lambda x, y: x*x-y*y
        ev = eigenvalues2(hessian(saddle, (0, 0)))
        self.assertTrue(ev[0] > 0 > ev[1])
        self.assertGreater(saddle(.1, 0), 0)
        self.assertLess(saddle(0, .1), 0)
        for power, sign in ((4, 1), (4, -1), (3, 1)):
            fun = lambda x, y: sign*x**power
            self.assertMatrixClose(hessian(fun, (0, 0)), [[0, 0], [0, 0]], tol=2e-5)
            self.assertEqual(math.copysign(1, fun(.1, 0)), sign)
            self.assertEqual(math.copysign(1, fun(-.1, 0)), sign if power == 4 else -sign)
        # Nonsymmetric A: antisymmetric part cancels in xᵀAx.
        a = [[2, 3], [-1, 4]]
        fun = lambda x, y: .5*dot([x, y], [dot(row, [x, y]) for row in a])
        self.assertMatrixClose(hessian(fun, (.2, -.4)), [[2, 1], [1, 4]], tol=2e-5)

    def test_convexity_and_soft_threshold(self):
        rng = random.Random(20261205)
        functions = [lambda x: abs(x[0])+abs(x[1]), lambda x: math.hypot(*x),
                     lambda x: (x[0]+2*x[1]-1)**2+(3*x[0]-x[1]+2)**2]
        for _ in range(200):
            x = [rng.uniform(-3, 3) for _ in range(2)]
            y = [rng.uniform(-3, 3) for _ in range(2)]
            theta = rng.random()
            z = [theta*a+(1-theta)*b for a, b in zip(x, y)]
            for fun in functions:
                self.assertLessEqual(fun(z), theta*fun(x)+(1-theta)*fun(y)+1e-12)
            # Supporting hyperplane and PSD curvature of squared affine loss.
            f = functions[-1]
            residual = [x[0]+2*x[1]-1, 3*x[0]-x[1]+2]
            grad = [2*residual[0]+6*residual[1], 4*residual[0]-2*residual[1]]
            self.assertGreaterEqual(f(y), f(x)+dot(grad, [b-a for a, b in zip(x, y)])-1e-11)
            direction = [rng.uniform(-2, 2) for _ in range(2)]
            curvature = dot(direction, [20*direction[0]-2*direction[1], -2*direction[0]+10*direction[1]])
            self.assertGreaterEqual(curvature, 0)
        for y, lam in ((-3, 1), (.4, 1), (1, 1), (-1, 1), (3, 0), (0, 0), (3, 1)):
            objective = lambda x: .5*(x-y)**2+lam*abs(x)
            x = soft(y, lam)
            grid = [i/1000 for i in range(-5000, 5001)]
            self.assertLessEqual(objective(x), min(map(objective, grid))+1e-12)
            if x:
                self.assertAlmostEqual(x-y+lam*math.copysign(1, x), 0)
            else:
                self.assertLessEqual(abs(y), lam)
        self.assertAlmostEqual(.5*(soft(-3, 1)+3)**2+abs(soft(-3, 1)), 2.5)
        product = lambda t: t*t*(t-2)**2
        self.assertGreater(product(1), .5*(product(.9)+product(1.1)))
        # Strict convexity does not imply attainment: exp decreases toward 0.
        self.assertTrue(math.exp(-20) < math.exp(-10) < math.exp(0))

    def test_jensen(self):
        for xs, ps in (([-1, 3], [.25, .75]), ([0, 0], [.5, .5]), ([-2, 1, 4], [.2, .3, .5])):
            mean = dot(xs, ps)
            for f in (lambda x: x*x, abs, math.exp):
                self.assertLessEqual(f(mean), dot([f(x) for x in xs], ps)+1e-12)
            variance = dot([(x-mean)**2 for x in xs], ps)
            self.assertAlmostEqual(dot([x*x for x in xs], ps)-mean*mean, variance)
            if xs == [-1, 3]:
                self.assertAlmostEqual(mean*mean, 4)
                self.assertAlmostEqual(dot([x*x for x in xs], ps), 7)

    def test_mle_closed_forms(self):
        for xs in ((1, 0, 1, 1), (0, 0), (1, 1)):
            # Product likelihood handles boundary p=0,1 without log(0).
            likelihood = lambda p: math.prod(p if x else 1-p for x in xs)
            self.assertAlmostEqual(maximize(likelihood, 0, 1), sum(xs)/len(xs), delta=2e-7)
        xs = (1, 2, 3)
        log_exp = lambda rate: len(xs)*math.log(rate)-rate*sum(xs)
        rate = maximize(log_exp, .001, 5)
        self.assertAlmostEqual(rate, 1/(sum(xs)/len(xs)), delta=2e-7)
        self.assertGreater(log_exp(rate), log_exp(rate+.2))
        def log_gauss(mu, var):
            return -len(xs)/2*math.log(2*math.pi*var)-sum((x-mu)**2 for x in xs)/(2*var)
        mu = maximize(lambda m: log_gauss(m, 1), -3, 6)
        var = maximize(lambda v: log_gauss(mu, v), .01, 5)
        self.assertAlmostEqual(mu, 2, delta=2e-7)
        self.assertAlmostEqual(var, 2/3, delta=2e-7)
        # Direct likelihood monotonicity exposes non-attained boundary cases.
        self.assertTrue(4*math.log(100) > 4*math.log(10))  # all-zero exponential data
        self.assertGreater(-3/2*math.log(.001), -3/2*math.log(.01))  # zero Gaussian residual
        # Invariance for a noninjective g: profile over ±sqrt(eta).
        loglike = lambda t: -(t+2)**2
        profile = lambda eta: max(loglike(math.sqrt(eta)), loglike(-math.sqrt(eta)))
        self.assertAlmostEqual(maximize(profile, 0, 10), maximize(loglike, -5, 5)**2, delta=2e-6)

    def test_mle_bias_and_information(self):
        # Enumerate i.i.d. samples of a two-point law. The residual-sum identity
        # is distribution-free; no Monte Carlo assertion about Gaussian bias.
        for n in (1, 2, 3, 5):
            samples = list(itertools.product((-1, 1), repeat=n))
            average = sum(sum((x-sum(xs)/n)**2 for x in xs)/n for xs in samples)/len(samples)
            self.assertAlmostEqual(average, (n-1)/n, delta=1e-12)
        n, p = 4, .5
        rows = []
        h = 1e-5
        for xs in itertools.product((0, 1), repeat=n):
            s = sum(xs)
            mass = p**s*(1-p)**(n-s)
            loglike = lambda t: s*math.log(t)+(n-s)*math.log1p(-t)
            score = (loglike(p+h)-loglike(p-h))/(2*h)
            curvature = -(loglike(p+h)-2*loglike(p)+loglike(p-h))/h**2
            rows.append((mass, score, curvature, s/n))
        info = sum(m*s*s for m, s, _, _ in rows)
        self.assertAlmostEqual(sum(m*s for m, s, _, _ in rows), 0, delta=1e-8)
        self.assertAlmostEqual(info, n/(p*(1-p)), delta=1e-7)
        self.assertAlmostEqual(sum(m*c for m, _, c, _ in rows), info, delta=2e-5)
        variance = sum(m*(x-p)**2 for m, _, _, x in rows)
        self.assertAlmostEqual(variance, 1/info, delta=1e-9)
        self.assertAlmostEqual(variance, 1/16, delta=1e-12)
        # Exponential one-observation score information by quadrature.
        rate = .5
        info_quad = simpson(lambda x: (1/rate-x)**2*rate*math.exp(-rate*x), 0, 160)
        self.assertAlmostEqual(info_quad, 1/rate**2, delta=1e-8)

    def test_bayes_beta_and_decisions(self):
        alpha, beta, n, s = 2, 3, 4, 3
        raw = lambda p: p**(alpha-1)*(1-p)**(beta-1)*p**s*(1-p)**(n-s)
        normalizer = simpson(raw, 0, 1)
        a, b = alpha+s, beta+n-s
        beta_integral = math.factorial(a-1)*math.factorial(b-1)/math.factorial(a+b-1)
        self.assertAlmostEqual(normalizer, beta_integral, delta=1e-13)
        for p in (.1, .3, .6, .9):
            normalized_beta = p**(a-1)*(1-p)**(b-1)/beta_integral
            self.assertAlmostEqual(raw(p)/normalizer, normalized_beta, delta=1e-10)
        mean = simpson(lambda p: p*raw(p), 0, 1)/normalizer
        self.assertAlmostEqual(mean, 5/9, delta=1e-11)
        self.assertAlmostEqual(maximize(raw, 0, 1), 4/7, delta=2e-7)
        self.assertAlmostEqual(simpson(lambda p: p*p, 0, 1)/simpson(lambda p: p, 0, 1), 2/3)
        self.assertEqual(maximize(lambda p: p, 0, 1), 1)
        points, probs = [0, 1, 10], [.4, .35, .25]
        squared = lambda a: sum(p*(a-t)**2 for t, p in zip(points, probs))
        absolute = lambda a: sum(p*abs(a-t) for t, p in zip(points, probs))
        zero_one = lambda a: sum(p*(a != t) for t, p in zip(points, probs))
        mean = dot(points, probs)
        self.assertAlmostEqual(maximize(lambda a: -squared(a), -1, 11), mean, delta=2e-7)
        self.assertAlmostEqual(mean, 2.85)
        self.assertEqual(min(points, key=absolute), 1)
        self.assertEqual(min(points, key=zero_one), 0)
        # Absolute-risk optimum also beats all off-support grid candidates.
        self.assertLessEqual(absolute(1), min(absolute(i/100) for i in range(-100, 1101)))

    def test_bayes_gaussian_and_map(self):
        m0, tau2, y, noise2 = 1, 4, 3, 1
        raw = lambda t: math.exp(-(t-m0)**2/(2*tau2)-(y-t)**2/(2*noise2))
        # Wide [-12,18] interval is >15 posterior standard deviations.
        z = simpson(raw, -12, 18)
        mean = simpson(lambda t: t*raw(t), -12, 18)/z
        variance = simpson(lambda t: (t-mean)**2*raw(t), -12, 18)/z
        precision = 1/tau2+1/noise2
        self.assertAlmostEqual(mean, (m0/tau2+y/noise2)/precision, delta=1e-10)
        self.assertAlmostEqual(mean, 13/5, delta=1e-10)
        self.assertAlmostEqual(variance, 4/5, delta=1e-10)
        # MAP via posterior optimization, independent of ridge normal equation.
        logpost = lambda t: -(5-2*t)**2/2-t*t/8
        optimum = maximize(logpost, -10, 10)
        ridge = 10/(4+1/4)
        self.assertAlmostEqual(optimum, ridge, delta=2e-7)
        self.assertAlmostEqual(ridge, 40/17)
        # Two-coordinate ridge with a non-diagonal Gram matrix.
        a, y = [[1, 2], [2, 0], [0, 1]], [2, 1, 3]
        gram = matmul(transpose(a), a)
        system = [[gram[i][j]+(1/4 if i == j else 0) for j in range(2)] for i in range(2)]
        rhs = [dot(col, y) for col in transpose(a)]
        determinant = system[0][0]*system[1][1]-system[0][1]*system[1][0]
        theta = [(rhs[0]*system[1][1]-rhs[1]*system[0][1])/determinant,
                 (rhs[1]*system[0][0]-rhs[0]*system[1][0])/determinant]
        objective = lambda x: .5*sum((dot(row, x)-v)**2 for row, v in zip(a, y))+dot(x, x)/8
        for i in range(2):
            lo, hi = theta.copy(), theta.copy()
            lo[i] -= 1e-5
            hi[i] += 1e-5
            self.assertAlmostEqual((objective(hi)-objective(lo))/(2e-5), 0, delta=1e-8)
        self.assertLessEqual(objective(theta), min(objective([i/20, j/20]) for i in range(-20, 61) for j in range(-20, 61))+1e-11)
        laplace_logpost = lambda t: -.5*(3-t)**2-abs(t)
        self.assertAlmostEqual(maximize(laplace_logpost, -5, 5), soft(3, 1), delta=2e-7)

    def test_information_discrete(self):
        tables = [[[3/8, 1/8], [1/8, 3/8]], [[.25, .25], [.25, .25]],
                  [[.5, 0], [0, .5]], [[1, 0], [0, 0]], [[.1, .2], [.3, .4]]]
        for table in tables:
            px = [sum(row) for row in table]
            py = [sum(col) for col in transpose(table)]
            joint = [x for row in table for x in row]
            hxy = entropy(joint)
            conditional = sum(p*entropy([v/p for v in row]) for p, row in zip(px, table) if p)
            self.assertAlmostEqual(hxy, entropy(px)+conditional, delta=1e-12)
            # Mutual information via KL, compare to entropy difference.
            product = [x*y for x in px for y in py]
            info = kl(joint, product)
            self.assertGreaterEqual(info, -1e-12)
            self.assertAlmostEqual(info, entropy(py)-conditional, delta=1e-12)
            independent = all(abs(x-y) < 1e-12 for x, y in zip(joint, product))
            self.assertEqual(abs(info) < 1e-12, independent)
            for p in (px, py, joint):
                self.assertGreaterEqual(entropy(p), 0)
                self.assertLessEqual(entropy(p), math.log2(len(p))+1e-12)
            if table == tables[0]:
                self.assertAlmostEqual(conditional, .8112781244591328)
                self.assertAlmostEqual(hxy, 1.811278124459133)
                self.assertAlmostEqual(info, .1887218755408672)
        for n in (1, 2, 5):
            self.assertAlmostEqual(entropy([1/n]*n), math.log2(n))
            self.assertEqual(entropy([1]+[0]*(n-1)), 0)
        self.assertAlmostEqual(kl([.75, .25], [.5, .5]), .1887218755408672)
        self.assertEqual(kl([.5, .5], [.5, .5]), 0)
        self.assertTrue(math.isinf(kl([1, 0], [0, 1])))
        # Zero covariance, positive mutual information for Y=X².
        xs, ps = [-1, 0, 1], [1/3]*3
        ys = [x*x for x in xs]
        self.assertAlmostEqual(dot([x*y for x, y in zip(xs, ys)], ps)-dot(xs, ps)*dot(ys, ps), 0)
        self.assertGreater(entropy([1/3, 2/3]), 0)
        table = [[0, 1/3], [1/3, 0], [0, 1/3]]
        product = [x*y for x in ps for y in (1/3, 2/3)]
        self.assertAlmostEqual(kl([v for row in table for v in row], product), entropy([1/3, 2/3]))

    def test_gaussian_entropy(self):
        results = {}
        for mean, sd in ((0, .1), (0, 1), (3, 2)):
            def density(x):
                return math.exp(-.5*((x-mean)/sd)**2)/(sd*math.sqrt(2*math.pi))
            a, b = mean-10*sd, mean+10*sd
            integral = simpson(lambda x: -density(x)*math.log2(density(x)), a, b)
            self.assertAlmostEqual(simpson(density, a, b), 1, delta=1e-10)
            self.assertAlmostEqual(integral, .5*math.log2(2*math.pi*math.e*sd*sd), delta=1e-8)
            results[sd] = integral
        self.assertLess(results[.1], 0)
        self.assertAlmostEqual(results[.1], -1.274832509, delta=1e-8)
        self.assertAlmostEqual(results[1]-results[.1], math.log2(10), delta=1e-8)

    def test_batch_f_catalog_contract(self):
        data = json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))
        concepts = {c['id']: c for c in data['concepts']}
        for slug in IDS:
            c = concepts[slug]
            self.assertEqual(c['publication_status'], 'draft')
            self.assertEqual(c['verification_status'], 'cross_checked')
            self.assertEqual(c['url'], f'/math/{slug}/')
            self.assertIsNone(c['demo'])
            self.assertIsNone(c['engine'])
            self.assertTrue(3 <= len(c['derivation']) <= 5)
            self.assertTrue(c['references'])
            self.assertTrue(c['relationships'])
            names = [w.strip('.,') for w in c['verification'].split() if w.startswith('test_')]
            self.assertTrue(names)
            for name in names:
                self.assertTrue(callable(getattr(self, name, None)), name)
            for relation in c['relationships']:
                self.assertNotEqual(concepts[relation['target']]['publication_status'], 'planned')


if __name__ == '__main__':
    unittest.main()
