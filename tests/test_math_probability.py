"""Independent numeric checks for the probability concept records (batch D, #33).

Pure standard library: exact Fraction enumeration where possible, Simpson quadrature or
fixed-seed Monte Carlo otherwise. Each test mirrors a formula, worked example or
counterexample stated in content/math-concepts.json.
"""
import itertools
import json
import math
import random
import unittest
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIE = range(1, 7)
IDS = ['expectation', 'variance', 'covariance', 'conditional-probability', 'law-of-total-variance',
       'gaussian-moments', 'moment-generating-functions']


def E(dist, g=lambda x: x):
    """Exact expectation over a finite distribution given as {value: probability}."""
    return sum(p * g(x) for x, p in dist.items())


def simpson(f, a, b, n=4000):
    h = (b - a) / n
    return h / 3 * (f(a) + f(b) + sum((4 if i % 2 else 2) * f(a + i * h) for i in range(1, n)))


def gauss_pdf(x, mu=0.0, s=1.0):
    return math.exp(-((x - mu) ** 2) / (2 * s * s)) / (s * math.sqrt(2 * math.pi))


def random_dist(rng, k=5):
    w = [rng.randint(1, 9) for _ in range(k)]
    return {rng.randint(-9, 9) + F(i, 10): F(x, sum(w)) for i, x in enumerate(w)}


class CatalogTest(unittest.TestCase):
    def test_records_are_complete_and_text_only(self):
        data = json.loads((ROOT / 'content/math-concepts.json').read_text(encoding='utf-8'))
        by_id = {c['id']: c for c in data['concepts']}
        for cid in IDS:
            c = by_id[cid]
            self.assertEqual((c['publication_status'], c['verification_status']), ('draft', 'cross_checked'), cid)
            self.assertIsNone(c['demo']); self.assertIsNone(c['engine']); self.assertEqual(c['demonstrations'], [])
            for ref in c['references']:
                self.assertTrue(ref['url'].startswith('https://'), cid)
            for rel in c['relationships']:
                self.assertNotEqual(by_id[rel['target']]['publication_status'], 'planned', f'{cid} -> {rel["target"]}')


class ExpectationTest(unittest.TestCase):
    def test_die_and_lotus(self):
        die = {x: F(1, 6) for x in DIE}
        self.assertEqual(E(die), F(7, 2))
        self.assertEqual(E(die, lambda x: x * x), F(91, 6))
        self.assertEqual(E(die, lambda x: F(1, x)), F(49, 120))
        self.assertNotEqual(E(die, lambda x: F(1, x)), 1 / E(die))

    def test_fixed_points_have_mean_one(self):
        for n in range(1, 7):
            perms = list(itertools.permutations(range(n)))
            total = sum(sum(p[i] == i for i in range(n)) for p in perms)
            self.assertEqual(F(total, len(perms)), 1)

    def test_tickets_without_replacement(self):
        draws = list(itertools.permutations(range(1, 11), 3))
        self.assertEqual(len(draws), 720)
        self.assertEqual(F(sum(map(sum, draws)), len(draws)), F(33, 2))

    def test_cauchy_has_no_mean(self):
        f = lambda x: x / (math.pi * (1 + x * x))
        for L in (10, 100, 1000):
            self.assertAlmostEqual(simpson(f, 0, L, 20000), math.log(1 + L * L) / (2 * math.pi), places=6)
        self.assertGreater(math.log(1 + 1e12) / (2 * math.pi), 4)


class VarianceTest(unittest.TestCase):
    def test_die_sum_and_difference(self):
        die = {x: F(1, 6) for x in DIE}
        self.assertEqual(E(die, lambda x: x * x) - E(die) ** 2, F(35, 12))
        for op in (lambda a, b: a + b, lambda a, b: a - b):
            vals = [op(a, b) for a in DIE for b in DIE]
            m = F(sum(vals), 36)
            self.assertEqual(F(sum((v - m) ** 2 for v in vals), 36), F(35, 6))

    def test_affine_scaling(self):
        rng = random.Random(20261205)
        for _ in range(50):
            d, a, b = random_dist(rng), F(rng.randint(-5, 5), 3), F(rng.randint(-9, 9))
            var = lambda dd: E(dd, lambda x: x * x) - E(dd) ** 2
            self.assertEqual(var({a * x + b: p for x, p in d.items()}) if a else 0, a * a * var(d))

    def test_mean_of_ten(self):
        self.assertAlmostEqual(math.sqrt(4 / 10), 0.632, places=3)

    def test_shortcut_cancellation(self):
        xs = [1e9 + 1, 1e9 + 2, 1e9 + 3]
        mean = sum(xs) / 3
        two_pass = sum((x - mean) ** 2 for x in xs) / 3
        shortcut = sum(x * x for x in xs) / 3 - mean * mean
        self.assertEqual(two_pass, 2 / 3)
        self.assertGreater(abs(shortcut - 2 / 3), 0.1)


