"""Independent exact and exhaustive checks for algorithm-analysis foundations."""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
import heapq
import itertools
import json
import math
from pathlib import Path
import random
import unittest

ROOT = Path(__file__).resolve().parents[1]


def quicksort(values):
    if len(values) < 2:
        return list(values), 0
    pivot = values[0]
    low = [x for x in values[1:] if x < pivot]
    high = [x for x in values[1:] if x > pivot]
    left, a = quicksort(low)
    right, b = quicksort(high)
    return left + [pivot] + right, len(values) - 1 + a + b


def quickselect(values, rank):
    if len(values) == 1:
        return values[0], 0
    pivot = values[0]
    low = [x for x in values[1:] if x < pivot]
    high = [x for x in values[1:] if x > pivot]
    cost = len(values) - 1
    if rank < len(low):
        value, extra = quickselect(low, rank)
        return value, cost + extra
    if rank == len(low):
        return pivot, cost
    value, extra = quickselect(high, rank - len(low) - 1)
    return value, cost + extra


def merge_sort(values):
    if len(values) < 2:
        return list(values), 0
    mid = len(values) // 2
    a, c = merge_sort(values[:mid])
    b, d = merge_sort(values[mid:])
    out = []
    i = j = 0
    while i < len(a) and j < len(b):
        c += 1
        if a[i] <= b[j]:
            out.append(a[i]); i += 1
        else:
            out.append(b[j]); j += 1
    return out + a[i:] + b[j:], c + d


def karatsuba(x, y):
    if min(x, y) < 10:
        return x * y
    split = (max(len(str(x)), len(str(y))) + 1) // 2
    base = 10 ** split
    a, b = divmod(x, base)
    c, d = divmod(y, base)
    high, low = karatsuba(a, c), karatsuba(b, d)
    cross = karatsuba(a + b, c + d) - high - low
    return high * base * base + cross * base + low


def schoolbook(x, y):
    a = [int(d) for d in str(x)[::-1]]
    b = [int(d) for d in str(y)[::-1]]
    digits = [0] * (len(a) + len(b))
    for i, u in enumerate(a):
        for j, v in enumerate(b):
            digits[i + j] += u * v
    for i in range(len(digits) - 1):
        carry, digits[i] = divmod(digits[i], 10)
        digits[i + 1] += carry
    return sum(d * 10 ** i for i, d in enumerate(digits))


def floyd(n, edges):
    distances = [[math.inf] * n for _ in range(n)]
    for i in range(n):
        distances[i][i] = 0
    for u, v, w in edges:
        distances[u][v] = min(distances[u][v], w)
    for k in range(n):
        for i in range(n):
            for j in range(n):
                distances[i][j] = min(distances[i][j], distances[i][k] + distances[k][j])
    return distances


def bellman_ford(n, edges, source=None):
    distances = [0] * n if source is None else [math.inf] * n
    if source is not None:
        distances[source] = 0
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            if distances[v] > distances[u] + w:
                distances[v] = distances[u] + w
                changed = True
        if not changed:
            break
    if any(distances[v] > distances[u] + w for u, v, w in edges):
        raise ValueError('Reachable negative cycle')
    return distances


def dijkstra(n, edges, source):
    adjacency = [[] for _ in range(n)]
    for u, v, w in edges:
        if w < 0:
            raise ValueError('Negative reweighted edge')
        adjacency[u].append((v, w))
    distances = [math.inf] * n
    distances[source] = 0
    pending = [(0, source)]
    while pending:
        cost, u = heapq.heappop(pending)
        if cost != distances[u]:
            continue
        for v, w in adjacency[u]:
            if cost + w < distances[v]:
                distances[v] = cost + w
                heapq.heappush(pending, (cost + w, v))
    return distances


