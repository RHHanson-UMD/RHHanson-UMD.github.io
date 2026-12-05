"""Independent numeric checks for the signals and random-process concept records (batch E, #33).

Pure standard library: exact Fraction or complex arithmetic where possible, Simpson quadrature,
direct series summation or fixed-seed Monte Carlo otherwise. Each test mirrors a formula,
worked example or counterexample stated in content/math-concepts.json.
"""
import cmath
import itertools
import json
import math
import random
import unittest
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDS = ['fourier-transform', 'parseval-theorem', 'z-transform', 'sampling-aliasing', 'correlation',
       'random-processes', 'autocorrelation', 'power-spectral-density', 'least-squares']


def dft(x):
    N = len(x)
    return [sum(x[n] * cmath.exp(-2j * math.pi * k * n / N) for n in range(N)) for k in range(N)]


def idft(X):
    N = len(X)
    return [sum(X[k] * cmath.exp(2j * math.pi * k * n / N) for k in range(N)) / N for n in range(N)]


def dtft(x, w, n0=0):
    return sum(v * cmath.exp(-1j * w * (n0 + n)) for n, v in enumerate(x))


def conv(x, h):
    y = [0] * (len(x) + len(h) - 1)
    for i, a in enumerate(x):
        for k, b in enumerate(h):
            y[i + k] += a * b
    return y


def simpson(f, a, b, n=4000):
    h = (b - a) / n
    return h / 3 * (f(a) + f(b) + sum((4 if i % 2 else 2) * f(a + i * h) for i in range(1, n)))


def close(a, b, tol=1e-9):
    return all(abs(p - q) < tol for p, q in zip(a, b)) and len(a) == len(b)


def det3(m):
    return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))


def toeplitz(r):
    return [[r[abs(i - j)] for j in range(len(r))] for i in range(len(r))]


def is_psd_by_minors(m):
    n = len(m)
    sub = lambda idx: [[m[i][j] for j in idx] for i in idx]
    dets = {1: lambda a: a[0][0], 2: lambda a: a[0][0] * a[1][1] - a[0][1] * a[1][0], 3: det3}
    return all(dets[len(s)](sub(s)) >= 0 for k in range(1, n + 1) for s in itertools.combinations(range(n), k))


class CatalogTest(unittest.TestCase):
    def test_records_and_extensions(self):
        data = json.loads((ROOT / 'content/math-concepts.json').read_text(encoding='utf-8'))
        by_id = {c['id']: c for c in data['concepts']}
        for cid in IDS:
            c = by_id[cid]
            self.assertEqual((c['publication_status'], c['verification_status']), ('draft', 'cross_checked'), cid)
            self.assertIsNone(c['demo']); self.assertIsNone(c['engine'])
            for rel in c['relationships']:
                self.assertNotEqual(by_id[rel['target']]['publication_status'], 'planned', f'{cid} -> {rel["target"]}')
        # The two published demo pages keep their demos while gaining text.
        self.assertEqual(by_id['discrete-convolution']['demo'], 'convolution')
        self.assertEqual(by_id['orthogonal-projection']['demo'], 'projection')
        self.assertIn('mod N', by_id['discrete-convolution']['formula'])
        self.assertIn('P = A(AᵀA)^{−1}Aᵀ', by_id['orthogonal-projection']['formula'])