class CovarianceTest(unittest.TestCase):
    def test_uncorrelated_but_dependent(self):
        X = {-1: F(1, 3), 0: F(1, 3), 1: F(1, 3)}
        self.assertEqual(E(X, lambda x: x * x ** 2) - E(X) * E(X, lambda x: x * x), 0)
        # P(X = 0, Y = 0) = 1/3, but P(X = 0) P(Y = 0) = 1/9.
        self.assertNotEqual(X[0], X[0] * X[0])

    def test_two_by_two_example(self):
        outcomes = [(x, z) for x in (-1, 1) for z in (-1, 1)]  # each with probability 1/4
        vec = [(x, x + z) for x, z in outcomes]
        R = [[F(sum(v[i] * v[j] for v in vec), 4) for j in range(2)] for i in range(2)]
        self.assertEqual(R, [[1, 1], [1, 2]])
        self.assertEqual(R[0][0] * R[1][1] - R[0][1] ** 2, 1)
        self.assertAlmostEqual(float(R[0][1]) / math.sqrt(R[0][0] * R[1][1]), 1 / math.sqrt(2))

    def test_linear_transformation(self):
        rng = random.Random(7)
        for _ in range(20):
            pts = [(F(rng.randint(-5, 5)), F(rng.randint(-5, 5))) for _ in range(4)]
            w = [F(rng.randint(1, 5)) for _ in range(4)]; w = [x / sum(w) for x in w]
            A = [[F(rng.randint(-3, 3)) for _ in range(2)] for _ in range(3)]
            def cov(vs):
                m = [sum(p * v[i] for p, v in zip(w, vs)) for i in range(len(vs[0]))]
                return [[sum(p * (v[i] - m[i]) * (v[j] - m[j]) for p, v in zip(w, vs)) for j in range(len(m))] for i in range(len(m))]
            R = cov(pts)
            ys = [[sum(A[i][k] * v[k] for k in range(2)) + i for i in range(3)] for v in pts]
            ARAt = [[sum(A[i][k] * R[k][l] * A[j][l] for k in range(2) for l in range(2)) for j in range(3)] for i in range(3)]
            self.assertEqual(cov(ys), ARAt)

    def test_impossible_matrix(self):
        R, a = [[1, 2], [2, 1]], (1, -1)
        self.assertEqual(R[0][0] * R[1][1] - R[0][1] * R[1][0], -3)
        Ra = [sum(R[i][k] * a[k] for k in range(2)) for i in range(2)]
        self.assertEqual(Ra, [-x for x in a])
        self.assertEqual(sum(x * y for x, y in zip(a, Ra)), -2)


class ConditionalProbabilityTest(unittest.TestCase):
    def test_cards(self):
        draws = list(itertools.permutations(range(1, 6), 2))
        self.assertEqual(len(draws), 20)
        first_odd = [d for d in draws if d[0] % 2]
        self.assertEqual(F(sum((a + b) % 2 == 0 for a, b in first_odd), len(first_odd)), F(1, 2))
        self.assertEqual(F(sum((a + b) % 2 == 0 for a, b in draws), 20), F(2, 5))
        self.assertEqual(F(3, 5) * F(2, 4) + F(2, 5) * F(1, 4), F(2, 5))

    def test_pairwise_not_mutual(self):
        omega = [(a, b) for a in 'HT' for b in 'HT']
        P = lambda ev: F(sum(map(ev, omega)), 4)
        A, B, C = (lambda w: w[0] == 'H'), (lambda w: w[1] == 'H'), (lambda w: w[0] == w[1])
        for X, Y in ((A, B), (A, C), (B, C)):
            self.assertEqual(P(lambda w: X(w) and Y(w)), P(X) * P(Y))
        self.assertEqual(P(lambda w: A(w) and B(w) and C(w)), F(1, 4))
        self.assertNotEqual(F(1, 4), P(A) * P(B) * P(C))

    def test_total_probability_and_complement(self):
        rng = random.Random(33)
        for _ in range(50):
            n = 12
            w = [F(rng.randint(1, 9)) for _ in range(n)]; p = [x / sum(w) for x in w]
            A = {i for i in range(n) if rng.random() < 0.5}
            part = [rng.randrange(3) for _ in range(n)]
            P = lambda S: sum(p[i] for i in S)
            blocks = [{i for i in range(n) if part[i] == k} for k in range(3)]
            blocks = [b for b in blocks if b]
            self.assertEqual(sum(P(A & b) / P(b) * P(b) for b in blocks), P(A))
        # Independence passes to complements.
        pa, pb = F(2, 7), F(3, 5)
        self.assertEqual(pa - pa * pb, pa * (1 - pb))


