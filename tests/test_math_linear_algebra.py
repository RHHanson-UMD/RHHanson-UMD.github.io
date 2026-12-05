"""Independent numeric checks for the complex-number and linear-algebra concept records (batch C).

Pure standard library: exact Fraction arithmetic where possible, fixed-seed random fixtures otherwise.
Each test mirrors a formula, worked example or counterexample stated in content/math-concepts.json.
"""
import cmath
import math
import random
import unittest
from fractions import Fraction as F


# ---------- small exact matrix helpers ----------
def mat(rows):
    return [[F(x) for x in r] for r in rows]


def mul(a, b):
    assert len(a[0]) == len(b)
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]


def T(a):
    return [list(r) for r in zip(*a)]


def H(a):
    return [[x.conjugate() if isinstance(x, complex) else x for x in r] for r in zip(*a)]


def eye(n):
    return [[F(int(i == j)) for j in range(n)] for i in range(n)]


def add(a, b, s=1):
    return [[x + s * y for x, y in zip(r, q)] for r, q in zip(a, b)]


def det(a):
    n = len(a)
    if n == 1:
        return a[0][0]
    return sum((-1) ** j * a[0][j] * det([r[:j] + r[j + 1:] for r in a[1:]]) for j in range(n))


def inv(a):
    n = len(a)
    m = [list(r) + e for r, e in zip(a, eye(n))]
    for c in range(n):
        p = next(r for r in range(c, n) if m[r][c] != 0)
        m[c], m[p] = m[p], m[c]
        piv = m[c][c]
        m[c] = [x / piv for x in m[c]]
        for r in range(n):
            if r != c and m[r][c] != 0:
                f = m[r][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [r[n:] for r in m]


def rank(a):
    m = [list(r) for r in a]
    rk, rows, cols = 0, len(m), len(m[0])
    for c in range(cols):
        p = next((r for r in range(rk, rows) if m[r][c] != 0), None)
        if p is None:
            continue
        m[rk], m[p] = m[p], m[rk]
        for r in range(rows):
            if r != rk and m[r][c] != 0:
                f = m[r][c] / m[rk][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[rk])]
        rk += 1
    return rk


def rand_mat(rng, n, m=None, lo=-5, hi=5):
    return [[F(rng.randint(lo, hi)) for _ in range(m or n)] for _ in range(n)]


def rand_invertible(rng, n):
    while True:
        a = rand_mat(rng, n)
        if det(a) != 0:
            return a


def block(a, b, c, d):
    return [ra + rb for ra, rb in zip(a, b)] + [rc + rd for rc, rd in zip(c, d)]


class ComplexArithmetic(unittest.TestCase):
    def test_conjugate_modulus_reciprocal_example(self):
        z = complex(3, -4)
        self.assertEqual(z.conjugate(), complex(3, 4))
        self.assertEqual(abs(z), 5)
        self.assertAlmostEqual(1 / z, complex(0.12, 0.16))
        self.assertAlmostEqual(z * (z.conjugate() / abs(z) ** 2), 1)
        for a in range(-4, 5):
            for b in range(-4, 5):
                w = complex(a, b)
                self.assertEqual((w * w.conjugate()).real, a * a + b * b)

    def test_powers_of_i_cycle(self):
        cycle = [1, 1j, -1, -1j]
        for n in range(-8, 9):
            self.assertAlmostEqual(1j ** n, cycle[n % 4])
        self.assertAlmostEqual(1j ** 2027, -1j)
        self.assertAlmostEqual(1j ** -3, 1j)
        self.assertAlmostEqual(1 / 1j, -1j)

    def test_polar_multiplication_and_de_moivre(self):
        for r1, t1, r2, t2 in [(2, 0.3, 3, 1.1), (0.5, -2.0, 4, 2.5), (1, math.pi, 1, math.pi / 2)]:
            z1, z2 = cmath.rect(r1, t1), cmath.rect(r2, t2)
            self.assertAlmostEqual(z1 * z2, cmath.rect(r1 * r2, t1 + t2))
            for n in (-3, 0, 5):
                self.assertAlmostEqual(z1 ** n, cmath.rect(r1 ** n, n * t1))

    def test_quadrant_pitfall(self):
        z = complex(-1, -1)
        self.assertAlmostEqual(cmath.phase(z), -3 * math.pi / 4)
        self.assertNotAlmostEqual(math.atan(z.imag / z.real), cmath.phase(z))