class FourierTest(unittest.TestCase):
    def test_example_and_dtft_samples(self):
        X = dft([1, 1, 0, 0])
        self.assertTrue(close(X, [2, 1 - 1j, 0, 1 + 1j]))
        self.assertTrue(close(X, [1 + cmath.exp(-1j * w) for w in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]))

    def test_round_trip_and_zero_padding(self):
        rng = random.Random(41)
        for N in (1, 2, 5, 8, 13):
            x = [complex(rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(N)]
            self.assertTrue(close(idft(dft(x)), x))
            self.assertTrue(close(dft(x), [dtft(x, 2 * math.pi * k / N) for k in range(N)]))
            # Zero-padding to 4N samples the same DTFT on a finer grid.
            Xp = dft(x + [0] * (3 * N))
            self.assertTrue(close(Xp, [dtft(x, 2 * math.pi * k / (4 * N)) for k in range(4 * N)]))
            self.assertTrue(close(Xp[::4], dft(x)))

    def test_constant_sequence(self):
        for N in (3, 4, 7):
            self.assertTrue(close(dft([1] * N), [N] + [0] * (N - 1)))

    def test_gaussian_ctft(self):
        for W in (0.0, 0.7, 2.0, 3.5):
            re = simpson(lambda t: math.exp(-t * t / 2) * math.cos(W * t), -30, 30)
            im = simpson(lambda t: -math.exp(-t * t / 2) * math.sin(W * t), -30, 30)
            self.assertAlmostEqual(re, math.sqrt(2 * math.pi) * math.exp(-W * W / 2), places=10)
            self.assertAlmostEqual(im, 0, places=12)


class ParsevalTest(unittest.TestCase):
    def test_dft_forms(self):
        rng = random.Random(42)
        for N in (1, 4, 9, 16):
            x = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(N)]
            y = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(N)]
            X, Y = dft(x), dft(y)
            self.assertAlmostEqual(sum(abs(v) ** 2 for v in x), sum(abs(v) ** 2 for v in X) / N, places=9)
            ip = sum(a * b.conjugate() for a, b in zip(x, y)); IP = sum(a * b.conjugate() for a, b in zip(X, Y)) / N
            self.assertAlmostEqual(abs(ip - IP), 0, places=9)

    def test_examples(self):
        X = dft([1, 1, 0, 0])
        self.assertAlmostEqual(sum(abs(v) ** 2 for v in X) / 4, 2, places=12)
        self.assertAlmostEqual(simpson(lambda w: abs(1 + cmath.exp(-1j * w)) ** 2, -math.pi, math.pi) / (2 * math.pi), 2, places=10)
        self.assertEqual(F(8 * 16, 8), 16)


class ZTransformTest(unittest.TestCase):
    def test_causal_and_anticausal(self):
        a = 0.5
        closed = lambda z: 1 / (1 - a / z)
        for z in (1, 0.8j, -2, 0.6 + 0.6j):
            self.assertAlmostEqual(abs(sum(a ** n * z ** -n for n in range(400)) - closed(z)), 0, places=10)
        for z in (0.25, -0.1j, 0.3 - 0.2j):
            self.assertAlmostEqual(abs(sum(-(a ** -m) * z ** m for m in range(1, 400)) - closed(z)), 0, places=10)
        # Inside |z| < |a| the causal series diverges: its terms grow.
        self.assertGreater(abs(a ** 60 * 0.25 ** -60), 1e15)
        self.assertEqual(sum(F(1, 2) ** n for n in range(60)) + F(1, 2) ** 59, 2)

    def test_inverse_filter(self):
        h = [F(1, 2) ** n for n in range(20)]
        self.assertEqual(conv([1, F(-1, 2)], h)[:20], [1] + [0] * 19)

    def test_convolution_product(self):
        rng = random.Random(43)
        for _ in range(20):
            x = [rng.randint(-4, 4) for _ in range(rng.randint(1, 5))]
            h = [rng.randint(-4, 4) for _ in range(rng.randint(1, 5))]
            z = complex(rng.uniform(0.5, 2), rng.uniform(-1, 1))
            Z = lambda s: sum(v * z ** -n for n, v in enumerate(s))
            self.assertAlmostEqual(abs(Z(conv(x, h)) - Z(x) * Z(h)), 0, places=9)


