"""四槽位证明。对四个切点的条件均值公式作有理数运算。"""

from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, product
from math import comb, prod

from common import FIRST, HORIZON, WALL


def plus(*args):
    return [sum(coefs) for coefs in zip([0]*14, *args)]


def times(*args):
    p = [1]+[0]*13
    for q in args:
        p = [sum(p[i]*q[n-i] for i in range(n+1)) for n in range(14)]
    return p


def scale(a, p):
    return [a*x for x in p]


def miss(stock, draws, width, upgrade):
    def avoid(n, k, r):
        return Fraction(comb(n-r, k), comb(n, k))
    if draws == 0 or stock < 12 or not upgrade or width not in (2, 4):
        return avoid(stock, draws, width)
    # 式 (S6) 仅用于首次四张池，三型区间不会出现这两种宽度。
    def after(r):
        return avoid(stock-1, draws-1, r)
    if width == 2:
        return (2*after(2)+8*after(6)+(stock-12)*after(4))/stock
    return (6*after(6)+(stock-10)*after(4))/stock


@lru_cache(None)
def factors(length, initial, upgrade, horizon):
    draws = horizon - FIRST
    stock = WALL - FIRST
    size = 4*length
    out = defaultdict(Fraction)
    for m in range(initial, min(size, initial+draws)+1):
        probability = Fraction(comb(size-initial, m-initial)*comb(stock-size+initial, draws-m+initial),
                               comb(stock, draws))
        if m < 3:
            out[0, 0] += probability
            continue
        v = min(m, max(initial, 4))
        for r in ((0,) if v == 3 else range(2, min(10, size-v)+1, 2)):
            out[v, r] += (probability*miss(size-v, m-v, r, upgrade and v == 4)
                          / comb(size-initial, v-initial))
    return out


def zero():
    return [0] * (FIRST + 1)


def binomial(n):
    return [comb(n, i) for i in range(FIRST + 1)]


class Pool(dict):
    """标记幂依次为牌池大小、外侧张数、外侧幂等标记和三个中心张数。"""

    def __add__(self, other):
        result = defaultdict(int, self)
        for key, value in other.items():
            result[key] += value
        return Pool(result)

    def __mul__(self, other):
        result = defaultdict(int)
        for (v, n, s, a, c, b), w in self.items():
            for (d, j, t, x, y, z), u in other.items():
                result[v+d, n+j, s | t, a+x, c+y, b+z] += w*u
        return Pool(result)


UNIT = Pool({(0, 0, frozenset(), 0, 0, 0): 1})


def factor(rank, multiplicity, observed):
    """式 (S7) 中单个 A_i 或 E_i 的二项式展开。"""
    def powers(j):
        flag = observed & {rank} if j else frozenset()
        return (multiplicity, j if rank <= 3 else 0, flag,
                j if rank == 4 else 0, j if rank == 5 else 0, j if rank == 6 else 0)

    return Pool({powers(j): comb(4, multiplicity)*comb(multiplicity, j)
                 for j in range(multiplicity+1)})


def supports(length):
    """式 (S7) 的局部支撑。三点看两个间距，四点只有五种间距。"""
    yield from combinations(range(1, length+1), 2)
    for span in range(3, length):
        for x in range(1, span):
            for i in range(1, length-span+1):
                yield i, i+x, i+span
    for x, y, z in ((1, 2, 1), (1, 2, 2), (2, 1, 2), (2, 2, 1), (1, 3, 1)):
        for i in range(1, length-x-y-z+1):
            yield i, i+x, i+x+y, i+x+y+z


