"""Independent checks for the five #33 coverage gaps, stdlib only.

Finite bilateral sequences have integer dictionary keys and complex values.
Direct DTFT sums are compared with properties applied in a different domain;
frequency integrals use composite Simpson quadrature (2048 even panels).
The fixtures have at most 9 bounded samples, delays ≤4 and modest frequencies;
1e-10 absolute tolerance allows summation/phase roundoff. Here integrands are
finite Fourier polynomials well below the quadrature grid's aliasing limit;
these checks do not establish convergence for arbitrary infinite sequences.
Outer-product ranks use elimination with 1e-10 zero tolerance, not the claimed
rank formula. Integral-complex fixtures also check exact entries and minors.
"""
import cmath
import itertools
import math
import random
import unittest

TOL = 1e-10


def dtft(samples, omega):
    return sum(value*cmath.exp(-1j*omega*n) for n, value in samples.items())


def simpson(function, lower, upper, panels=2048):
    step = (upper-lower)/panels
    return step/3*(function(lower)+function(upper)+sum(
        (4 if i % 2 else 2)*function(lower+i*step) for i in range(1, panels)))


def fixtures(seed, count=4):
    rng = random.Random(seed)
    for _ in range(count):
        yield {n: complex(rng.uniform(-2, 2), rng.uniform(-2, 2)) for n in range(-3, 5)}


def multiply(a, b):
    return [[sum(x*y for x, y in zip(row, column)) for column in zip(*b)] for row in a]


def rank(a):
    matrix = [list(map(complex, row)) for row in a]
    pivot_row = 0
    for column in range(len(matrix[0])):
        pivot = max(range(pivot_row, len(matrix)), key=lambda i: abs(matrix[i][column]), default=None)
        if pivot is None or abs(matrix[pivot][column]) <= TOL:
            continue
        matrix[pivot_row], matrix[pivot] = matrix[pivot], matrix[pivot_row]
        divisor = matrix[pivot_row][column]
        matrix[pivot_row] = [value/divisor for value in matrix[pivot_row]]
        for i in range(len(matrix)):
            if i != pivot_row:
                coefficient = matrix[i][column]
                matrix[i] = [a-coefficient*b for a, b in zip(matrix[i], matrix[pivot_row])]
        pivot_row += 1
    return pivot_row