class SamplingTest(unittest.TestCase):
    def test_alias_example_and_half_rate(self):
        fs = 10000
        for n in range(200):
            self.assertAlmostEqual(math.cos(2 * math.pi * 7000 * n / fs), math.cos(2 * math.pi * 3000 * n / fs), places=9)
            self.assertAlmostEqual(math.sin(2 * math.pi * (fs / 2) * n / fs), 0, places=9)

    def test_alias_formula_against_brute_force(self):
        apparent = lambda f, fs: abs(f - fs * round(f / fs))
        for fs in (8, 10, 44):
            for f in range(0, 5 * fs):
                if f % (fs / 2) == 0:
                    continue  # exactly at a multiple of fs/2, rounding is ambiguous
                fa = apparent(f, fs)
                self.assertLess(fa, fs / 2)
                for n in range(40):
                    self.assertAlmostEqual(math.cos(2 * math.pi * f * n / fs), math.cos(2 * math.pi * fa * n / fs), places=8)
        self.assertEqual((apparent(11, 8), apparent(7, 10), apparent(4, 10)), (3, 3, 4))

    def test_poisson_summation(self):
        Xc = lambda W: math.sqrt(2 * math.pi) * math.exp(-W * W / 2)
        for T in (0.5, 1.0, 2.0):
            for w in (0.0, 0.4, 1.9):
                lhs = sum(math.exp(-(n * T) ** 2 / 2) * cmath.exp(-1j * w * n) for n in range(-80, 81))
                rhs = sum(Xc((w - 2 * math.pi * k) / T) for k in range(-40, 41)) / T
                self.assertAlmostEqual(abs(lhs - rhs), 0, places=10)


class CorrelationTest(unittest.TestCase):
    @staticmethod
    def xcorr(x, y, lags):
        return [sum(x[n + l] * y[n].conjugate() for n in range(len(y)) if 0 <= n + l < len(x)) for l in lags]

    def test_example(self):
        x, y = [0, 0, 1, 2, 3], [1, 2, 3]
        r = [sum(x[n + l] * y[n] for n in range(3) if 0 <= n + l < 5) for l in range(5)]
        self.assertEqual(r, [3, 8, 14, 8, 3])
        self.assertEqual(max(range(5), key=lambda l: r[l]), 2)

    def test_identities(self):
        rng = random.Random(44)
        for _ in range(20):
            x = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(rng.randint(1, 6))]
            y = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(rng.randint(1, 6))]
            lags = range(-len(y) + 1, len(x))
            r = self.xcorr(x, y, lags)
            # Convolution with the time-reversed conjugate: index shift by len(y) - 1.
            self.assertTrue(close(r, conv(x, [v.conjugate() for v in reversed(y)])))
            ryx = self.xcorr(y, x, [-l for l in lags])
            self.assertTrue(close(ryx, [v.conjugate() for v in r]))
            Ex, Ey = sum(abs(v) ** 2 for v in x), sum(abs(v) ** 2 for v in y)
            self.assertTrue(all(abs(v) <= math.sqrt(Ex * Ey) + 1e-12 for v in r))
            # Correlation theorem with enough zero-padding that nothing wraps.
            N = len(x) + len(y) - 1
            X, Y = dft(x + [0] * (N - len(x))), dft(y + [0] * (N - len(y)))
            rc = [0] * N
            for l, v in zip(lags, r):
                rc[l % N] = v
            self.assertTrue(close(dft(rc), [a * b.conjugate() for a, b in zip(X, Y)], 1e-8))