def widths(support, length):
    def waits(i, j):
        if abs(i-j) == 2:
            return {(i+j)//2}
        if abs(i-j) == 1:
            return {v for v in (2*i-j, 2*j-i) if 1 <= v <= length}
        return set()

    def distinct(trio):
        return 4*len(set().union(*(waits(i, j) for i, j in combinations(trio, 2))))

    base = max((distinct(t) for t in combinations(support, 3)), default=0)
    pair = {i: 2+4*max(len(waits(i, j)) for j in support if i != j) for i in support}
    assert base <= 8
    return base, pair


@lru_cache(None)
def pool_polynomials(length, observed):
    """按宽度阈值取乘积。相邻阈值的差就是相应宽度的系数。"""
    single = {i: factor(i, 1, observed) for i in range(1, length+1)}
    pair = {i: factor(i, 2, observed) for i in range(1, length+1)}
    any_count = {i: single[i]+pair[i] for i in single}
    data = [(u, *widths(u, length)) for u in supports(length)]
    phi = defaultdict(dict)
    prev = Pool()
    for r in range(0, 11, 2):
        cum = Pool()
        for u, base, needs in data:
            if base <= r:
                cum += prod((any_count[i] if needs[i] <= r else single[i] for i in u),
                            start=UNIT)
        for key, value in cum.items():
            diff = value - prev.get(key, 0)
            assert diff >= 0
            if key[0] == 3 and r == 10:
                phi[0][key] = value
            elif key[0] >= 4 and diff:
                assert r >= 2
                phi[r][key] = diff
        prev = cum
    expected = {3: (0, 0, 108, 0, 0), 4: (36, 0, 720, 0, 36),
                5: (108, 448, 1140, 480, 456), 6: (216, 832, 1944, 2432, 1260)}
    assert tuple(phi[r].get((4, 0, frozenset(), 0, 0, 0), 0)
                 for r in range(2, 11, 2)) == expected[length]
    # 独立用一、二型连续段的组合恒等式检查总质量，见第 3 节。
    total = Counter()
    for poly in phi.values():
        for (v, n, _, a, c, b), weight in poly.items():
            total[v, n+a+c+b] += weight
    for v in range(3, 9):
        unmade = 0
        for m in range((v+1)//2, min(v, length)+1):
            shapes = sum(comb(h, m-h)*comb(length-m+1, h) for h in range(1, m+1))
            unmade += shapes*comb(m, v-m)*4**(2*m-v)*6**(v-m)
        assert all(total[v, j] == comb(v, j)*unmade for j in range(v+1))
    return phi


@lru_cache(None)
def outer_weights(observed):
    """式 (S2) 的未成面权重和已成面的余项。"""
    g = [factor(i, 1, observed)+factor(i, 2, observed) for i in range(1, 4)]
    unmade = sum(g, UNIT) + sum((p*q for p, q in combinations(g, 2)), Pool())
    terms = {(n, s): w for (v, n, s, *rest), w in unmade.items() if v == n}
    made = binomial(12)
    for (n, _), w in terms.items():
        made[n] -= w
    assert min(made) >= 0
    return terms, made


@lru_cache(None)
def score(observed, upgrade, n, s, inner):
    """式 (S9) 的一侧条件成功率下界。中心的 3 代表至少三张。"""
    if 3 in inner:
        return Fraction(1)
    length = 3+len(inner)
    normalizer = outer_weights(observed)[0][n, s] * prod(comb(4, c) for c in inner)
    phi = pool_polynomials(length, observed)
    index = (n, s) + inner + (0,)*(3-len(inner))
    loss = Fraction(0)
    for (v, r), factor_value in factors(length, n+sum(inner), upgrade, HORIZON).items():
        if v == 0:
            loss += factor_value
        else:
            loss += factor_value * phi[r].get((v,)+index, 0) / normalizer
    assert 0 <= loss <= 1
    return 1-loss


def side(observed, upgrade, middle):
    """式 (S10) 的单侧四个前缀最大值，合并相同分数的权重多项式。"""
    weights, made = outer_weights(observed)
    row = defaultdict(zero)
    for (n, s), weight in weights.items():
        a = []
        for k in range(4):
            p = score(observed, upgrade, n, s, middle[:k])
            a.append(max(a[-1], p) if a else p)
        row[tuple(a)][n] += weight
    row[(Fraction(1),)*4] = made
    assert plus(*row.values()) == binomial(12)
    return row


def failure_breaks(other, high, ties):
    """式 (S12) 中四个同时严格小于阈值的条件。返回累积分布的跳点权重。"""
    hist = defaultdict(zero)
    cost = [high[-1]-p for p in reversed(high)]
    for low, poly in other.items():
        if low[-1] < high[-1] or (ties and low[-1] == high[-1]):
            jump = max(p-g for p, g in zip(low, cost))
            assert 0 <= jump <= high[-1]
            hist[jump] = plus(hist[jump], poly)
    return hist


def marginal_polynomials(observed, upgrade):
    """只累计每个边际的单变量分布。式 (S11) 左侧在平局时优先。"""
    first, second = defaultdict(zero), defaultdict(zero)
    levels = set()
    central = []
    for i in range(4):
        p = zero()
        p[i] = comb(4, i)
        if i == 3:
            p[4] = 1
        central.append(p)
    # 三个中心的四项式乘积。两侧由独立的外侧多项式给出。
    for middle in product(range(4), repeat=3):
        center = times(*(central[i] for i in middle))
        left = side(observed, upgrade, middle)
        right = side(observed, upgrade, middle[::-1])
        for main, other, ties in ((left, right, True), (right, left, False)):
            for high, w in main.items():
                levels.update(high)
                jumps = failure_breaks(other, high, ties)
                if jumps:
                    weight = times(center, w)
                    first[high[-1]] = plus(first[high[-1]], times(weight, plus(*jumps.values())))
                    for t, p in jumps.items():
                        second[t] = plus(second[t], times(weight, p))
    assert plus(*first.values()) == plus(*second.values()) == binomial(36)
    return first, second, levels


def integrate(first, second, levels):
    """式 (S13)、(S14) 的分层积分。只求三次幂中 y 的次数低于四的项。"""
    points = sorted(first.keys() | second.keys())
    z0, z2 = zero(), binomial(36)
    previous, value, cursor = 0, Fraction(0), 0
    for x in sorted(levels):
        while cursor < len(points) and points[cursor] < x:
            p = points[cursor]
            z0 = plus(z0, first.get(p, zero()))
            z2 = plus(z2, scale(-1, second.get(p, zero())))
            cursor += 1
        z1 = plus(binomial(36), scale(-1, z0), scale(-1, z2))
        assert min(z0 + z1 + z2) >= 0
        # 缺额依次来自单色达标数 000, 001, 002, 011, 012, 111 的排列。
        loss = times(z0, z0, plus(scale(4, z0), scale(9, z1), scale(6, z2)))[FIRST]
        loss += 6*times(z0, z1, plus(z1, z2))[FIRST] + times(z1, z1, z1)[FIRST]
        value += (x-previous)*(4-Fraction(loss, comb(WALL, FIRST)))
        previous = x
    return value


def four_cuts(observed, upgrade):
    first, second, levels = marginal_polynomials(frozenset(observed), upgrade)
    levels.discard(0)
    exact_levels = first.keys() | second.keys()
    exact_levels.discard(0)
    simple = integrate(first, second, levels)
    value = integrate(first, second, exact_levels)
    assert simple <= value
    return simple, value, len(levels), len(exact_levels)