class RootsOfUnity(unittest.TestCase):
    def test_orthogonality(self):
        for m in range(1, 9):
            w = cmath.exp(-2j * math.pi / m)
            for r in range(-10, 11):
                s = sum(w ** (k * r) for k in range(m))
                self.assertAlmostEqual(s, m if r % m == 0 else 0, places=9)

    def test_examples(self):
        w4 = cmath.exp(-2j * math.pi / 4)
        self.assertAlmostEqual(w4, -1j)
        w6 = cmath.exp(-2j * math.pi / 6)
        self.assertAlmostEqual(sum(w6 ** (3 * k) for k in range(6)), 0)

    def test_dirichlet_closed_form(self):
        def direct(m, om):
            return sum(cmath.exp(-1j * om * n) for n in range(m))

        def closed(m, om):
            return cmath.exp(-1j * om * (m - 1) / 2) * math.sin(m * om / 2) / math.sin(om / 2)

        self.assertAlmostEqual(direct(3, math.pi / 2), -1j)
        self.assertAlmostEqual(closed(3, math.pi / 2), -1j)
        for m in range(1, 10):
            for k in range(1, 50):
                om = -7 + 0.2857 * k
                if abs(math.sin(om / 2)) < 1e-9:
                    continue
                self.assertAlmostEqual(direct(m, om), closed(m, om), places=9)
            self.assertAlmostEqual(direct(m, 2 * math.pi), m)


class VectorsMatrices(unittest.TestCase):
    def test_example_and_noncommutativity(self):
        a, b = mat([[1, 2], [0, 1]]), mat([[0, 1], [1, 0]])
        self.assertEqual(mul(a, b), mat([[2, 1], [1, 0]]))
        self.assertEqual(mul(b, a), mat([[0, 1], [1, 2]]))
        self.assertEqual(T(mul(a, b)), mul(T(b), T(a)))
        self.assertNotEqual(T(mul(a, b)), mul(T(a), T(b)))

    def test_reverse_order_rules(self):
        rng = random.Random(620)
        for _ in range(20):
            a, b = rand_mat(rng, 2, 3), rand_mat(rng, 3, 4)
            self.assertEqual(T(mul(a, b)), mul(T(b), T(a)))
            p, q = rand_invertible(rng, 3), rand_invertible(rng, 3)
            self.assertEqual(inv(mul(p, q)), mul(inv(q), inv(p)))
            self.assertEqual(mul(p, eye(3)), p)
        ca = [[complex(rng.randint(-3, 3), rng.randint(-3, 3)) for _ in range(3)] for _ in range(2)]
        cb = [[complex(rng.randint(-3, 3), rng.randint(-3, 3)) for _ in range(2)] for _ in range(3)]
        self.assertEqual(H(mul(ca, cb)), mul(H(cb), H(ca)))


class Determinants(unittest.TestCase):
    def test_two_by_two_example(self):
        a = mat([[4, 7], [2, 6]])
        self.assertEqual(det(a), 10)
        formula = [[F(6, 10), F(-7, 10)], [F(-2, 10), F(4, 10)]]
        self.assertEqual(inv(a), formula)
        self.assertEqual(mul(a, formula), eye(2))

    def test_rules(self):
        rng = random.Random(630)
        for _ in range(15):
            a, b = rand_invertible(rng, 3), rand_mat(rng, 3)
            self.assertEqual(det(mul(a, b)), det(a) * det(b))
            self.assertEqual(det(T(a)), det(a))
            self.assertEqual(det(inv(a)), 1 / det(a))
            self.assertEqual(det([[3 * x for x in r] for r in a]), 27 * det(a))

    def test_not_additive(self):
        self.assertEqual(det(add(eye(2), eye(2))), 4)
        self.assertNotEqual(det(add(eye(2), eye(2))), det(eye(2)) + det(eye(2)))

    def test_rank_of_bbt(self):
        b = mat([[1, 2], [2, 4]])
        self.assertEqual(mul(b, T(b)), mat([[5, 10], [10, 20]]))
        self.assertEqual(rank(mul(b, T(b))), rank(b))
        rng = random.Random(641)
        for _ in range(20):
            m, n = rng.randint(1, 4), rng.randint(1, 4)
            c = rand_mat(rng, m, n, -2, 2)
            self.assertEqual(rank(mul(c, T(c))), rank(c))