class RandomProcessTest(unittest.TestCase):
    def test_moving_sum_exact(self):
        # W = +-1 with probability 1/2 (sigma^2 = 1); X[n] = W[n] + W[n-1]; enumerate W[0..3].
        outs = list(itertools.product((-1, 1), repeat=4))
        R = lambda n, k: F(sum((w[n + k] + w[n + k - 1]) * (w[n] + w[n - 1]) for w in outs), len(outs))
        for n in (1, 2):
            self.assertEqual([R(n, k) for k in range(0, 4 - n)], [2, 1, 0][:4 - n])
        self.assertEqual(R(1, 2), 0)

    def test_random_walk_variance(self):
        for n in range(1, 9):
            outs = list(itertools.product((-1, 1), repeat=n))
            self.assertEqual(F(sum(sum(w) ** 2 for w in outs), len(outs)), n)

    def test_wss_not_sss(self):
        sign = {-1: F(1, 2), 1: F(1, 2)}
        self.assertEqual(sum(p * v for v, p in sign.items()), 0)
        self.assertEqual(sum(p * v * v for v, p in sign.items()), 1)
        # Gaussian: mean 0, variance 1 by quadrature, but P(|X| < 1/2) differs from the sign variable's 0.
        g = lambda x: math.exp(-x * x / 2) / math.sqrt(2 * math.pi)
        self.assertAlmostEqual(simpson(lambda x: x * x * g(x), -12, 12), 1, places=10)
        self.assertGreater(simpson(g, -0.5, 0.5), 0.38)

    def test_moving_sum_monte_carlo(self):
        rng = random.Random(45)
        N = 200000
        w = [rng.gauss(0, 1) for _ in range(N + 1)]
        x = [w[n] + w[n - 1] for n in range(1, N + 1)]
        est = [sum(x[n + k] * x[n] for n in range(N - k)) / (N - k) for k in range(4)]
        for e, r in zip(est, (2, 1, 0, 0)):
            self.assertLess(abs(e - r), 0.03)


class AutocorrelationTest(unittest.TestCase):
    def test_ar1_exact_and_simulated(self):
        a, s2 = F(1, 2), 1
        R0 = s2 / (1 - a * a)
        R = [R0]
        for k in range(1, 6):
            R.append(a * R[-1])
        self.assertEqual(R[:3], [F(4, 3), F(2, 3), F(1, 3)])
        self.assertEqual(R0, a * a * R0 + s2)
        self.assertEqual(det3(toeplitz(R[:3])), F(4, 3))
        rng = random.Random(47)
        N, x, prev = 200000, [], 0.0
        for _ in range(N + 1000):
            prev = 0.5 * prev + rng.gauss(0, 1); x.append(prev)
        x = x[1000:]
        for k in range(4):
            self.assertLess(abs(sum(x[n + k] * x[n] for n in range(N - k)) / (N - k) - float(R[k])), 0.03)

    def test_invalid_sequence(self):
        self.assertAlmostEqual(det3(toeplitz([1, 0.9, 0])), -0.62, places=12)

    def test_estimator_counterexample(self):
        x, N = [1, 0, 1], 3
        s = [sum(x[n + k] * x[n] for n in range(N - k)) for k in range(N)]
        unb = [F(s[k], N - k) for k in range(N)]
        bia = [F(s[k], N) for k in range(N)]
        self.assertEqual(unb, [F(2, 3), 0, 1])
        v = (1, 0, -1)
        T = toeplitz(unb)
        self.assertEqual([sum(T[i][j] * v[j] for j in range(3)) for i in range(3)], [F(-1, 3) * c for c in v])
        self.assertFalse(is_psd_by_minors(T))
        self.assertEqual(bia[2], F(1, 3))
        self.assertTrue(is_psd_by_minors(toeplitz(bia)))

    def test_biased_estimate_is_psd(self):
        rng = random.Random(48)
        for _ in range(40):
            N = rng.randint(3, 8)
            x = [F(rng.randint(-5, 5)) for _ in range(N)]
            r = [sum(x[n + k] * x[n] for n in range(N - k)) / N for k in range(3)]
            self.assertTrue(is_psd_by_minors(toeplitz(r)))