class TotalVarianceTest(unittest.TestCase):
    def test_mixture_exact(self):
        px, means, variances = {0: F(3, 4), 1: F(1, 4)}, {0: 0, 1: 4}, {0: 1, 1: 9}
        EY = E(px, lambda x: means[x])
        self.assertEqual(EY, 1)
        within = E(px, lambda x: variances[x])
        between = E(px, lambda x: means[x] ** 2) - EY ** 2
        self.assertEqual((within, between, within + between), (3, 3, 6))

    def test_gaussian_mixture_integral(self):
        f = lambda y: 0.75 * gauss_pdf(y, 0, 1) + 0.25 * gauss_pdf(y, 4, 3)
        self.assertAlmostEqual(simpson(f, -40, 40), 1, places=9)
        self.assertAlmostEqual(simpson(lambda y: (y - 1) ** 2 * f(y), -40, 40), 6, places=8)

    def test_random_joint(self):
        rng = random.Random(5)
        for _ in range(30):
            joint = {(rng.randrange(3), F(rng.randint(-6, 6))): F(rng.randint(1, 9)) for _ in range(8)}
            tot = sum(joint.values()); joint = {k: v / tot for k, v in joint.items()}
            EY = sum(p * y for (x, y), p in joint.items())
            VarY = sum(p * y * y for (x, y), p in joint.items()) - EY ** 2
            within = between = 0
            for x in {k[0] for k in joint}:
                px = sum(p for (a, _), p in joint.items() if a == x)
                m = sum(p * y for (a, y), p in joint.items() if a == x) / px
                v = sum(p * y * y for (a, y), p in joint.items() if a == x) / px - m * m
                within += px * v; between += px * m * m
            self.assertEqual(within + between - EY ** 2, VarY)

    def test_signal_plus_noise(self):
        X, N = {-1: F(1, 2), 3: F(1, 2)}, {-2: F(1, 4), 0: F(1, 2), 2: F(1, 4)}
        Y = {}
        for x, p in X.items():
            for n, q in N.items():
                Y[x + n] = Y.get(x + n, 0) + p * q
        var = lambda d: E(d, lambda v: v * v) - E(d) ** 2
        self.assertEqual(var(Y), var(X) + var(N))


class GaussianMomentsTest(unittest.TestCase):
    def test_moments_by_quadrature(self):
        for s in (0.5, 1.0, 2.0):
            for n in range(9):
                num = simpson(lambda x: x ** n * gauss_pdf(x, 0, s), -14 * s, 14 * s)
                exact = 0 if n % 2 else math.prod(range(n - 1, 0, -2)) * s ** n
                self.assertAlmostEqual(num, exact, delta=1e-8 * max(1, exact), msg=(s, n))
            self.assertAlmostEqual(simpson(lambda x: abs(x) * gauss_pdf(x, 0, s), -14 * s, 14 * s), s * math.sqrt(2 / math.pi), places=8)

    def test_recursion_and_closed_form(self):
        m = [F(1), F(0)]
        for n in range(1, 12):
            m.append(n * m[n - 1])  # sigma = 1: E[X^(n+1)] = n E[X^(n-1)]
        for k in range(6):
            self.assertEqual(m[2 * k], F(math.factorial(2 * k), 2 ** k * math.factorial(k)))
            self.assertEqual(m[2 * k + 1], 0)
        self.assertEqual(m[8], 105)
        self.assertEqual((3 * 2 ** 4, 15 * 2 ** 6), (48, 960))

    def test_noncentral(self):
        mu, s = 1.5, 0.7
        for n, exact in ((2, mu ** 2 + s ** 2), (4, mu ** 4 + 6 * mu ** 2 * s ** 2 + 3 * s ** 4)):
            self.assertAlmostEqual(simpson(lambda x: x ** n * gauss_pdf(x, mu, s), mu - 12 * s, mu + 12 * s), exact, places=9)

    def test_isserlis_monte_carlo(self):
        rng = random.Random(630)
        A = [[rng.gauss(0, 1) for _ in range(4)] for _ in range(4)]
        R = [[sum(A[i][k] * A[j][k] for k in range(4)) for j in range(4)] for i in range(4)]
        pred = R[0][1] * R[2][3] + R[0][2] * R[1][3] + R[0][3] * R[1][2]
        N, acc, acc2 = 200000, 0.0, 0.0
        for _ in range(N):
            z = [rng.gauss(0, 1) for _ in range(4)]
            x = [sum(A[i][k] * z[k] for k in range(4)) for i in range(4)]
            v = x[0] * x[1] * x[2] * x[3]; acc += v; acc2 += v * v
        mean = acc / N; se = math.sqrt((acc2 / N - mean ** 2) / N)
        self.assertLess(abs(mean - pred), 4 * se)

    def test_correlated_squares(self):
        for rho in (0.0, 0.3, -0.8):
            # Exact: X = Z1, Y = rho Z1 + sqrt(1 - rho^2) Z2; E[X^2 Y^2] = rho^2 E[Z^4] + (1 - rho^2) = 1 + 2 rho^2.
            self.assertAlmostEqual(rho ** 2 * 3 + (1 - rho ** 2), 1 + 2 * rho ** 2)

    def test_sign_flip_counterexample(self):
        # Y = S X with S = +-1: E[XY] = E[S] E[X^2] = 0, but X^2 Y^2 = X^4.
        self.assertEqual(F(1, 2) * 1 + F(1, 2) * -1, 0)
        e4 = simpson(lambda x: x ** 4 * gauss_pdf(x), -14, 14)
        self.assertAlmostEqual(e4, 3, places=9)
        self.assertNotAlmostEqual(e4, 1, places=1)


