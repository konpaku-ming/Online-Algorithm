"""有效张贪心的解析公式。只跟踪分段权重、总分和宽度。"""


from collections import defaultdict
from fractions import Fraction
from math import comb

from common import FIRST, HORIZON, WALL


class Polynomial(dict):
    """稀疏整系数多项式。变量依次为 y, z, J, K, L, R。"""

    def __add__(self, other):
        if isinstance(other, int):
            other = other * ONE
        result = defaultdict(int, self)
        for powers, coefficient in other.items():
            result[powers] += coefficient
        return Polynomial(result)

    __radd__ = __add__

    def __mul__(self, other):
        if isinstance(other, int):
            return Polynomial({key: value * other for key, value in self.items()})
        result = defaultdict(int)
        for (i, n, j, k, l, r), u in self.items():
            for (h, m, b, c, d, e), v in other.items():
                if i + h <= 9:
                    result[i+h, n+m, j+b, k+c, l+d, r+e] += u * v
        return Polynomial(result)

    __rmul__ = __mul__

    def __pow__(self, exponent):
        result = ONE
        for _ in range(exponent):
            result = result * self
        return result

    def geometric(self):
        """当每项 y 次数至少为 1 时，只需到九次幂。"""
        assert all(key[0] > 0 for key in self)
        result = ONE
        for _ in range(9):
            result = ONE + self * result
        return result


ONE = Polynomial({(0, 0, 0, 0, 0, 0): 1})
y, z, J, K, L, R = (
    Polynomial({tuple(int(i == j) for i in range(6)): 1}) for j in range(6)
)


def inventory_cost(horizon=HORIZON):
    """式 (G4) 的三项。只累计第 14 轮至末摸前的损失。"""
    a, e, f = 4*z, 6*z**2, 4*z**3
    g = 1 + a + e
    h = g + f
    u = (a+e)**2 * e * g**23
    w = f * ((2*(a+e)*e + (a+e)**2) * g**23 + 23*(a+e)**2*e*g**22)
    big_y = (a+e+f)**2 * (e+f) * h**23
    p4 = 4 * ((1+z)**108 + (-1)*h**27)
    p3 = 2*h**27 + (-2)*g**27 + (-27)*f*g**26
    extra = 6 * ((a+2*e+f)*u + e*w + f*big_y)
    return sum(
        Fraction((p4+p3+extra)[0, t, 0, 0, 0, 0], (108-t)*comb(108, t))
        for t in range(FIRST+1, horizon)
    )


def suit_polynomial(free):
    """单色分段。式 (G10)、(G14)–(G15) 中 free 是自由单张的标记值。"""
    a, e, c = 4*z, 6*z**2, 4*z**3 + z**4
    repeated = e + 4*z**3*K*R + z**4*J
    triple = (J*(a**3 + 3*a**2*repeated) + 3*J*K*R**3*a*e*(e+2*c)
              + J**2*((e+c)**3 + 3*a*c**2))

    def adjacent(width):
        return (J**2*c**2 + 2*J*a*c*L*free + 2*J*K*R**2*e*c
                + K**2*R**(4+width)*e**2 + K*R**width*a**2
                + 2*K*L*R**(2+width)*a*e)

    p, x = e*K*R**2 + c*J, a*L*free
    # 两种合并都用正权重。单张段后面的对子已合并，不能再单算。
    d = a**2*K*R**4 + a*e*K*L*R**6
    ordinary = y + y**2*p
    after_single = y + y**2*c*J
    segment = [y**3*(triple+adjacent(4+4*i)) for i in (0, 1)]
    end = [1+y*p+y**2*adjacent(4*i) for i in (0, 1)]
    end_after_single = 1 + y*c*J + y**2*adjacent(4)
    h = [end[i]+y*x+y**3*d+y**2*x*end_after_single for i in (0, 1)]
    alpha = [segment[i]+y**2*x*segment[1] for i in (0, 1)]
    u = ordinary + y**2*x*after_single + y**4*d
    q = u * u.geometric()
    g0 = (h[0] + q*h[1]) * (alpha[0] + q*alpha[1]).geometric()
    suit = Polynomial({
        (0, n, j, k, l, r): weight
        for (i, n, j, k, l, r), weight in g0.items() if i == 9 and n <= 13 and weight
    })
    assert all(w > 0 and 3*j + 2*k + l <= n for (_, n, j, k, l, _), w in suit.items())
    if free:
        for n in range(14):
            assert sum(w for (_, m, *_), w in suit.items() if m == n) == comb(36, n)
    return suit


def certificate(j, k, singles, width):
    """式 (G12) 的分数和宽度。无自由单张时还需式 (G13) 的扣减。"""
    score = min(4, j) + min(4, j+k) + min(4, j+k+singles)
    if j >= 4:
        width = 0
    elif j + k < 4:
        dropped = int(3*j + 2*k + singles == 13)
        width += 3*(singles-dropped)
    elif 3*j + 2*k == 13:
        width -= width // k
    return score, width


def potentials(horizon=HORIZON):
    """式 (G5) 的线性比较过程。"""
    values = {horizon: [Fraction(max(0, s-8)) for s in range(13)]}
    for t in range(horizon-1, FIRST, -1):
        v = values[t+1]
        values[t] = [
            v[s] + Fraction(min(4, 2*(12-s)), 108-t)*(v[s+1]-v[s])
            for s in range(12)
        ] + [Fraction(4)]
    return values


def first_hit(values, score, width, horizon=HORIZON):
    """式 (G8) 的尾概率求和。"""
    if score == 12:
        return Fraction(4)

    def avoid(i):
        return Fraction(comb(95-width, i), comb(95, i))

    draws = horizon - FIRST
    return avoid(draws)*values[horizon][score] + sum(
        (avoid(i)-avoid(i+1))*values[FIRST+1+i][score+1] for i in range(draws)
    )


def opening_weights(free):
    """式 (G16)。三色相乘只取总张数 13，按 z 次数分组。"""
    suit = suit_polynomial(free)
    by_size = [Polynomial() for _ in range(FIRST + 1)]
    for key, weight in suit.items():
        by_size[key[1]][key] = weight
    weights = defaultdict(int)
    for n in range(FIRST + 1):
        two = sum((by_size[i]*by_size[n-i] for i in range(n+1)), Polynomial())
        for (_, _, j, k, l, r), weight in (two * by_size[FIRST-n]).items():
            weights[j, k, l, r] += weight
    return weights


def initial_mass():
    weights = opening_weights(1)
    restricted = opening_weights(0)
    assert all(0 <= w <= weights[key] for key, w in restricted.items())
    mass = defaultdict(int)
    for key, weight in weights.items():
        j, k, l, _ = key
        score, width = certificate(*key)
        affected = 0
        if j < 4 and l > 0 and 3*j + 2*k + l == FIRST:
            affected = restricted.get(key, 0)
        if affected:
            assert j+k > 4 and width >= 2
            mass[score, width-2] += affected
        mass[score, width] += weight-affected
    assert sum(mass.values()) == comb(WALL, FIRST)
    return {k: w for k, w in mass.items() if w}


def greedy_bound():
    """按式 (G16) 求比较过程期望，再按式 (G17) 扣除库存损失。"""
    values = potentials()
    mass = initial_mass()
    assert len(mass) == 129 and min(mass.values()) > 0
    gross = sum(weight * first_hit(values, score, width)
                for (score, width), weight in mass.items()) / comb(WALL, FIRST)
    cost = inventory_cost()
    return gross, cost, gross-cost