class PsdTest(unittest.TestCase):
    def test_recover_autocorrelation(self):
        S_ma = lambda w: 2 * (1 + math.cos(w))
        S_ar = lambda w: 1 / (1 - math.cos(w) + 0.25)
        for S, R in ((S_ma, [2, 1, 0, 0]), (S_ar, [4 / 3 * 0.5 ** k for k in range(4)])):
            for k, r in enumerate(R):
                self.assertAlmostEqual(simpson(lambda w: S(w) * math.cos(w * k), -math.pi, math.pi) / (2 * math.pi), r, places=9)
        self.assertEqual((S_ar(0), round(S_ar(math.pi), 12)), (4.0, round(4 / 9, 12)))
        for w in (0.0, 0.9, 2.5):
            self.assertAlmostEqual(S_ma(w), abs(1 + cmath.exp(-1j * w)) ** 2)
            self.assertAlmostEqual(S_ma(w), 2 + 2 * 1 * math.cos(w))

    def test_filter_rule(self):
        # Output autocorrelation of h * W (white, variance s2) computed directly vs the inverse DTFT of |H|^2 s2.
        h, s2 = [1, -0.5, 0.25], 2
        Ry = {k: s2 * sum(h[i + k] * h[i] for i in range(len(h)) if 0 <= i + k < len(h)) for k in range(-2, 3)}
        H2 = lambda w: abs(sum(c * cmath.exp(-1j * w * n) for n, c in enumerate(h))) ** 2
        for k, r in Ry.items():
            self.assertAlmostEqual(simpson(lambda w: s2 * H2(w) * math.cos(w * k), -math.pi, math.pi) / (2 * math.pi), r, places=9)
        Hq = lambda w: abs(1 + cmath.exp(-1j * w)) ** 2
        self.assertAlmostEqual(2 * Hq(0), 8); self.assertAlmostEqual(2 * Hq(math.pi), 0)

    def test_periodogram_not_consistent(self):
        rng = random.Random(49)
        def var_at_quarter(N, reps=300):
            vals = []
            for _ in range(reps):
                x = [rng.gauss(0, 1) for _ in range(N)]
                c = sum(v * (1, -1j, -1, 1j)[n % 4] for n, v in enumerate(x))  # e^{-j(pi/2)n}
                vals.append(abs(c) ** 2 / N)
            m = sum(vals) / reps
            return m, sum((v - m) ** 2 for v in vals) / (reps - 1)
        for N in (64, 1024):
            m, v = var_at_quarter(N)
            self.assertLess(abs(m - 1), 0.2)
            self.assertGreater(v, 0.6)
            self.assertLess(v, 1.5)


class LeastSquaresTest(unittest.TestCase):
    @staticmethod
    def solve_normal(A, y):
        n = len(A[0])
        M = [[sum(A[r][i] * A[r][j] for r in range(len(A))) for j in range(n)] + [sum(A[r][i] * y[r] for r in range(len(A)))] for i in range(n)]
        for c in range(n):
            p = next(r for r in range(c, n) if M[r][c] != 0); M[c], M[p] = M[p], M[c]
            M[c] = [v / M[c][c] for v in M[c]]
            for r in range(n):
                if r != c:
                    M[r] = [a - M[r][c] * b for a, b in zip(M[r], M[c])]
        return [M[i][n] for i in range(n)]

    @staticmethod
    def solve_qr(A, y):
        m, n = len(A), len(A[0])
        Q, Rm = [], [[0.0] * n for _ in range(n)]
        for j in range(n):
            v = [A[r][j] for r in range(m)]
            for i, q in enumerate(Q):
                Rm[i][j] = sum(a * b for a, b in zip(q, v))  # modified Gram-Schmidt: project the updated v
                v = [a - Rm[i][j] * b for a, b in zip(v, q)]
            Rm[j][j] = math.sqrt(sum(a * a for a in v)); Q.append([a / Rm[j][j] for a in v])
        b, w = [], list(y)  # apply the same sequential projections to y (stable MGS least squares)
        for q in Q:
            b.append(sum(a * c for a, c in zip(q, w))); w = [a - b[-1] * c for a, c in zip(w, q)]
        x = [0.0] * n
        for i in reversed(range(n)):
            x[i] = (b[i] - sum(Rm[i][k] * x[k] for k in range(i + 1, n))) / Rm[i][i]
        return x

    def test_line_fit(self):
        A, y = [[F(1), F(0)], [F(1), F(1)], [F(1), F(2)]], [F(1), F(2), F(2)]
        x = self.solve_normal(A, y)
        self.assertEqual(x, [F(7, 6), F(1, 2)])
        r = [yi - (row[0] * x[0] + row[1] * x[1]) for row, yi in zip(A, y)]
        self.assertEqual(r, [F(-1, 6), F(1, 3), F(-1, 6)])
        self.assertEqual((sum(r), sum(t * ri for t, ri in zip((0, 1, 2), r))), (0, 0))
        fit = [row[0] * x[0] + row[1] * x[1] for row in A]
        self.assertEqual(sum(a * b for a, b in zip(fit, r)), 0)
        self.assertEqual(sum(v * v for v in y), sum(v * v for v in fit) + sum(v * v for v in r))

    def test_normal_vs_qr(self):
        rng = random.Random(50)
        for _ in range(20):
            m, n = rng.randint(3, 7), rng.randint(1, 3)
            A = [[rng.gauss(0, 1) for _ in range(n)] for _ in range(m)]
            y = [rng.gauss(0, 1) for _ in range(m)]
            self.assertTrue(close(self.solve_normal(A, y), self.solve_qr(A, y), 1e-9))

    def test_lauchli_pitfall(self):
        eps = 1e-8
        self.assertEqual(1 + eps * eps, 1.0)
        AtA = [[1 + eps * eps, 1.0], [1.0, 1 + eps * eps]]
        self.assertEqual(AtA[0][0] * AtA[1][1] - AtA[0][1] * AtA[1][0], 0.0)
        A, y = [[1.0, 1.0], [eps, 0.0], [0.0, eps]], [2.0, eps, eps]  # exact solution (1, 1)
        self.assertTrue(close(self.solve_qr(A, y), [1.0, 1.0], 1e-6))