class Transformations(unittest.TestCase):
    @staticmethod
    def shoelace(pts):
        return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))) / 2

    def test_area_scaling(self):
        square = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for a in ([[1, 1], [0, 1]], [[2, 0], [0, 3]], [[0, -1], [1, 0]], [[1, 0], [0, -1]], [[2, 5], [1, -3]]):
            img = [(a[0][0] * x + a[0][1] * y, a[1][0] * x + a[1][1] * y) for x, y in square]
            self.assertEqual(self.shoelace(img), abs(det(mat(a))))
        shear = [[1, 1], [0, 1]]
        self.assertEqual([(shear[0][0] * x + shear[0][1] * y, y) for x, y in square], [(0, 0), (1, 0), (2, 1), (1, 1)])

    def test_composition_order(self):
        r, d = mat([[0, -1], [1, 0]]), mat([[2, 0], [0, 1]])
        self.assertEqual(mul(d, r), mat([[0, -2], [1, 0]]))
        self.assertEqual(mul(r, d), mat([[0, -1], [2, 0]]))
        e1 = mat([[1], [0]])
        self.assertEqual(mul(mul(d, r), e1), mat([[0], [1]]))
        self.assertEqual(mul(mul(r, d), e1), mat([[0], [2]]))

    def test_rotation_group(self):
        def rot(t):
            return [[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]
        for a, b in [(0.3, 0.9), (-1.2, 2.5)]:
            lhs = [[sum(rot(a)[i][k] * rot(b)[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
            for i in range(2):
                for j in range(2):
                    self.assertAlmostEqual(lhs[i][j], rot(a + b)[i][j])


class Eigen(unittest.TestCase):
    def test_example(self):
        a = mat([[2, 1], [1, 2]])
        for lam, v in ((3, [[1], [1]]), (1, [[1], [-1]])):
            self.assertEqual(mul(a, mat(v)), [[lam * x[0]] for x in mat(v)])
        self.assertEqual(det(add(a, [[3 * x for x in r] for r in eye(2)], -1)), 0)

    def test_trace_det_random(self):
        rng = random.Random(7)
        for _ in range(50):
            a, b, c, d = (rng.uniform(-5, 5) for _ in range(4))
            tr, dt = a + d, a * d - b * c
            disc = cmath.sqrt(tr * tr - 4 * dt)
            l1, l2 = (tr + disc) / 2, (tr - disc) / 2
            self.assertAlmostEqual(l1 + l2, tr)
            self.assertAlmostEqual(l1 * l2, dt)
            for lam in (l1, l2):
                self.assertAlmostEqual((a - lam) * (d - lam) - b * c, 0, places=7)

    def test_defective_and_rotation(self):
        self.assertEqual(rank(add(mat([[1, 1], [0, 1]]), eye(2), -1)), 1)  # null space of A − I is 1-D
        # 90° rotation: det(A − λI) = λ² + 1, so λ = ±i and no real eigenvalue exists.
        a = [[0, -1], [1, 0]]
        charpoly = lambda lam: (a[0][0] - lam) * (a[1][1] - lam) - a[0][1] * a[1][0]
        self.assertEqual(charpoly(1j), 0)
        self.assertEqual(charpoly(-1j), 0)
        self.assertTrue(all(charpoly(x / 10) > 0 for x in range(-50, 51)))


class BlockWoodbury(unittest.TestCase):
    def test_scalar_block_example(self):
        a, b, c, d = F(4), F(2), F(1), F(3)
        s = a - b * c / d
        self.assertEqual(s, F(10, 3))
        blocks = [[1 / s, -(1 / s) * b / d], [-(1 / d) * c / s, 1 / d + (1 / d) * c * (1 / s) * b / d]]
        self.assertEqual(blocks, [[F(3, 10), F(-1, 5)], [F(-1, 10), F(2, 5)]])
        self.assertEqual(inv(mat([[4, 2], [1, 3]])), blocks)
        self.assertEqual(det(mat([[4, 2], [1, 3]])), d * s)

    def test_block_inverse_random(self):
        rng = random.Random(2026)
        done = 0
        while done < 10:
            p, q = rng.choice([(2, 2), (2, 3), (3, 2)])
            a, b, c = rand_mat(rng, p), rand_mat(rng, p, q), rand_mat(rng, q, p)
            d = rand_invertible(rng, q)
            dinv = inv(d)
            s = add(a, mul(mul(b, dinv), c), -1)
            if det(s) == 0:
                continue
            sinv = inv(s)
            e = sinv
            f = [[-x for x in r] for r in mul(mul(sinv, b), dinv)]
            g = [[-x for x in r] for r in mul(mul(dinv, c), sinv)]
            h = add(dinv, mul(mul(mul(mul(dinv, c), sinv), b), dinv))
            m = block(a, b, c, d)
            self.assertEqual(inv(m), block(e, f, g, h))
            self.assertEqual(det(m), det(d) * det(s))
            done += 1

    def test_woodbury_and_sherman_morrison(self):
        rng = random.Random(99)
        done = 0
        while done < 10:
            n, k = 4, rng.choice([1, 2])
            a, b, c, d = rand_invertible(rng, n), rand_mat(rng, n, k), rand_mat(rng, k, n), rand_invertible(rng, k)
            lhs_m = add(a, mul(mul(b, inv(d)), c))
            inner = add(d, mul(mul(c, inv(a)), b))
            if det(lhs_m) == 0 or det(inner) == 0:
                continue
            ainv = inv(a)
            rhs = add(ainv, mul(mul(mul(mul(ainv, b), inv(inner)), c), ainv), -1)
            self.assertEqual(inv(lhs_m), rhs)
            done += 1
        u = mat([[1], [1]])
        sm = add(eye(2), [[x / 3 for x in r] for r in mul(u, T(u))], -1)
        self.assertEqual(sm, [[F(2, 3), F(-1, 3)], [F(-1, 3), F(2, 3)]])
        self.assertEqual(inv(mat([[2, 1], [1, 2]])), sm)

    def test_singular_despite_invertible_blocks(self):
        self.assertEqual(F(1) - F(1) * F(1) / F(1), 0)
        self.assertEqual(det(mat([[1, 1], [1, 1]])), 0)


class CauchySchwarz(unittest.TestCase):
    @staticmethod
    def ip(x, y):
        return sum(complex(a).conjugate() * b for a, b in zip(x, y))

    def test_example(self):
        x, y = [1, 2, 2], [2, 0, 1]
        self.assertEqual(sum(a * b for a, b in zip(x, y)), 4)
        self.assertLessEqual(4 ** 2, 9 * 5)

    def test_random_and_equality(self):
        rng = random.Random(5)
        for _ in range(200):
            n = rng.randint(1, 6)
            x = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(n)]
            y = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(n)]
            lhs = abs(self.ip(x, y)) ** 2
            rhs = self.ip(x, x).real * self.ip(y, y).real
            self.assertLessEqual(lhs, rhs + 1e-12)
            c = complex(rng.gauss(0, 1), rng.gauss(0, 1))
            z = [c * v for v in x]
            self.assertAlmostEqual(abs(self.ip(x, z)) ** 2, self.ip(x, x).real * self.ip(z, z).real, places=7)

    def test_complex_pitfall_and_pythagoras(self):
        x = [1, 1j]
        self.assertAlmostEqual(sum(a * b for a, b in zip(x, x)), 0)  # xᵀx, not an inner product
        self.assertAlmostEqual(self.ip(x, x), 2)
        x, y = [1, 2, 0], [2, -1, 5]
        self.assertEqual(self.ip(x, y), 0)
        s = [a + b for a, b in zip(x, y)]
        self.assertAlmostEqual(self.ip(s, s).real, self.ip(x, x).real + self.ip(y, y).real)

    def test_correlation_bound(self):
        rng = random.Random(11)
        xs = [rng.gauss(0, 1) for _ in range(2000)]
        ys = [0.6 * x + rng.gauss(0, 1) for x in xs]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        cov = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
        vx = sum((a - mx) ** 2 for a in xs)
        vy = sum((b - my) ** 2 for b in ys)
        self.assertLessEqual(cov * cov, vx * vy)


class QuadraticForms(unittest.TestCase):
    def test_example_exact(self):
        r, p, c = mat([[2, 1], [1, 2]]), mat([[1], [1]]), F(3)
        w = mul(inv(r), p)
        self.assertEqual(w, [[F(1, 3)], [F(1, 3)]])
        f = lambda v: mul(mul(T(v), r), v)[0][0] - 2 * mul(T(v), p)[0][0] + c
        self.assertEqual(f(w), F(7, 3))
        self.assertEqual(c - mul(mul(T(p), inv(r)), p)[0][0], F(7, 3))

    def test_completed_square_and_minimum_random(self):
        rng = random.Random(3)
        for _ in range(20):
            a = rand_mat(rng, 3, 3, -3, 3)
            r = add(mul(T(a), a), eye(3))  # symmetric positive definite
            p = rand_mat(rng, 3, 1)
            c = F(rng.randint(-5, 5))
            ws = mul(inv(r), p)
            f = lambda v: mul(mul(T(v), r), v)[0][0] - 2 * mul(T(v), p)[0][0] + c
            for _ in range(5):
                v = rand_mat(rng, 3, 1)
                diff = add(v, ws, -1)
                completed = mul(mul(T(diff), r), diff)[0][0] + c - mul(mul(T(p), inv(r)), p)[0][0]
                self.assertEqual(f(v), completed)
                self.assertGreaterEqual(f(v), f(ws))

    def test_saddle_unbounded(self):
        r = mat([[1, 0], [0, -1]])
        values = [mul(mul(T(v), r), v)[0][0] for v in (mat([[0], [t]]) for t in (1, 10, 100))]
        self.assertEqual(values, [-1, -100, -10000])


class PositiveSemidefinite(unittest.TestCase):
    def test_example(self):
        r = mat([[4, 2], [2, 3]])
        self.assertEqual(det(r), 8)
        l1, l2 = (7 + math.sqrt(17)) / 2, (7 - math.sqrt(17)) / 2
        self.assertAlmostEqual(l1 + l2, 7)
        self.assertAlmostEqual(l1 * l2, 8)
        self.assertGreater(l2, 0)
        v = mat([[1], [-1]])
        self.assertEqual(mul(mul(T(v), r), v)[0][0], 3)

    def test_counterexamples(self):
        r = mat([[1, 2], [2, 1]])
        v = mat([[1], [-1]])
        self.assertEqual(mul(mul(T(v), r), v)[0][0], -2)
        z = mat([[0, 0], [0, -1]])
        self.assertEqual((z[0][0], det(z)), (0, 0))  # leading minors 0 and 0
        e2 = mat([[0], [1]])
        self.assertEqual(mul(mul(T(e2), z), e2)[0][0], -1)

    def test_factor_and_covariance(self):
        rng = random.Random(17)
        for _ in range(30):
            # Build R = Q diag(λ) Qᵀ from a random rotation and nonnegative λ, then check LLᵀ = R.
            t = rng.uniform(0, math.pi)
            q = [[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]
            lam = [rng.uniform(0, 4), rng.uniform(0, 4)]
            r = [[sum(q[i][k] * lam[k] * q[j][k] for k in range(2)) for j in range(2)] for i in range(2)]
            l_ = [[q[i][k] * math.sqrt(lam[k]) for k in range(2)] for i in range(2)]
            llt = [[sum(l_[i][k] * l_[j][k] for k in range(2)) for j in range(2)] for i in range(2)]
            for i in range(2):
                for j in range(2):
                    self.assertAlmostEqual(llt[i][j], r[i][j])
            self.assertAlmostEqual(r[0][0] * r[1][1] - r[0][1] * r[1][0], lam[0] * lam[1])
        data = [(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(500)]
        data = [(x, 2 * x + 0.1 * y) for x, y in data]
        n = len(data)
        mx = [sum(d[i] for d in data) / n for i in range(2)]
        cov = [[sum((d[i] - mx[i]) * (d[j] - mx[j]) for d in data) / n for j in range(2)] for i in range(2)]
        for _ in range(50):
            v = (rng.gauss(0, 1), rng.gauss(0, 1))
            self.assertGreaterEqual(sum(v[i] * cov[i][j] * v[j] for i in range(2) for j in range(2)), -1e-12)

    def test_singular_covariance(self):
        xs = [F(k) for k in range(-3, 4)]
        pts = [(x, 2 * x) for x in xs]
        n = len(pts)
        m = [sum(p[i] for p in pts) / n for i in range(2)]
        c = [[sum((p[i] - m[i]) * (p[j] - m[j]) for p in pts) / n for j in range(2)] for i in range(2)]
        v = mat([[2], [-1]])
        self.assertEqual(mul(mul(T(v), c), v)[0][0], 0)
        self.assertEqual(det(c), 0)


if __name__ == '__main__':
    unittest.main()