EXAMPLES = {'asymptotic-notation': 'For f(n)=7n²+5n+11 and g(n)=n², 7n²≤f(n)≤9n² for all integer n≥4. At n=4, f=143 and the bounds are 112 and 144; at n=20, f=2911 and f/g=7.2775. Thus f∈Θ(n²), with ratio limit 7. Also n log n∈o(n²) and n²∈o(2ⁿ).', 'summation-bounds': 'At n=14, Σi=105. The eight terms Σⱼ₌₀⁷3·2ʲ sum to 765. H₆=49/20=2.45 lies between ln 7 and 1+ln 6. For n=20,m=5, split Σmin(i,5) after i=5: the pieces are 15 and 75, giving 90.', 'loop-invariants': 'Insertion sort on (18,5,13,5,9) ends at (5,5,9,13,18). Before outer iterations j=1,2,3,4, the sorted prefix lengths are 1,2,3,4; shifting strictly larger keys retains the original order of the two 5s. On (2,7,11,19,23,31), searching for 19 succeeds immediately at mid=3. Searching for 17 visits [0,6), [0,3), [2,3), then [3,3), proving absence.', 'recurrence-substitution-recursion-tree': 'For T, n=13 has k=⌈log₂13⌉=4 and T(13)=13·6−16=62; T(16)=16·5=80. For the unit-toll recurrence R at n=13, R(13)=25. The stronger bound R(n)≤2n−1 holds with equality even for odd splits.', 'indicator-random-variables': 'Among all 720 permutations of (1,2,3,4,5,6), the total number of left-to-right maxima is 1764, giving mean 49/20=H₆. The fixed-point total is 720, giving mean 1. For three keys, the events that the first is below the second and the second below the third each have probability 1/2 but intersect with probability 1/6; their indicator sum still has expectation 1.', 'randomized-quicksort-select': 'For n=6, averaging all 720 distinct pivot-priority orders gives quicksort total 7416 comparisons and mean 103/10=10.3, matching 2·7·H₆−24. Always choosing an extreme gives 15 comparisons instead. Selection of rank 3 from (14,3,27,8,19,5) returns 8 regardless of pivot choices, while processing only one recursive side.', 'greedy-exchange-argument': 'For intervals (0,4),(1,3),(3,5),(4,7),(5,8),(7,9), earliest finish chooses (1,3),(3,5),(5,8), achieving optimum count 3. Huffman weights (4,7,10,15,20) merge as 11,21,35,56; weighted path length is 123=4·3+7·3+10·2+15·2+20·2. For denominations (1,6,10), greedy change for 12 uses (10,1,1), while (6,6) uses only two coins.', 'divide-and-conquer': 'Merge sorting (19,2,31,7,14,5) gives (2,5,7,14,19,31); the worst-case comparison bound at n=13 is 37. For 314·267, choose B=100 and (a,b,c,d)=(3,14,2,67): ac=6, bd=938 and (a+b)(c+d)=1173. The cross term is 229, so the product is 60000+22900+938=83838.', 'all-pairs-shortest-paths': 'Use vertices A,B,C,D and edges A→B:4, A→C:8, B→C:−3, B→D:6, C→D:2, D→B:3. Distances from A to (A,B,C,D) are (0,4,1,3). Super-source potentials are (0,0,−3,−1); reweighted edges in that order are (4,11,0,7,0,2). Adding D→A:−4 creates cycle A→B→C→D→A of weight −1, detected by a negative diagonal.', 'approximation-algorithms': 'For vertices 0,…,5 and edges (0,1),(1,2),(2,3),(3,0),(3,4),(4,5), maximal matching (0,1),(2,3),(4,5) returns all 6 vertices; an optimum cover has size 3, attaining ratio 2. For Manhattan distances among (0,0),(3,0),(3,4),(0,4),(1,2), an MST weighs 12. The doubled walk costs 24; a preorder shortcut tour costs 20 while the optimum tour costs 16, so 20≤24≤32.'}


class BatchWTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = {r['id']: r for r in json.loads((ROOT / 'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}

    def test_record_contract(self):
        self.assertEqual(len(EXAMPLES), 10)
        for slug, text in EXAMPLES.items():
            c = self.records[slug]
            self.assertEqual(c['example'], text, slug)
            self.assertEqual(c['difficulty'], 'intermediate')
            self.assertEqual(c['courses'], self.records['comparison-sorting-lower-bound']['courses'])
            self.assertEqual(c['publication_status'], 'draft')
            self.assertEqual(c['verification_status'], 'cross_checked')
            self.assertEqual(c['url'], f'/math/{slug}/')
            self.assertIsNone(c['demo']); self.assertIsNone(c['engine'])
            self.assertGreaterEqual(len(c['derivation']), 3)
            self.assertLessEqual(len(c['derivation']), 5)
            self.assertGreaterEqual(len(c['references']), 1)
            self.assertLessEqual(len(c['references']), 3)
            for field in ('definition', 'formula', 'example', 'pitfall', 'question', 'answer', 'verification'):
                self.assertTrue(c[field].strip(), (slug, field))
            self.assertIn('test_math_batch_w.py', c['verification'])
            self.assertNotRegex(' '.join(c[k] for k in ('definition', 'formula', 'example', 'pitfall', 'question', 'answer')).lower(), r'\b(?:school|instructor|exam|homework)\b')

    def test_asymptotic(self):
        f = lambda n: 7 * n * n + 5 * n + 11
        for n in range(4, 4097):
            self.assertLessEqual(7 * n * n, f(n))
            self.assertLessEqual(f(n), 9 * n * n)
        self.assertEqual((f(4), 7 * 16, 9 * 16), (143, 112, 144))
        self.assertEqual((f(20), F(f(20), 400)), (2911, F(2911, 400)))
        self.assertEqual(F(2911, 400), F('7.2775'))
        # Monotone tails illustrate the stated limits, not proofs of them.
        ratios = [math.log(n) / n for n in (4, 16, 64, 256, 1024)]
        self.assertTrue(all(a > b for a, b in zip(ratios, ratios[1:])))
        self.assertTrue(all(F((n+1)**2, 2**(n+1)) < F(n*n, 2**n) for n in range(3, 200)))
        # Θ can hold with an oscillating ratio; a ratio limit is not necessary.
        for n in range(1, 100):
            oscillating = n * (2 + (-1)**n)
            self.assertLessEqual(n, oscillating); self.assertLessEqual(oscillating, 3*n)

    def test_summations(self):
        for n in (1, 2, 6, 14, 31, 100, 1000):
            self.assertEqual(sum(range(1, n+1)), n*(n+1)//2)
            harmonic = sum((F(1, i) for i in range(1, n+1)), F(0))
            self.assertLessEqual(math.log(n+1), float(harmonic))
            self.assertLessEqual(float(harmonic), 1+math.log(n))
            for m in {1, n, math.isqrt(n)}:
                self.assertEqual(sum(min(i, m) for i in range(1, n+1)), m*(m+1)//2+(n-m)*m)
        for r in (F(-2), F(0), F(1, 2), F(2), F(3)):
            self.assertEqual(sum(3*r**j for j in range(8)), 3*(r**8-1)/(r-1))
        self.assertEqual(sum(3*2**j for j in range(8)), 765)
        self.assertEqual(sum(F(1, i) for i in range(1, 7)), F(49, 20))
        self.assertEqual(sum(min(i, 5) for i in range(1, 21)), 90)
        self.assertEqual(sum(3 for _ in range(8)), 24)

    def test_invariants(self):
        def insertion(values):
            a = [(x, i) for i, x in enumerate(values)]
            original = a[:]
            for j in range(1, len(a)):
                self.assertEqual(a[:j], sorted(original[:j], key=lambda x: x[0]))
                self.assertEqual(Counter(a[:j]), Counter(original[:j]))
                key = a[j]; i = j - 1
                while i >= 0 and a[i][0] > key[0]:
                    a[i+1] = a[i]; i -= 1
                a[i+1] = key
                self.assertEqual(a[:j+1], sorted(original[:j+1], key=lambda x: x[0]))
            return a
        fixture = [18, 5, 13, 5, 9]
        self.assertEqual(insertion(fixture), [(5, 1), (5, 3), (9, 4), (13, 2), (18, 0)])
        rng = random.Random(2303)
        for n in range(20):
            for _ in range(8):
                a = [rng.randrange(-5, 6) for _ in range(n)]
                self.assertEqual(insertion(a), sorted([(x, i) for i, x in enumerate(a)], key=lambda x: x[0]))
        def binary(a, target):
            lo, hi = 0, len(a); trace = []
            while lo < hi:
                trace.append((lo, hi)); before = hi-lo
                if target in a:
                    self.assertIn(target, a[lo:hi])
                mid = (lo+hi)//2
                if a[mid] == target:
                    return mid, trace
                if a[mid] < target:
                    lo = mid+1
                else:
                    hi = mid
                self.assertLess(hi-lo, before)
            trace.append((lo, hi))
            self.assertNotIn(target, a)
            return None, trace
        a = [2, 7, 11, 19, 23, 31]
        self.assertEqual(binary(a, 19), (3, [(0, 6)]))
        self.assertEqual(binary(a, 17), (None, [(0, 6), (0, 3), (2, 3), (3, 3)]))
        for n in range(20):
            a = sorted(rng.randrange(-5, 6) for _ in range(n))
            for target in range(-6, 7):
                index, _ = binary(a, target)
                self.assertEqual(index is not None, target in a)

    def test_recurrences(self):
        @lru_cache(None)
        def toll_n(n):
            return 1 if n == 1 else toll_n(n//2)+toll_n((n+1)//2)+n
        @lru_cache(None)
        def unit_toll(n):
            return 1 if n == 1 else unit_toll(n//2)+unit_toll((n+1)//2)+1
        for n in range(1, 2**12+1):
            k = (n-1).bit_length()
            self.assertEqual(toll_n(n), n*(k+2)-2**k)
            self.assertEqual(unit_toll(n), 2*n-1)
        self.assertEqual((toll_n(13), toll_n(16), unit_toll(13)), (62, 80, 25))
        for k in range(13):
            self.assertEqual(toll_n(2**k), 2**k*(k+1))
        # The strengthened induction closes algebraically for both odd/even splits.
        for n in range(2, 100):
            self.assertEqual((2*(n//2)-1)+(2*((n+1)//2)-1)+1, 2*n-1)

    def test_indicators(self):
        for n in range(1, 8):
            maxima = fixed = 0
            for permutation in itertools.permutations(range(1, n+1)):
                maximum = 0
                for i, x in enumerate(permutation, 1):
                    if x > maximum:
                        maxima += 1; maximum = x
                    fixed += x == i
            count = math.factorial(n)
            self.assertEqual(F(maxima, count), sum((F(1, i) for i in range(1, n+1)), F(0)))
            self.assertEqual(F(fixed, count), 1)
            if n == 6:
                self.assertEqual((count, maxima, fixed), (720, 1764, 720))
        perms = list(itertools.permutations(range(3)))
        a = [p[0] < p[1] for p in perms]; b = [p[1] < p[2] for p in perms]
        self.assertEqual((F(sum(a), 6), F(sum(b), 6)), (F(1, 2), F(1, 2)))
        self.assertEqual(F(sum(x and y for x, y in zip(a, b)), 6), F(1, 6))
        self.assertEqual(F(sum(a)+sum(b), 6), 1)

    def test_randomized_sort_select(self):
        # First pivots under all random input permutations have the same recursion
        # distribution as independent uniform pivots for each fixed distinct input.
        for n in range(1, 8):
            total = 0; select_totals = [0]*n
            for permutation in itertools.permutations(range(n)):
                output, cost = quicksort(permutation)
                self.assertEqual(output, list(range(n))); total += cost
                for rank in range(n):
                    value, cost = quickselect(permutation, rank)
                    self.assertEqual(value, rank); select_totals[rank] += cost
            harmonic = sum((F(1, i) for i in range(1, n+1)), F(0))
            self.assertEqual(F(total, math.factorial(n)), 2*(n+1)*harmonic-4*n)
            self.assertTrue(all(F(c, math.factorial(n)) <= 4*n for c in select_totals))
            if n == 6:
                self.assertEqual((total, F(total, 720)), (7416, F(103, 10)))
        self.assertEqual(quicksort(list(range(6)))[1], 15)
        for p in itertools.permutations([14, 3, 27, 8, 19, 5]):
            self.assertEqual(quickselect(p, 2)[0], 8)
        # Independent rank-conditioned expectation recurrence, beyond enumeration.
        @lru_cache(None)
        def expected(n, rank):
            if n <= 1:
                return F(0)
            return n-1+sum((expected(p, rank) if rank < p else expected(n-p-1, rank-p-1) if rank > p else F(0) for p in range(n)), F(0))/n
        for n in range(1, 36):
            for rank in range(n):
                self.assertLessEqual(expected(n, rank), 4*n)

    def test_greedy(self):
        def schedule(intervals):
            chosen = []; end = -math.inf
            for interval in sorted(intervals, key=lambda p: (p[1], p[0])):
                if interval[0] >= end:
                    chosen.append(interval); end = interval[1]
            return chosen
        def optimum(intervals):
            best = 0
            for mask in range(1 << len(intervals)):
                chosen = sorted(intervals[i] for i in range(len(intervals)) if mask >> i & 1)
                if all(a[1] <= b[0] for a, b in zip(chosen, chosen[1:])):
                    best = max(best, len(chosen))
            return best
        fixture = [(0, 4), (1, 3), (3, 5), (4, 7), (5, 8), (7, 9)]
        self.assertEqual(schedule(fixture), [(1, 3), (3, 5), (5, 8)])
        self.assertEqual(optimum(fixture), 3)
        rng = random.Random(2307)
        for _ in range(75):
            intervals = [(a, a+rng.randrange(1, 5)) for a in [rng.randrange(9) for _ in range(8)]]
            self.assertEqual(len(schedule(intervals)), optimum(intervals))
        def huffman(weights):
            heap = list(weights); heapq.heapify(heap); merged = []
            while len(heap) > 1:
                w = heapq.heappop(heap)+heapq.heappop(heap)
                merged.append(w); heapq.heappush(heap, w)
            return merged
        @lru_cache(None)
        def best_tree(weights):
            # Every full binary root partitions the leaves into two nonempty sets.
            if len(weights) == 1:
                return 0
            minimum = math.inf
            for mask in range(1, 1 << len(weights)):
                if not mask & 1 or mask == (1 << len(weights))-1:
                    continue
                left = tuple(w for i, w in enumerate(weights) if mask >> i & 1)
                right = tuple(w for i, w in enumerate(weights) if not mask >> i & 1)
                minimum = min(minimum, best_tree(left)+best_tree(right)+sum(weights))
            return minimum
        weights = (4, 7, 10, 15, 20)
        self.assertEqual(huffman(weights), [11, 21, 35, 56])
        self.assertEqual(sum(huffman(weights)), 123)
        self.assertEqual(best_tree(weights), 123)
        self.assertEqual(sum(w*d for w, d in zip(weights, [3, 3, 2, 2, 2])), 123)
        for _ in range(20):
            weights = tuple(sorted(rng.randrange(1, 15) for _ in range(5)))
            self.assertEqual(sum(huffman(weights)), best_tree(weights))
        coins = [1, 6, 10]; amount = 12; greedy = []
        for c in reversed(coins):
            while amount >= c:
                greedy.append(c); amount -= c
        dp = [0]+[math.inf]*12
        for n in range(1, 13):
            dp[n] = 1+min(dp[n-c] for c in coins if c <= n)
        self.assertEqual((greedy, dp[12]), ([10, 1, 1], 2))

    def test_divide_conquer(self):
        self.assertIn('Worst-case merge-sort comparisons:', self.records['divide-and-conquer']['formula'])
        self.assertEqual(merge_sort([19, 2, 31, 7, 14, 5])[0], [2, 5, 7, 14, 19, 31])
        def worst_input(values):
            if len(values) <= 1:
                return values
            # Interleaved halves force a merge to continue until one item remains.
            split = len(values)//2
            left = values[1::2] if len(values) % 2 else values[::2]
            right = values[::2] if len(values) % 2 else values[1::2]
            self.assertEqual(len(left), split)
            return worst_input(left)+worst_input(right)
        for n in range(1, 129):
            k = (n-1).bit_length(); bound = n*k-2**k+1
            ordered, comparisons = merge_sort(worst_input(list(range(n))))
            self.assertEqual(ordered, list(range(n)))
            self.assertEqual(comparisons, bound)
        self.assertEqual(13*4-16+1, 37)
        self.assertEqual((3*2, 14*67, 17*69, 1173-6-938), (6, 938, 1173, 229))
        self.assertEqual(karatsuba(314, 267), 83838)
        rng = random.Random(2308)
        for _ in range(200):
            a, b = rng.randrange(10**18), rng.randrange(10**18)
            self.assertEqual(karatsuba(a, b), schoolbook(a, b))
            self.assertEqual(schoolbook(a, b), a*b)
        for a, b in [(0, 0), (0, 90), (1, 1), (99, 999), (10**20, 10**20-1)]:
            self.assertEqual(karatsuba(a, b), schoolbook(a, b))
        def square_combine(n):
            return 1 if n == 1 else 2*square_combine(n//2)+n*n
        for k in range(12):
            n = 2**k
            self.assertEqual(square_combine(n), 2*n*n-n)

    def test_all_pairs(self):
        edges = [(0, 1, 4), (0, 2, 8), (1, 2, -3), (1, 3, 6), (2, 3, 2), (3, 1, 3)]
        distances = floyd(4, edges)
        self.assertEqual(distances[0], [0, 4, 1, 3])
        h = bellman_ford(4, edges)
        self.assertEqual(h, [0, 0, -3, -1])
        self.assertEqual([w+h[u]-h[v] for u, v, w in edges], [4, 11, 0, 7, 0, 2])
        self.assertEqual(4-h[0]+h[3], 3)
        negative = edges+[(3, 0, -4)]
        self.assertEqual(4-3+2-4, -1)
        self.assertTrue(any(floyd(4, negative)[i][i] < 0 for i in range(4)))
        with self.assertRaises(ValueError):
            bellman_ford(4, negative)
        # Includes negative self-loops and parallel-edge initialization.
        self.assertLess(floyd(1, [(0, 0, -2)])[0][0], 0)
        self.assertEqual(floyd(2, [(0, 1, 8), (0, 1, 3)])[0][1], 3)
        rng = random.Random(2309)
        instances = [(4, edges), (4, [])]
        for n in range(2, 8):
            for _ in range(20):
                potential = [rng.randrange(-8, 9) for _ in range(n)]
                graph = [(u, v, rng.randrange(0, 10)-potential[u]+potential[v]) for u in range(n) for v in range(n) if u != v and rng.random() < .4]
                instances.append((n, graph))
        for n, graph in instances:
            distances = floyd(n, graph)
            h = bellman_ford(n, graph)
            reweighted = [(u, v, w+h[u]-h[v]) for u, v, w in graph]
            self.assertTrue(all(w >= 0 for _, _, w in reweighted))
            for source in range(n):
                self.assertEqual(distances[source], bellman_ford(n, graph, source))
                transformed = dijkstra(n, reweighted, source)
                self.assertEqual([x-h[source]+h[v] for v, x in enumerate(transformed)], distances[source])

    def test_approximation(self):
        def cover_from_matching(edges):
            endpoints = set(); matching = []
            for u, v in edges:
                if u not in endpoints and v not in endpoints:
                    matching.append((u, v)); endpoints.update((u, v))
            return endpoints, matching
        def exact_cover(n, edges):
            for size in range(n+1):
                for vertices in itertools.combinations(range(n), size):
                    vertices = set(vertices)
                    if all(u in vertices or v in vertices for u, v in edges):
                        return size
        fixture = [(0, 1), (1, 2), (2, 3), (3, 0), (3, 4), (4, 5)]
        cover, matching = cover_from_matching(fixture)
        self.assertEqual(matching, [(0, 1), (2, 3), (4, 5)])
        self.assertEqual((len(cover), exact_cover(6, fixture)), (6, 3))
        for n in range(1, 6):
            possible = list(itertools.combinations(range(n), 2))
            for mask in range(1 << len(possible)):
                edges = [e for i, e in enumerate(possible) if mask >> i & 1]
                cover, matching = cover_from_matching(edges)
                self.assertTrue(all(u in cover or v in cover for u, v in edges))
                optimum = exact_cover(n, edges)
                self.assertLessEqual(len(matching), optimum)
                self.assertLessEqual(len(cover), 2*optimum)
        points = [(0, 0), (3, 0), (3, 4), (0, 4), (1, 2)]
        distance = lambda i, j: sum(abs(a-b) for a, b in zip(points[i], points[j]))
        vertices = range(len(points)); edges = sorted((distance(u, v), u, v) for u, v in itertools.combinations(vertices, 2))
        parent = list(vertices); tree = []
        def find(v):
            while parent[v] != v:
                v = parent[v]
            return v
        for w, u, v in edges:
            if find(u) != find(v):
                parent[find(u)] = find(v); tree.append((w, u, v))
        mst = sum(w for w, _, _ in tree)
        # Brute-force spanning trees independently establish the MST lower bound.
        brute_mst = math.inf
        for chosen in itertools.combinations(edges, len(points)-1):
            reached = {0}
            for _ in vertices:
                for _, u, v in chosen:
                    if u in reached or v in reached:
                        reached.update((u, v))
            if len(reached) == len(points):
                brute_mst = min(brute_mst, sum(w for w, _, _ in chosen))
        self.assertEqual(mst, brute_mst)
        adjacency = [[] for _ in vertices]
        for _, u, v in tree:
            adjacency[u].append(v); adjacency[v].append(u)
        order = []
        def dfs(u, previous):
            order.append(u)
            for v in sorted(adjacency[u]):
                if v != previous:
                    dfs(v, u)
        dfs(0, None)
        tour_cost = lambda order: sum(distance(a, b) for a, b in zip(order, order[1:]+order[:1]))
        shortcut = tour_cost(order)
        optimum = min(tour_cost([0]+list(p)) for p in itertools.permutations(range(1, len(points))))
        self.assertEqual((mst, 2*mst, shortcut, optimum), (12, 24, 20, 16))
        self.assertLessEqual(shortcut, 2*mst); self.assertLessEqual(2*mst, 2*optimum)


if __name__ == '__main__':
    unittest.main()