class MgfTest(unittest.TestCase):
    @staticmethod
    def deriv(f, n, h=1e-3):
        if n == 1:
            return (f(h) - f(-h)) / (2 * h)
        return (f(h) - 2 * f(0) + f(-h)) / (h * h)

    def test_moments_from_derivatives(self):
        mu, s2 = 0.4, 2.5
        g = lambda t: math.exp(mu * t + s2 * t * t / 2)
        self.assertAlmostEqual(self.deriv(g, 1), mu, places=4)
        self.assertAlmostEqual(self.deriv(g, 2), mu * mu + s2, places=4)
        lam = 3.0
        ex = lambda t: lam / (lam - t)
        self.assertAlmostEqual(self.deriv(ex, 1), 1 / lam, places=4)
        self.assertAlmostEqual(self.deriv(ex, 2), 2 / lam ** 2, places=4)
        q = lambda t: math.exp(2 * t + 3 * t * t)
        self.assertAlmostEqual(self.deriv(q, 1), 2, places=4)
        self.assertAlmostEqual(self.deriv(q, 2), 10, places=4)
        po = lambda t: math.exp(lam * (math.exp(t) - 1))
        self.assertAlmostEqual(self.deriv(po, 2) - self.deriv(po, 1) ** 2, lam, places=4)

    def test_exponential_mgf_by_quadrature(self):
        lam = 2.0
        for t in (-1.0, 0.5, 1.5):
            num = simpson(lambda x: math.exp(t * x) * lam * math.exp(-lam * x), 0, 60, 40000)
            self.assertAlmostEqual(num, lam / (lam - t), places=6)
        for n in range(6):
            num = simpson(lambda x: x ** n * lam * math.exp(-lam * x), 0, 60, 40000)
            self.assertAlmostEqual(num, math.factorial(n) / lam ** n, places=6)

    def test_poisson_sum(self):
        # e^-2 e^-3 = e^-5 cancels, so compare the remaining coefficients exactly.
        for n in range(15):
            conv = sum(F(2 ** k, math.factorial(k)) * F(3 ** (n - k), math.factorial(n - k)) for k in range(n + 1))
            self.assertEqual(conv, F(5 ** n, math.factorial(n)))

    def test_lognormal_has_no_mgf(self):
        # Integrand of E[exp(t e^Z)] against the standard normal density grows without bound.
        t = 0.01
        logs = [t * math.exp(z) - z * z / 2 for z in (8, 10, 12)]
        self.assertTrue(logs[0] < logs[1] < logs[2] and logs[2] > 1000)
        # Every moment exists: E[(e^Z)^n] = e^(n^2/2).
        for n in range(1, 4):
            self.assertAlmostEqual(simpson(lambda z: math.exp(n * z) * gauss_pdf(z), -20, 30, 20000), math.exp(n * n / 2), delta=1e-6 * math.exp(n * n / 2))


if __name__ == '__main__':
    unittest.main()
