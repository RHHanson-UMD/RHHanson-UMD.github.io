"""Independent batch G fixtures, standard library only.

Exact Fraction tables/elimination and enumeration are preferred. Small complex
transform/reconstruction errors use 1e-9 absolute tolerance. Quadrature limits
and stochastic tolerances are local to each test. Seeds are fixed; simulations
check fixtures, not limit theorems. Finite-horizon event/sequence checks are
paired with the analytic arguments in the catalog, never called proofs.
"""
from collections import Counter
from decimal import Decimal, localcontext
from fractions import Fraction as F
import cmath
import itertools
import json
import math
from pathlib import Path
import random
import unittest

ROOT = Path(__file__).resolve().parents[1]
IDS = ('probability-axioms', 'independence', 'probability-distributions',
       'conditional-expectation', 'multivariate-gaussian', 'convergence-of-random-variables',
       'laws-of-large-numbers-clt', 'markov-chains', 'sequences-limits', 'span-basis-rank',
       'taylor-series', 'dft-fft', 'window-functions', 'multirate-polyphase')


def simpson(f, a, b, n=2048):
    h = (b-a)/n
    return h/3*(f(a)+f(b)+sum((4 if i % 2 else 2)*f(a+i*h) for i in range(1, n)))


def matmul(a, b):
    return [[sum(x*y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def transpose(a):
    return [list(row) for row in zip(*a)]


def rref(a):
    a = [list(map(F, row)) for row in a]
    pivots = []
    row = 0
    for j in range(len(a[0])):
        pivot = next((i for i in range(row, len(a)) if a[i][j]), None)
        if pivot is None:
            continue
        a[row], a[pivot] = a[pivot], a[row]
        scale = a[row][j]
        a[row] = [x/scale for x in a[row]]
        for i in range(len(a)):
            if i != row:
                scale = a[i][j]
                a[i] = [x-scale*y for x, y in zip(a[i], a[row])]
        pivots.append(j)
        row += 1
    return a, pivots


def null_basis(a):
    reduced, pivots = rref(a)
    result = []
    for free in (i for i in range(len(a[0])) if i not in pivots):
        vector = [F(0)]*len(a[0])
        vector[free] = 1
        for row, pivot in enumerate(pivots):
            vector[pivot] = -reduced[row][free]
        result.append(vector)
    return result


def dtft(x, omega):
    return sum(value*cmath.exp(-1j*omega*n) for n, value in enumerate(x))


def dft(x):
    return [dtft(x, 2*math.pi*k/len(x)) for k in range(len(x))]


def fft(x):
    if len(x) == 1:
        return list(x), 0
    even, count_e = fft(x[::2])
    odd, count_o = fft(x[1::2])
    twiddled = [cmath.exp(-2j*math.pi*k/len(x))*value for k, value in enumerate(odd)]
    return ([a+b for a, b in zip(even, twiddled)]+[a-b for a, b in zip(even, twiddled)],
            count_e+count_o+len(x)//2)


def inverse_dft(x):
    return [sum(v*cmath.exp(2j*math.pi*k*n/len(x)) for k, v in enumerate(x))/len(x) for n in range(len(x))]


def conv(x, h):
    result = [0]*(len(x)+len(h)-1)
    for i, a in enumerate(x):
        for j, b in enumerate(h):
            result[i+j] += a*b
    return result


def window(kind, n):
    if kind == 'rectangular':
        return [1]*n
    coefficients = {'Hann': (.5, -.5, 0), 'Hamming': (.54, -.46, 0), 'Blackman': (.42, -.5, .08)}[kind]
    return [coefficients[0]+coefficients[1]*math.cos(2*math.pi*i/n)+coefficients[2]*math.cos(4*math.pi*i/n) for i in range(n)]


class BatchGTests(unittest.TestCase):
    def assertClose(self, actual, expected, tol=1e-9):
        self.assertLessEqual(abs(actual-expected), tol)

    def test_probability_axioms(self):
        universe = set(range(10))
        probability = lambda event: F(len(event), len(universe))
        a, b, c = {0, 1, 2, 3}, {2, 3, 4}, {3, 4, 5}
        inclusion = probability(a)+probability(b)+probability(c)-probability(a & b)-probability(a & c)-probability(b & c)+probability(a & b & c)
        self.assertEqual(inclusion, probability(a | b | c))
        self.assertEqual(inclusion, F(3, 5))
        self.assertEqual(probability(a | b), probability(a)+probability(b)-probability(a & b))
        rng = random.Random(701)
        for _ in range(100):
            events = [{i for i in universe if rng.random() < .3} for _ in range(5)]
            self.assertLessEqual(probability(set.union(*events)), sum(map(probability, events)))
            for event in events:
                self.assertEqual(probability(universe-event), 1-probability(event))
                self.assertLessEqual(probability(event), probability(set.union(*events)))
        # Exact interval lengths under uniform measure. Limits are proved by
        # the explicit endpoint formulas, not established by a finite grid.
        increasing, decreasing = [], []
        for n in range(1, 101):
            increasing.append(F(n-1, n))
            decreasing.append(F(1, n))
        self.assertEqual(increasing, sorted(increasing))
        self.assertEqual(decreasing, sorted(decreasing, reverse=True))
        self.assertLess(1-increasing[-1], F(1, 50))
        self.assertLess(decreasing[-1], F(1, 50))
        # The half-open-interval field counterexample has arbitrarily many
        # separated components: k intervals with positive gaps never merge.
        for count in range(1, 20):
            intervals = sorted((F(1, 2*k+1), F(1, 2*k)) for k in range(1, count+1))
            self.assertEqual(len(intervals), count)
            self.assertTrue(all(b < c for (_, b), (c, _) in zip(intervals, intervals[1:])))
        # Finite tails for alternating events distinguish event limsup/liminf.
        events = [a if n % 2 else b for n in range(40)]
        tails_union = [set.union(*events[n:]) for n in range(20)]
        tails_intersection = [set.intersection(*events[n:]) for n in range(20)]
        self.assertTrue(all(v == a | b for v in tails_union))
        self.assertTrue(all(v == a & b for v in tails_intersection))

    def test_independence(self):
        events = [{1, 2}, {1, 3}, {1, 4}]
        p = lambda event: F(len(event), 4)
        for a, b in itertools.combinations(events, 2):
            self.assertEqual(p(a & b), p(a)*p(b))
        self.assertNotEqual(p(set.intersection(*events)), math.prod(map(p, events)))
        for n in range(1, 8):
            actual = sum(1 for bits in itertools.product((False, True), repeat=n) if sum(bits) >= 2)
            self.assertEqual(actual, 2**n-n-1)
        # Common cause: compute the whole rational joint table, not only a
        # covariance plugged into a formula. Conditional tables factor.
        table = {(z, x, y): F(1, 2)*(F(1, 4) if z == 0 else F(3, 4))**(x+y)
                 *(F(3, 4) if z == 0 else F(1, 4))**(2-x-y)
                 for z, x, y in itertools.product((0, 1), repeat=3)}
        for z in (0, 1):
            mass = sum(v for (zz, _, _), v in table.items() if zz == z)
            px = sum(v for (zz, x, _), v in table.items() if zz == z and x == 1)/mass
            py = sum(v for (zz, _, y), v in table.items() if zz == z and y == 1)/mass
            self.assertEqual(table[z, 1, 1]/mass, px*py)
        joint11 = sum(v for (_, x, y), v in table.items() if x == y == 1)
        self.assertEqual(joint11, F(5, 16))
        self.assertNotEqual(joint11, F(1, 4))
        # Independent standard normals become dependent given their sum:
        # exact Schur complement of cov(X, Y, Z), then a fixed-seed check of
        # the residual covariance (residuals X-Z/2, Y-Z/2 are independent of Z).
        r_ab = [[F(1)], [F(1)]]
        schur = [[int(i == j)-r_ab[i][0]*r_ab[j][0]/F(2) for j in range(2)] for i in range(2)]
        self.assertEqual(schur, [[F(1, 2), F(-1, 2)], [F(-1, 2), F(1, 2)]])
        rng = random.Random(2026)
        draws = [(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(40000)]
        residual_cov = sum((x-(x+y)/2)*(y-(x+y)/2) for x, y in draws)/len(draws)
        self.assertClose(residual_cov, -.5, .03)
        # Factorized law -> joint CDF and separate nonlinear maps factor too.
        px, py = {0: F(1, 3), 2: F(2, 3)}, {-1: F(3, 5), 3: F(2, 5)}
        law = {(x, y): a*b for x, a in px.items() for y, b in py.items()}
        for a, b in itertools.product((-2, 0, 1, 2, 4), repeat=2):
            actual = sum(m for (x, y), m in law.items() if x <= a and y <= b)
            self.assertEqual(actual, sum(m for x, m in px.items() if x <= a)*sum(m for y, m in py.items() if y <= b))
        self.assertEqual(sum(m*x*y for (x, y), m in law.items()), sum(m*x for x, m in px.items())*sum(m*y for y, m in py.items()))
        self.assertEqual(sum(m for (x, y), m in law.items() if x*x == 4 and y*y == 9), px[2]*py[3])
        xs = (-2, 0, 2)
        self.assertEqual(sum(F(x*x*x, 3) for x in xs), 0)
        dependent = {(x, x*x): F(1, 3) for x in xs}
        actual_joint = sum(m for (x, y), m in dependent.items() if x == 2 and y == 4)
        product = sum(m for (x, y), m in dependent.items() if x == 2)*sum(m for (x, y), m in dependent.items() if y == 4)
        self.assertNotEqual(actual_joint, product)

    def test_distributions_and_quantiles(self):
        # Exact interval probability from atom membership and overlap length,
        # independently compared with both CDF endpoint conventions.
        cdf = lambda x: (F(1, 4) if x >= -1 else 0)+F(3, 8)*max(F(0), min(F(2), x))
        left = lambda x: (F(1, 4) if x > -1 else 0)+F(3, 8)*max(F(0), min(F(2), x))
        for a, b in itertools.combinations(map(F, (-2, -1, 0, 1, 2, 3)), 2):
            continuous = F(3, 8)*max(F(0), min(b, 2)-max(a, 0))
            self.assertEqual(cdf(b)-cdf(a), continuous+(F(1, 4) if a < -1 <= b else 0))
            self.assertEqual(left(b)-left(a), continuous+(F(1, 4) if a <= -1 < b else 0))
            self.assertEqual(cdf(b)-left(a), continuous+(F(1, 4) if a <= -1 <= b else 0))
            self.assertEqual(left(b)-cdf(a), continuous+(F(1, 4) if a < -1 < b else 0))
        self.assertEqual(cdf(-1)-left(-1), F(1, 4))
        self.assertEqual(left(1)-left(-1), F(5, 8))
        self.assertEqual(cdf(1)-cdf(-1), F(3, 8))
        rng = random.Random(703)
        n = 20000
        uniforms = [rng.random() for _ in range(n)]
        inverse = lambda u: -1 if u <= .25 else 2*(u-.25)/.75
        samples = sorted(map(inverse, uniforms))
        # Compare the empirical CDF on both sides of each unique observation;
        # unlike a continuous-only KS formula, this respects the atom jump.
        counts = Counter(samples)
        below = 0
        gap = 0
        for x, count in sorted(counts.items()):
            gap = max(gap, abs(below/n-float(left(x))), abs((below+count)/n-float(cdf(x))))
            below += count
        self.assertLess(gap, .02)  # DKW: 2exp(-2*n*.02²) < 2.3e-7
        for u in (.1, .25, .5, .9):
            x = inverse(u)
            self.assertLessEqual(float(left(x)), u+1e-12)
            self.assertGreaterEqual(float(cdf(x)), u-1e-12)
        self.assertEqual(simpson(lambda x: 5, 0, .2), 1)
        # Finite Cantor construction: mass 1 on 2^k intervals whose total
        # length (2/3)^k ->0, with maximum atom-cylinder mass 2^-k ->0.
        for k in range(1, 12):
            cylinders = [sum(F(2*bit, 3**(i+1)) for i, bit in enumerate(bits)) for bits in itertools.product((0, 1), repeat=k)]
            self.assertEqual(len(set(cylinders)), 2**k)
            self.assertLess(F(2**k, 3**k), F(1))
            self.assertEqual(sum((F(1, 2**k) for _ in cylinders), F(0)), 1)

    def test_conditional_expectation(self):
        rng = random.Random(704)
        weights = {(x, y): rng.randint(1, 9) for x in (-2, 1, 4) for y in (0, 1, 2, 3)}
        total = sum(weights.values())
        joint = {key: F(value, total) for key, value in weights.items()}
        py = {y: sum(m for (x, yy), m in joint.items() if yy == y) for y in range(4)}
        h = {y: sum(x*m for (x, yy), m in joint.items() if yy == y)/py[y] for y in py}
        expectation = sum(x*m for (x, y), m in joint.items())
        self.assertEqual(sum(py[y]*h[y] for y in py), expectation)
        # Taking out and linearity on each Y-cell, exact rational arithmetic.
        for y in py:
            g = y*y-2
            conditional_product = sum(g*x*m for (x, yy), m in joint.items() if yy == y)/py[y]
            self.assertEqual(conditional_product, g*h[y])
            linear = sum((3*x+2*y)*m for (x, yy), m in joint.items() if yy == y)/py[y]
            self.assertEqual(linear, 3*h[y]+2*y)
        for g in (lambda y: y, lambda y: y*y, lambda y: int(y == 2)):
            self.assertEqual(sum(m*(x-h[y])*g(y) for (x, y), m in joint.items()), 0)
        # Nested information G=parity(Y) ⊆ H=Y, not just the trivial tower.
        for parity in (0, 1):
            mass = sum(m for (x, y), m in joint.items() if y % 2 == parity)
            direct = sum(x*m for (x, y), m in joint.items() if y % 2 == parity)/mass
            iterated = sum(py[y]*h[y] for y in py if y % 2 == parity)/mass
            self.assertEqual(direct, iterated)
        mse = lambda predictor: sum(m*(x-predictor[y])**2 for (x, y), m in joint.items())
        optimum = mse(h)
        for values in itertools.product((-2, 0, 2, 4), repeat=4):
            predictor = dict(enumerate(values))
            self.assertLessEqual(optimum, mse(predictor))
            self.assertEqual(mse(predictor), optimum+sum(py[y]*(h[y]-predictor[y])**2 for y in py))
        example = {(0, 0): F(1, 5), (2, 0): F(1, 5), (1, 1): F(3, 10), (5, 1): F(3, 10)}
        self.assertEqual(sum(x*m for (x, _), m in example.items()), F(11, 5))
        self.assertEqual(sum(m*(x-(1 if y == 0 else 3))**2 for (x, y), m in example.items()), F(14, 5))
        self.assertEqual(sum(m*(x-F(11, 5))**2 for (x, y), m in example.items()), F(94, 25))

    def test_gaussian_factor_density(self):
        p = [[2, 0], [.5, math.sqrt(7)/2]]
        r = matmul(p, transpose(p))
        for actual, target in zip(sum(r, []), (4, 1, 1, 2)):
            self.assertClose(actual, target)
        density = lambda x, y: math.exp(-(2*(x-1)**2-2*(x-1)*(y+1)+4*(y+1)**2)/14)/(2*math.pi*math.sqrt(7))
        # ±8 marginal standard deviations, >6e-16 excluded tail by union bound;
        # 256x256 Simpson panels resolve the smooth Gaussian to 1e-7 here.
        integral = simpson(lambda x: simpson(lambda y: density(x, y), -1-8*math.sqrt(2), -1+8*math.sqrt(2), 256), -15, 17, 256)
        self.assertClose(integral, 1, 1e-7)
        marginal_y = lambda y: math.exp(-(y+1)**2/4)/math.sqrt(4*math.pi)
        conditional = lambda x: density(x, 1)/marginal_y(1)
        mass = simpson(conditional, -18, 22)
        mean = simpson(lambda x: x*conditional(x), -18, 22)
        variance = simpson(lambda x: (x-2)**2*conditional(x), -18, 22)
        self.assertClose(mass, 1, 1e-8)
        self.assertClose(mean, 2, 1e-8)
        self.assertClose(variance, 3.5, 1e-8)

    def test_gaussian_samples_and_conditioning(self):
        rng = random.Random(705)
        count = 60000
        rows = []
        for _ in range(count):
            z1, z2 = rng.gauss(0, 1), rng.gauss(0, 1)
            rows.append((1+2*z1, -1+.5*z1+math.sqrt(7)/2*z2))
        means = [sum(row[j] for row in rows)/count for j in range(2)]
        covariance = [[sum((x[i]-means[i])*(x[j]-means[j]) for x in rows)/count for j in range(2)] for i in range(2)]
        for actual, expected in zip(means, (1, -1)):
            self.assertClose(actual, expected, .05)
        for actual, expected in zip(sum(covariance, []), (4, 1, 1, 2)):
            self.assertClose(actual, expected, .15)  # >6 s.e. for largest variance
        slope = covariance[0][1]/covariance[1][1]
        intercept = means[0]-slope*means[1]
        residual_variance = sum((a-(intercept+slope*b))**2 for a, b in rows)/count
        self.assertClose(slope, .5, .03)
        self.assertClose(intercept, 1.5, .06)
        self.assertClose(residual_variance, 3.5, .15)
        for u, v in ((.3, -.2), (-.1, .4)):
            empirical = sum(cmath.exp(1j*(u*a+v*b)) for a, b in rows)/count
            target = cmath.exp(1j*(u-v)-.5*(4*u*u+2*u*v+2*v*v))
            self.assertClose(empirical, target, .025)
        transformed = [(a+2*b+2, -a+b) for a, b in rows]
        tm = [sum(row[j] for row in transformed)/count for j in range(2)]
        tc = [[sum((row[i]-tm[i])*(row[j]-tm[j]) for row in transformed)/count for j in range(2)] for i in range(2)]
        for actual, expected in zip(tm, (1, -2)):
            self.assertClose(actual, expected, .08)
        for actual, expected in zip(sum(tc, []), (16, -1, -1, 4)):
            self.assertClose(actual, expected, .5)
        # Non-jointly-Gaussian counterexample: exact same squares and a fourth
        # moment estimated independently from Gaussian samples (tolerance ~5se).
        values = [2*rng.gauss(0, 1) for _ in range(count)]
        signed = [value*rng.choice((-1, 1)) for value in values]
        self.assertClose(sum(a*b for a, b in zip(values, signed))/count, 0, .15)
        moment = sum(a*a*b*b for a, b in zip(values, signed))/count
        self.assertClose(moment, 48, 3)
        self.assertGreater(abs(moment-16), 20)
        self.assertTrue(all(b*b == a*a for a, b in zip(values, signed)))
        singular_samples = [(a, 2*a) for a in values]
        mean = [sum(row[i] for row in singular_samples)/count for i in range(2)]
        covariance = [[sum((row[i]-mean[i])*(row[j]-mean[j]) for row in singular_samples)/count for j in range(2)] for i in range(2)]
        self.assertClose(covariance[0][0]*covariance[1][1]-covariance[0][1]*covariance[1][0], 0)
        self.assertEqual(len(rref([[1, 2], [2, 4]])[1]), 1)

    def test_convergence_counterexamples(self):
        # Independent indicators with P(X_n=1)=1/sqrt(n): moments tend to
        # zero, yet partial sums of 1/sqrt(n) diverge (integral bound), and
        # the exact no-hit probability over n=N..4N is at most exp(-sqrt(N)).
        for n_max in (10, 100, 1000):
            partial = sum(1/math.sqrt(n) for n in range(1, n_max+1))
            self.assertGreaterEqual(partial, 2*math.sqrt(n_max+1)-2)
        for big in (16, 64, 256):
            no_hit = math.prod(1-1/math.sqrt(n) for n in range(big, 4*big+1))
            self.assertLessEqual(no_hit, math.exp(-math.sqrt(big)))
        self.assertLess(1/math.sqrt(400), 1/math.sqrt(4))
        # Exponential spikes: integrate the actual step function. r=1,2,3;
        # every moment is 1, while each fixed u>0 sees zero once e^-n < u.
        for n in (2, 5, 12):
            for r in (1, 2, 3):
                amplitude = math.exp(n/r)
                moment = simpson(lambda u: amplitude**r, 0, math.exp(-n), 20)
                self.assertClose(moment, 1)
            for u in (1/7, 1/3, 9/10):
                if math.exp(-n) < u:
                    self.assertEqual(math.exp(n)*int(u < math.exp(-n)), 0)
        # Equal distributions under alternating coupling, but odd terms differ
        # from the proposed common-space limit on every outcome.
        outcomes = (-1, 1)
        for n in range(1, 10):
            law = Counter((-1)**n*v for v in outcomes)
            self.assertEqual(law, Counter(outcomes))
            difference_probability = F(sum(abs((-1)**n*v-v) > 1 for v in outcomes), 2)
            self.assertEqual(difference_probability, int(n % 2 == 1))
        # Constant limit: normal errors with variance 1/n have exact tail
        # probabilities tending to zero (not a proof of the general converse).
        normal_tail = lambda threshold: math.erfc(threshold/math.sqrt(2))
        self.assertGreater(normal_tail(.5*math.sqrt(4)), normal_tail(.5*math.sqrt(100)))
        # Borel–Cantelli finite witnesses: independent Bernoulli blocks have
        # no-hit probability 2^-m, from exhaustive enumeration for small m.
        for m in range(1, 11):
            no_hit = F(sum(not any(bits) for bits in itertools.product((0, 1), repeat=m)), 2**m)
            self.assertEqual(no_hit, F(1, 2**m))
        for n in (4, 10, 30):
            finite_tail = sum((F(1, k*k) for k in range(n, 1000)), F(0))
            self.assertLessEqual(finite_tail, F(1, n-1))
        # With A_n identical, divergence of sum P(A_n) does not imply a.s.
        # occurrence: union/intersection tails are exactly the same event.
        events = [{0}]*20
        self.assertEqual(set.union(*events[10:]), {0})
        self.assertEqual(set.intersection(*events[10:]), {0})
        self.assertEqual(F(len(set.union(*events)), 3), F(1, 3))

    def test_lln_clt_and_cauchy(self):
        for n in (4, 16, 64):
            masses = [F(math.comb(n, k), 2**n) for k in range(n+1)]
            for epsilon in (F(1, 8), F(1, 4), F(1, 2)):
                tail = sum(m for k, m in enumerate(masses) if abs(F(k, n)-F(1, 2)) >= epsilon)
                self.assertLessEqual(tail, F(1, 4)/(n*epsilon**2))
        phi = lambda z: .5*math.erfc(-z/math.sqrt(2))
        for n, p in ((100, .4), (200, .35)):
            mass = [(math.comb(n, k)*p**k*(1-p)**(n-k)) for k in range(n+1)]
            cumulative = 0
            gap = 0
            for k, value in enumerate(mass):
                cumulative += value
                approximation = phi((k+.5-n*p)/math.sqrt(n*p*(1-p)))
                gap = max(gap, abs(cumulative-approximation))
            self.assertLess(gap, .01)  # explicit finite-n fixture, not uniform CLT guarantee
            if n == 100:
                approximation = phi(5.5/math.sqrt(24))
                self.assertClose(sum(mass[:46]), approximation, .01)
                self.assertClose(approximation, .869, .001)
        rng = random.Random(707)
        for n in (1, 4, 16):
            averages = [sum(math.tan(math.pi*(rng.random()-.5)) for _ in range(n))/n for _ in range(12000)]
            empirical_tail = sum(abs(x) > 1 for x in averages)/len(averages)
            self.assertClose(empirical_tail, .5, .025)  # >5 binomial standard errors
            for threshold in (-1, 0, 1):
                target = .5+math.atan(threshold)/math.pi
                self.assertClose(sum(x <= threshold for x in averages)/len(averages), target, .025)
        # CF factorization derives the non-concentrating law, complementing
        # sampled tails rather than treating simulation as a limit theorem.
        for n in (1, 3, 17):
            for t in (-2, -.3, .4, 1):
                self.assertClose(math.prod(math.exp(-abs(t/n)) for _ in range(n)), math.exp(-abs(t)))

    def test_markov_chains(self):
        p = [[F(1, 2), F(1, 2), F(0)], [F(1, 4), F(1, 2), F(1, 4)], [F(0), F(1, 2), F(1, 2)]]
        # Solve stationarity with two balance equations plus normalization;
        # do not feed the claimed stationary vector into the solver.
        equations = [[p[j][i]-(i == j) for j in range(3)]+[F(0)] for i in range(2)]
        equations.append([F(1)]*3+[F(1)])
        reduced, pivots = rref(equations)
        stationary = [row[-1] for row in reduced]
        self.assertEqual(stationary, [F(1, 4), F(1, 2), F(1, 4)])
        self.assertEqual(matmul([stationary], p)[0], stationary)
        for i, j in itertools.product(range(3), repeat=2):
            self.assertEqual(stationary[i]*p[i][j], stationary[j]*p[j][i])
        power = [[float(i == j) for j in range(3)] for i in range(3)]
        errors = []
        for _ in range(50):
            power = matmul(power, p)
            errors.append(max(abs(power[i][j]-stationary[j]) for i, j in itertools.product(range(3), repeat=2)))
        self.assertLess(errors[-1], 1e-12)
        self.assertGreater(errors[0], errors[-1])
        self.assertEqual(matmul(matmul(p, p), p), matmul(p, matmul(p, p)))
        # Enumerated paths independently confirm Chapman–Kolmogorov P^3.
        p3 = matmul(matmul(p, p), p)
        for i, j in itertools.product(range(3), repeat=2):
            paths = sum(p[i][a]*p[a][b]*p[b][j] for a, b in itertools.product(range(3), repeat=2))
            self.assertEqual(p3[i][j], paths)
        periodic = [[0, 1], [1, 0]]
        current = [[1, 0], [0, 1]]
        for n in range(10):
            self.assertEqual(current, [[1, 0], [0, 1]] if n % 2 == 0 else periodic)
            current = matmul(current, periodic)
        self.assertEqual(matmul([[F(1, 2), F(1, 2)]], periodic), [[F(1, 2), F(1, 2)]])
        absorbing = [[F(1, 2), F(1, 2)], [F(0), F(1)]]
        power = [[F(1), F(0)], [F(0), F(1)]]
        for _ in range(20):
            power = matmul(power, absorbing)
        self.assertEqual(power[0][0], F(1, 2**20))
        self.assertEqual(power[1], [0, 1])

    def test_sequences_limits(self):
        # A long finite tail approximates the known limiting tail extrema;
        # analytic parity bounds in the record establish the infinite claim.
        sequence = [(-1)**n+1/n for n in range(1, 20001)]
        for start in (500, 2000, 10000):
            tail = sequence[start:]
            self.assertClose(max(tail), 1, 2/start)
            self.assertClose(min(tail), -1, 2/start)
        monotone = [3-F(1, n) for n in range(1, 1000)]
        self.assertEqual(monotone, sorted(monotone))
        for epsilon in (F(1, 2), F(1, 10), F(1, 100)):
            threshold = int(1/epsilon)+1
            self.assertTrue(all(abs((3-F(1, n))-3) < epsilon for n in range(threshold, threshold+50)))
        for n in (1, 10, 100, 500):
            block = sum((F(1, k) for k in range(n+1, 2*n+1)), F(0))
            self.assertGreaterEqual(block, F(1, 2))
        # Rational Newton iterates are Cauchy toward an irrational limit, so
        # completeness of the ambient field matters.
        x = F(1)
        errors = []
        for _ in range(6):
            x = (x+2/x)/2
            errors.append(abs(float(x)-math.sqrt(2)))
        self.assertLess(errors[-1], 1e-14)
        self.assertNotEqual(x*x, 2)

    def test_span_rank_nullity(self):
        matrices = [[[1, 2, 3], [2, 4, 6]], [[1, 0, 1], [0, 1, 1]],
                    [[0, 0], [0, 0], [0, 0]], [[1, 2], [3, 4], [5, 6]], [[1, 0], [0, 1]]]
        for a in matrices:
            rank_a = len(rref(a)[1])
            kernel = null_basis(a)
            left_kernel = null_basis(transpose(a))
            self.assertEqual(rank_a+len(kernel), len(a[0]))
            self.assertEqual(rank_a+len(left_kernel), len(a))
            self.assertEqual(rank_a, len(rref(transpose(a))[1]))
            for v in kernel:
                self.assertEqual(matmul(a, [[x] for x in v]), [[0] for _ in a])
            for v in left_kernel:
                self.assertEqual(matmul([v], a), [[0]*len(a[0])])
        a = matrices[0]
        self.assertEqual(null_basis(a), [[-2, 1, 0], [-3, 0, 1]])
        x0 = [5, 0, 0]
        for s, t in itertools.product(range(-2, 3), repeat=2):
            x = [x0[i]+s*null_basis(a)[0][i]+t*null_basis(a)[1][i] for i in range(3)]
            self.assertEqual(matmul(a, [[value] for value in x]), [[5], [10]])
        self.assertEqual(len(rref([[1, 0, 0], [2, 0, 0], [0, 1, 0]])[1]), 2)

    def test_taylor_and_conditioning(self):
        for x in (-.5, -.2, .1, .5):
            for n in (1, 2, 4, 7):
                exp_poly = sum(x**k/math.factorial(k) for k in range(n+1))
                exp_bound = math.exp(abs(x))*abs(x)**(n+1)/math.factorial(n+1)
                self.assertLessEqual(abs(math.exp(x)-exp_poly), exp_bound+1e-14)
                log_poly = sum((-1)**(k+1)*x**k/k for k in range(1, n+1))
                log_bound = abs(x)**(n+1)/((n+1)*(1-abs(x))**(n+1))
                self.assertLessEqual(abs(math.log1p(x)-log_poly), log_bound+1e-14)
                coefficient = 1
                binomial = 1
                for k in range(1, n+1):
                    coefficient *= (.5-k+1)/k
                    binomial += coefficient*x**k
                derivative_bound = abs(math.prod(.5-k for k in range(n+1)))*(1-abs(x))**(.5-n-1)
                self.assertLessEqual(abs(math.sqrt(1+x)-binomial), derivative_bound*abs(x)**(n+1)/math.factorial(n+1)+1e-14)
                for fun, offset in ((math.sin, 1), (math.cos, 0)):
                    polynomial = sum((-1)**k*x**(2*k+offset)/math.factorial(2*k+offset) for k in range(n+1))
                    degree = 2*n+offset
                    self.assertLessEqual(abs(fun(x)-polynomial), abs(x)**(degree+1)/math.factorial(degree+1)+1e-14)
        log_roots = [(1/n)**(1/n) for n in (10, 50, 200)]
        exponential_roots = [math.exp(-math.lgamma(n+1)/n) for n in (10, 50, 200)]
        self.assertTrue(log_roots[0] < log_roots[1] < log_roots[2] < 1)
        self.assertGreater(exponential_roots[0], exponential_roots[-1])
        self.assertLess(exponential_roots[-1], .02)
        self.assertClose(sum(.2**k/math.factorial(k) for k in range(3)), 1.22)
        for x in (1.1, 2, 4):
            epsilon = 1e-6
            observed = abs((math.log(x*(1+epsilon))-math.log(x))/math.log(x)/epsilon)
            self.assertClose(observed, abs(1/math.log(x)), 1e-5)
        with localcontext() as context:
            context.prec = 60
            for order in (0, 2, 6):
                values = []
                for x in map(Decimal, ('.25', '.125', '.0625')):
                    values.append((-1/(x*x)).exp()/x**order)
                self.assertTrue(values[2] < values[1] < values[0])
                self.assertLess(values[-1], Decimal('1e-90'))
        # Radius behavior: interior partial sums converge, log's x=-1 endpoint
        # does not, and the binomial integer case terminates to a polynomial.
        harmonic_tails = [sum(1/k for k in range(1, n+1)) for n in (10, 100, 1000)]
        self.assertTrue(harmonic_tails[0] < harmonic_tails[1] < harmonic_tails[2])
        for x in (-2, .3, 4):
            self.assertClose(sum(math.comb(3, k)*x**k for k in range(4)), (1+x)**3)

    def test_dft_fft(self):
        rng = random.Random(712)
        for n in (1, 2, 4, 8, 16, 32):
            x = [complex(rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(n)]
            fast, count = fft(x)
            direct = dft(x)
            for a, b in zip(fast, direct):
                self.assertClose(a, b)
            self.assertEqual(count, n*int(math.log2(n))//2)
            self.assertClose(sum(abs(v)**2 for v in x), sum(abs(v)**2 for v in fast)/n)
            for a, b in zip(inverse_dft(fast), x):
                self.assertClose(a, b)
        x, h = [2, -1, 3], [1, 2]
        linear = conv(x, h)
        self.assertEqual(linear, [2, 3, 1, 6])
        for n in (3, 4, 8):
            a, b = x+[0]*(n-len(x)), h+[0]*(n-len(h))
            circular = [sum(a[k]*b[(i-k) % n] for k in range(n)) for i in range(n)]
            via_transform = inverse_dft([u*v for u, v in zip(dft(a), dft(b))])
            expected = [0]*n
            for i, value in enumerate(linear):
                expected[i % n] += value
            self.assertEqual(circular, expected)
            for actual, target in zip(via_transform, expected):
                self.assertClose(actual, target)
        self.assertEqual([linear[0]+linear[3], linear[1], linear[2]], [8, 3, 1])
        # Denser frequency samples of the same finite polynomial, no extra data.
        for k, value in enumerate(dft(x+[0]*13)):
            self.assertClose(value, dtft(x, 2*math.pi*k/16))

    def test_window_spectra_and_overlap(self):
        n, padded = 128, 8192
        references = {'rectangular': (2, -13.3), 'Hann': (4, -31.5), 'Hamming': (4, -42.7), 'Blackman': (6, -58.1)}
        for kind, (width, sidelobe) in references.items():
            w = window(kind, n)
            # Direct DFT of the zero-padded sequence; zero terms are omitted,
            # not approximated by a transform-family formula under test.
            magnitudes = [abs(dtft(w, 2*math.pi*k/padded)) for k in range(padded//2+1)]
            first_null = next(k for k in range(1, len(magnitudes)-1)
                              if magnitudes[k] < magnitudes[k-1] and magnitudes[k] < magnitudes[k+1])
            measured_width = 2*first_null*n/padded
            measured_sidelobe = 20*math.log10(max(magnitudes[first_null+1:])/magnitudes[0])
            self.assertClose(measured_width, width, .1)  # ≤~6 grid cells
            self.assertClose(measured_sidelobe, sidelobe, 1)  # finite-N convention allowance
        w = window('Hann', 8)
        expected = [0, (2-math.sqrt(2))/4, .5, (2+math.sqrt(2))/4, 1, (2+math.sqrt(2))/4, .5, (2-math.sqrt(2))/4]
        for a, b in zip(w, expected):
            self.assertClose(a, b)
        for n in (8, 16, 64):
            w = window('Hann', n)
            sums = [w[i]+w[(i+n//2) % n] for i in range(n)]
            for value in sums:
                self.assertClose(value, 1)
            squared = [w[i]**2+w[(i+n//2) % n]**2 for i in range(n)]
            self.assertGreater(max(squared)-min(squared), .4)
            for i in range(n):
                product_sum = math.sqrt(w[i])*math.sqrt(w[i])+math.sqrt(w[(i+n//2) % n])**2
                self.assertClose(product_sum, 1)

    def test_stft_and_dpss(self):
        n, hop = 8, 4
        w = window('Hann', n)
        signal = {i: math.sin(.37*i)+.2*(i == 13) for i in range(32)}
        reconstruction = {i: 0j for i in signal}
        weights = {i: 0 for i in signal}
        for start in range(-hop, 32, hop):
            frame = {i: signal.get(i, 0)*w[i-start] for i in range(start, start+n)}
            # Global phase in the catalog's STFT, not an undocumented local
            # frame-origin convention. Inversion returns indices modulo N.
            spectrum = [sum(value*cmath.exp(-2j*math.pi*k*i/n) for i, value in frame.items()) for k in range(n)]
            inverted = inverse_dft(spectrum)
            for i in frame:
                self.assertClose(inverted[i % n], frame[i])
                if i in signal:
                    reconstruction[i] += inverted[i % n]
                    weights[i] += w[i-start]
        for i in signal:
            self.assertClose(weights[i], 1)
            self.assertClose(reconstruction[i]/weights[i], signal[i])
        # Leakage/product rule by quadrature of the actual window spectra.
        x = [1, -2, 3, 1, 0, -1, 2, 0]
        for omega in (-.7, .2, 2.1):
            target = dtft([a*b for a, b in zip(x, w)], omega)
            integrated = simpson(lambda theta: dtft(x, theta)*dtft(w, omega-theta), -math.pi, math.pi)/(2*math.pi)
            self.assertClose(integrated, target)
        # DPSS definition checked via the band-energy integral, independent of
        # the sine-kernel expression. No taper library or runtime demo added.
        length, bandwidth = 6, .18
        kernel = [[2*bandwidth if i == j else math.sin(2*math.pi*bandwidth*(i-j))/(math.pi*(i-j)) for j in range(length)] for i in range(length)]
        rng = random.Random(713)
        candidates = [[rng.uniform(-1, 1) for _ in range(length)] for _ in range(20)]
        rayleigh = lambda v: sum(v[i]*kernel[i][j]*v[j] for i, j in itertools.product(range(length), repeat=2))/sum(x*x for x in v)
        for v in candidates[:4]:
            band = simpson(lambda f: abs(dtft(v, 2*math.pi*f))**2, -bandwidth, bandwidth)
            all_energy = simpson(lambda f: abs(dtft(v, 2*math.pi*f))**2, -.5, .5)
            self.assertClose(band/all_energy, rayleigh(v), 1e-8)
            self.assertTrue(-1e-12 <= rayleigh(v) <= 1+1e-12)
        v = [1/math.sqrt(length)]*length
        for _ in range(200):
            product = [sum(a*b for a, b in zip(row, v)) for row in kernel]
            norm = math.sqrt(sum(x*x for x in product))
            v = [x/norm for x in product]
        eigenvalue = rayleigh(v)
        residual = [sum(a*b for a, b in zip(row, v))-eigenvalue*x for row, x in zip(kernel, v)]
        self.assertLess(max(map(abs, residual)), 1e-9)
        self.assertTrue(all(rayleigh(candidate) <= eigenvalue+1e-9 for candidate in candidates))

    def test_multirate_polyphase(self):
        # Sparse exact Laurent-polynomial arithmetic also supports delays
        # crossing the origin, so noble identities test bilateral indexing.
        clean = lambda a: {n: v for n, v in a.items() if v}
        def convolve(a, b):
            output = {}
            for (i, x), (j, y) in itertools.product(a.items(), b.items()):
                output[i+j] = output.get(i+j, 0)+x*y
            return clean(output)
        down = lambda a, m: clean({n//m: v for n, v in a.items() if n % m == 0})
        up = lambda a, l: clean({n*l: v for n, v in a.items()})
        zvalue = lambda a, z: sum(v*z**(-n) for n, v in a.items())
        rng = random.Random(714)
        for m in (1, 2, 3, 4):
            x = {i: F(rng.randint(-3, 4), 2) for i in range(-2, 8)}
            h = {i: F(rng.randint(-3, 4), 3) for i in range(7)}
            # Type-I phases compute only retained outputs independently of
            # full convolution; phase input uses x[Mm-r], including delay.
            phases = {}
            for r in range(m):
                filter_phase = {k//m: v for k, v in h.items() if k % m == r}
                input_phase = {(i+r)//m: v for i, v in x.items() if (i+r) % m == 0}
                for i, value in convolve(filter_phase, input_phase).items():
                    phases[i] = phases.get(i, 0)+value
            self.assertEqual(clean(phases), down(convolve(x, h), m))
            self.assertEqual(down(convolve(x, up(h, m)), m), convolve(down(x, m), h))
            self.assertEqual(up(convolve(x, h), m), convolve(up(x, m), up(h, m)))
            for z in (.9+.2j, 1.2-.1j):
                root = cmath.exp(cmath.log(z)/m)
                aliases = sum(zvalue(x, root*cmath.exp(2j*math.pi*r/m)) for r in range(m))/m
                self.assertClose(aliases, zvalue(down(x, m), z), 1e-8)
                self.assertClose(zvalue(up(x, m), z), zvalue(x, z**m), 1e-8)
                polyphase = sum(z**(-r)*zvalue({k//m: v for k, v in h.items() if k % m == r}, z**m) for r in range(m))
                self.assertClose(polyphase, zvalue(h, z), 1e-8)
            for omega in (-1.2, 0, .7):
                direct = sum(v*cmath.exp(-1j*omega*i) for i, v in down(x, m).items())
                aliases = sum(sum(v*cmath.exp(-1j*(omega+2*math.pi*r)*i/m) for i, v in x.items()) for r in range(m))/m
                self.assertClose(direct, aliases)
                expanded = sum(v*cmath.exp(-1j*omega*i) for i, v in up(x, m).items())
                self.assertClose(expanded, sum(v*cmath.exp(-1j*m*omega*i) for i, v in x.items()))
            for l in (2, 3):
                actual = down(convolve(up(x, l), h), m)
                target = {}
                for output_index in range((min(x)*l+min(h))//m-1, (max(x)*l+max(h))//m+2):
                    value = sum(v*h.get(output_index*m-k*l, 0) for k, v in x.items())
                    if value:
                        target[output_index] = value
                self.assertEqual(actual, target)
        example_x, example_h = dict(enumerate([1, 3, -2, 4])), dict(enumerate([2, 1, -1, 3]))
        self.assertEqual(down(convolve(example_x, example_h), 2), dict(enumerate([2, -2, 15, 12])))
        arbitrary = {0: 1, 1: 1}
        x = {0: 1, 1: 2, 2: 3}
        self.assertNotEqual(down(convolve(x, arbitrary), 2), convolve(down(x, 2), arbitrary))
        # Exact work count: each input contributes to only 6 of 18 filter
        # coefficients retained modulo 3, versus all 18 at full rate.
        full = sum(1 for _ in range(60) for _ in range(18))
        retained = sum(1 for i in range(60) for k in range(18) if (i+k) % 3 == 0)
        self.assertEqual(full, 3*retained)
        self.assertEqual(F(retained, 60), 6)
        # Alias collision: distinct finite input vectors have identical retained
        # samples, demonstrating non-injectivity without claiming ideal filters.
        self.assertEqual(down(dict(enumerate([1]*12)), 2), down(dict(enumerate([(-1)**i for i in range(12)])), 2))

    def test_batch_g_contract(self):
        data = json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))
        concepts = {c['id']: c for c in data['concepts']}
        for slug in IDS:
            c = concepts[slug]
            self.assertEqual(c['publication_status'], 'draft')
            self.assertEqual(c['verification_status'], 'cross_checked')
            self.assertIsNone(c['demo'])
            self.assertIsNone(c['engine'])
            self.assertTrue(3 <= len(c['derivation']) <= 5)
            self.assertEqual(c['url'], f'/math/{slug}/')
            self.assertTrue(c['references'])
            names = [word.strip('.,') for word in c['verification'].split() if word.startswith('test_')]
            self.assertTrue(names)
            for name in names:
                self.assertTrue(callable(getattr(self, name, None)), name)
            for relation in c['relationships']:
                self.assertIn(relation['target'], concepts)
                self.assertNotEqual(concepts[relation['target']]['publication_status'], 'planned')


if __name__ == '__main__':
    unittest.main()