class ExtensionTest(unittest.TestCase):
    def test_circular_convolution(self):
        x, h = [1, 2, 3], [1, -1]
        circ = lambda a, b, N: [sum(a[k] * b[(n - k) % N] for k in range(N)) for n in range(N)]
        pad = lambda s, N: s + [0] * (N - len(s))
        self.assertEqual(circ(x, pad(h, 3), 3), [-2, 1, 1])
        self.assertEqual(circ(pad(x, 4), pad(h, 4), 4), [1, 1, 1, -3])
        self.assertEqual(conv(x, h), [1, 1, 1, -3])
        X, H = dft(x), dft(pad(h, 3))
        self.assertTrue(close(idft([a * b for a, b in zip(X, H)]), [-2, 1, 1]))

    def test_projection_matrix(self):
        rng = random.Random(51)
        for _ in range(20):
            A = [[F(rng.randint(-4, 4)) for _ in range(2)] for _ in range(4)]
            G = [[sum(A[r][i] * A[r][j] for r in range(4)) for j in range(2)] for i in range(2)]
            d = G[0][0] * G[1][1] - G[0][1] * G[1][0]
            if d == 0:
                continue
            Gi = [[G[1][1] / d, -G[0][1] / d], [-G[1][0] / d, G[0][0] / d]]
            P = [[sum(A[i][a] * Gi[a][b] * A[j][b] for a in range(2) for b in range(2)) for j in range(4)] for i in range(4)]
            PP = [[sum(P[i][k] * P[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
            self.assertEqual(PP, P)
            self.assertEqual(P, [list(r) for r in zip(*P)])
            u = [F(rng.randint(-9, 9)) for _ in range(4)]
            res = [u[i] - sum(P[i][k] * u[k] for k in range(4)) for i in range(4)]
            for c in range(2):
                self.assertEqual(sum(A[r][c] * res[r] for r in range(4)), 0)
        # Oblique projection: idempotent but not symmetric, and its residual is not perpendicular.
        P = [[1, 1], [0, 0]]
        self.assertEqual([[sum(P[i][k] * P[k][j] for k in range(2)) for j in range(2)] for i in range(2)], P)
        u = (0, 1); Pu = (1, 0); r = (u[0] - Pu[0], u[1] - Pu[1])
        self.assertNotEqual(r[0] * Pu[0] + r[1] * Pu[1], 0)


if __name__ == '__main__':
    unittest.main()
