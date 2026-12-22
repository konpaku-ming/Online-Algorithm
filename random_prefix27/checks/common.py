"""共同界的解析公式 (C1)–(C6)。"""


from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from math import comb

WALL = 108
FIRST = 13
HORIZON = 27
Q = 10**15


class Series(dict):
    """幂按点数长度 y、物理张数 z、面子数 v、补牌单位 w 排列。"""

    def __add__(self, other):
        if isinstance(other, int):
            other = other * ONE
        terms = defaultdict(int, self)
        for key, value in other.items():
            terms[key] += value
        return Series(terms)

    __radd__ = __add__

    def __mul__(self, other):
        if isinstance(other, int):
            return Series({key: other * value for key, value in self.items()})
        terms = defaultdict(int)
        for (i, n, j, b), x in self.items():
            for (h, m, k, c), u in other.items():
                if i + h <= 9 and j + k <= 3:
                    terms[i+h, n+m, j+k, b+c] += x*u
        return Series(terms)

    __rmul__ = __mul__

    def __pow__(self, exponent):
        result = ONE
        for _ in range(exponent):
            result = result * self
        return result


ONE = Series({(0, 0, 0, 0): 1})
y, z, v, w = (Series({tuple(int(i == j) for i in range(4)): 1}) for j in range(4))


def base_segments():
    """零面子段（不计补牌）和一面子段。"""
    single, pair, triple = 4*z, 6*z**2, 4*z**3
    g, f = single + pair, triple + z**4
    c = (y*f + 2*y**2*f*g
         + y**3*(g**3 + (-1)*pair**3 + 3*triple*(g**2 + (-1)*pair**2))
         + y**4*g**2*(g**2 + (-1)*pair**2 + 2*triple*single)
         + y**5*g**4*single)

    return y*g + y**2*g**2, c


def nine_ranks(interior, final):
    """式 (C1) 的连续段分解，最后一段可以没有后继空位。"""
    step = y*(1 + interior)
    geometric = ONE
    for _ in range(9):
        geometric = ONE + step*geometric
    polynomial = (1 + final)*geometric
    return {(n, j, b): value for (i, n, j, b), value in polynomial.items() if i == 9}


@lru_cache(None)
def suit():
    """式 (C1) 中 y 的九次项，保留右侧补牌标记。"""
    _, c = base_segments()
    t = y*(4*z + w*6*z**2)
    return nine_ranks(t + w**2*t**2 + v*c, t + t**2 + v*c)


def offline_upper(three, horizon):
    counts = [three[0, horizon, j, 0] for j in range(4)]
    deficit = sum((4-j)*count for j, count in enumerate(counts))
    return 4 - Fraction(deficit, comb(WALL, horizon))


@lru_cache(None)
def last_draw_loss():
    """式 (C5) 只用恰有三面的历史。"""
    def tail(level):
        terms = defaultdict(int)
        for (n, j, b), value in suit().items():
            if b >= level:
                terms[0, n, j, 0] += value
        return Series(terms)

    suit_total = tail(0)
    lost = 0
    for level in range(1, 13):
        marked = tail(level)
        contribution = marked**2 * (6*suit_total + (-2)*marked)
        lost += contribution.get((0, HORIZON-1, 3, 0), 0)
    loss = Fraction(lost, (WALL-HORIZON+1)*comb(WALL, HORIZON-1))
    return loss


def extended_segments():
    """式 (C2) 的段面子数上界。w 在这里单独记录点数和模三。"""
    empty, one = base_segments()
    product = ONE
    all_segments, obstruction = Series(), Series()
    for rank in range(1, 10):
        factor = Series({(1, k, 0, rank*k % 3): comb(4, k) for k in range(1, 5)})
        reduced = defaultdict(int)
        for (i, n, _, b), weight in (product*factor).items():
            if n <= 11:
                reduced[i, n, 0, b % 3] += weight
        product = Series(reduced)
        for (i, n, _, b), weight in product.items():
            key = (i, n, 0, 0)
            all_segments[key] = all_segments.get(key, 0) + weight
            if n == 9 and b:
                obstruction[key] = obstruction.get(key, 0) + weight
    rest = all_segments + (-1)*(empty + one)
    assert all(c >= 0 and (n >= 6 or not c) for (_, n, _, _), c in rest.items())
    two = Series({key: c for key, c in rest.items() if key[1] <= 8}) + obstruction
    three = rest + (-1)*two
    assert min(three.values()) >= 0
    return empty + v*one + v**2*two + v**3*three


def common_bounds():
    segments = extended_segments()
    total = Series({(0, n, j, 0): c for (n, j, _), c in nine_ranks(segments, segments).items()})
    upper = offline_upper(total**3, HORIZON)
    loss = last_draw_loss()
    return upper, loss, 1-loss/upper