class ToolboxGapTests(unittest.TestCase):
    def assertComplexClose(self, actual, expected):
        self.assertLessEqual(abs(actual-expected), TOL)

    def assertMatrixClose(self, actual, expected):
        self.assertEqual(len(actual), len(expected))
        for row, target in zip(actual, expected):
            self.assertEqual(len(row), len(target))
            for value, expected_value in zip(row, target):
                self.assertComplexClose(value, expected_value)

    def test_cycles_frequency_pair_and_periods(self):
        for samples in fixtures(3300, 2):
            normalized = lambda f: sum(v*cmath.exp(-2j*math.pi*f*n) for n, v in samples.items())
            for f in (-1.2, -.5, -.23, 0, .25, .5, 1.3):
                self.assertComplexClose(normalized(f), dtft(samples, 2*math.pi*f))
                self.assertComplexClose(normalized(f+1), normalized(f))
                self.assertComplexClose(dtft(samples, 2*math.pi*f+2*math.pi), dtft(samples, 2*math.pi*f))
            for n in range(-5, 7):
                # Numerical inverse in cycles/sample versus the stated sample,
                # including zeros outside support; compare the angular inverse.
                cycles_inverse = simpson(lambda f: normalized(f)*cmath.exp(2j*math.pi*f*n), -.5, .5)
                angular_inverse = simpson(lambda w: dtft(samples, w)*cmath.exp(1j*w*n), -math.pi, math.pi)/(2*math.pi)
                self.assertComplexClose(cycles_inverse, samples.get(n, 0))
                self.assertComplexClose(angular_inverse, cycles_inverse)
        # Physical sampling: evaluate continuous sinusoid at t=n/f_s versus
        # its normalized-frequency and angular sample representations.
        physical, sample_rate = 1200, 8000
        for n in range(-4, 5):
            actual = cmath.exp(2j*math.pi*physical*(n/sample_rate))
            self.assertComplexClose(actual, cmath.exp(2j*math.pi*(physical/sample_rate)*n))

    def test_time_shift_and_modulation(self):
        frequencies = [k*math.pi/7 for k in range(-20, 21)]
        for samples in fixtures(3301):
            for delay in (-4, 0, 3):
                shifted = {n+delay: value for n, value in samples.items()}
                for omega in frequencies:
                    self.assertComplexClose(dtft(shifted, omega), cmath.exp(-1j*omega*delay)*dtft(samples, omega))
            for carrier in (-.9, 0, math.pi/2, math.pi):
                modulated = {n: value*cmath.exp(1j*carrier*n) for n, value in samples.items()}
                cosine_modulated = {n: value*math.cos(carrier*n) for n, value in samples.items()}
                for omega in frequencies:
                    self.assertComplexClose(dtft(modulated, omega), dtft(samples, omega-carrier))
                    self.assertComplexClose(dtft(cosine_modulated, omega),
                                            .5*(dtft(samples, omega-carrier)+dtft(samples, omega+carrier)))

    def test_combined_shift_modulation_example(self):
        original = {0: 2, 1: -1}
        delay, carrier = 2, math.pi/3
        output = {n+delay: value*cmath.exp(1j*carrier*(n+delay)) for n, value in original.items()}
        self.assertComplexClose(output[2], -1+1j*math.sqrt(3))
        self.assertComplexClose(output[3], 1)
        for omega in (0, carrier, -1.3, math.pi, 7.1):
            predicted = cmath.exp(-1j*(omega-carrier)*delay)*dtft(original, omega-carrier)
            self.assertComplexClose(dtft(output, omega), predicted)
        self.assertComplexClose(dtft(output, carrier), 1)
        self.assertComplexClose(dtft(output, 0), 1j*math.sqrt(3))
        wrong_order = {n+delay: value*cmath.exp(1j*carrier*n) for n, value in original.items()}
        for omega in (0, .4, carrier):
            self.assertComplexClose(dtft(output, omega), cmath.exp(1j*carrier*delay)*dtft(wrong_order, omega))
        self.assertGreater(abs(dtft(wrong_order, carrier)-dtft(output, carrier)), 1)

    def test_convolution_to_product(self):
        for x, h in zip(fixtures(3302), fixtures(3303)):
            # Compute the actual time-domain convolution by polynomial product
            # accumulation, then transform it independently of X(omega)H(omega).
            convolution = {}
            for (n, a), (m, b) in itertools.product(x.items(), h.items()):
                convolution[n+m] = convolution.get(n+m, 0)+a*b
            for k in range(-24, 25):
                omega = math.pi*k/9
                self.assertComplexClose(dtft(convolution, omega), dtft(x, omega)*dtft(h, omega))
        x, h = {0: 2, 1: -1}, {-1: 3, 0: 2}
        for omega in (0, .2, math.pi):
            expected_samples = {-1: 6, 0: 1, 1: -2}
            self.assertComplexClose(dtft(expected_samples, omega), dtft(x, omega)*dtft(h, omega))
        self.assertEqual(dtft({}, .2), 0)

    def test_product_to_periodic_convolution(self):
        for x, h in zip(fixtures(3304, 2), fixtures(3305, 2)):
            product = {n: value*h.get(n, 0) for n, value in x.items()}
            for omega in (-2*math.pi-.2, -.7, 0, 1.3, 2*math.pi+.4):
                target = dtft(product, omega)
                # Two different period origins verify periodic extension, not
                # a frequency-limited linear convolution or missing 1/(2π).
                for lower in (-math.pi, .37):
                    integral = simpson(lambda theta: dtft(x, theta)*dtft(h, omega-theta), lower, lower+2*math.pi)
                    self.assertComplexClose(integral/(2*math.pi), target)
        # Disjoint supports have identically zero pointwise product, although
        # their individual spectra and time-domain convolution are nonzero.
        x, h = {-2: 2+1j}, {1: 3}
        integral = simpson(lambda theta: dtft(x, theta)*dtft(h, .4-theta), -math.pi, math.pi)
        self.assertComplexClose(integral/(2*math.pi), 0)

    def test_outer_product_entries_rank_and_pitfall(self):
        u, v = [1, 1j, -2], [2, 1-1j]
        actual = multiply([[value] for value in u], [[complex(value).conjugate() for value in v]])
        expected = [[2, 1+1j], [2j, -1+1j], [-4, -2-2j]]
        self.assertMatrixClose(actual, expected)
        self.assertEqual(rank(actual), 1)
        rng = random.Random(3312)
        for m, n in ((1, 1), (3, 2), (2, 4), (4, 3)):
            for zero_u, zero_v in ((False, False), (True, False), (False, True), (True, True)):
                u = [0 if zero_u else complex(rng.randint(1, 3), rng.randint(-2, 2)) for _ in range(m)]
                v = [0 if zero_v else complex(rng.randint(1, 3), rng.randint(-2, 2)) for _ in range(n)]
                a = multiply([[value] for value in u], [[complex(value).conjugate() for value in v]])
                self.assertEqual((len(a), len(a[0])), (m, n))
                self.assertEqual(rank(a), 0 if zero_u or zero_v else 1)
                for i in range(m):
                    for j in range(n):
                        self.assertEqual(a[i][j], u[i]*complex(v[j]).conjugate())
                for (i, k), (j, ell) in itertools.product(itertools.combinations(range(m), 2), itertools.combinations(range(n), 2)):
                    self.assertEqual(a[i][j]*a[k][ell]-a[i][ell]*a[k][j], 0)
        self.assertEqual(rank([[2, 0], [0, 3]]), 2)  # independent rank-method control
        self.assertEqual(multiply([[1, -1]], [[2], [3]]), [[-1]])
        self.assertEqual(multiply([[1], [-1]], [[2, 3]]), [[2, 3], [-2, -3]])
        # Conjugating a complex row changes the outer product.
        self.assertNotEqual(multiply([[1], [1j]], [[1, 1j]]), multiply([[1], [1j]], [[1, -1j]]))

    def test_svd_as_sum_of_outer_products(self):
        scale = math.sqrt(2)
        left = [[1/scale, 1j/scale], [1j/scale, 1/scale], [0, 0]]
        right = [[1, 0], [0, 1j]]
        sigma = [3, 1]
        vh = [[complex(value).conjugate() for value in col] for col in zip(*right)]
        direct = multiply(multiply(left, [[3, 0], [0, 1]]), vh)
        expanded = [[sum(sigma[k]*left[i][k]*complex(right[j][k]).conjugate() for k in range(2))
                     for j in range(2)] for i in range(3)]
        expected = [[3/scale, 1/scale], [3j/scale, -1j/scale], [0, 0]]
        self.assertMatrixClose(direct, expected)
        self.assertMatrixClose(expanded, expected)
        # Verify the chosen factors really have orthonormal columns and AᴴA
        # has the claimed squared singular values; this is an SVD fixture,
        # not an arbitrary factorization relabelled as one.
        for factor in (left, right):
            adjoint = [[complex(v).conjugate() for v in col] for col in zip(*factor)]
            self.assertMatrixClose(multiply(adjoint, factor), [[1, 0], [0, 1]])
        adjoint = [[complex(v).conjugate() for v in col] for col in zip(*direct)]
        self.assertMatrixClose(multiply(adjoint, direct), [[9, 0], [0, 1]])
        self.assertEqual(rank(direct), 2)
        empty_sum = [[sum([]) for _ in range(2)] for _ in range(3)]
        self.assertEqual(rank(empty_sum), 0)


if __name__ == '__main__':
    unittest.main()
