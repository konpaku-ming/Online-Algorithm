"""用标准库复核 27 张定稿的有限和。所有断言使用整数或 Fraction。"""

from fractions import Fraction as F
from math import comb

from common import FIRST, WALL, Q, common_bounds
from four_slots import four_cuts, outer_weights, supports
from greedy import greedy_bound


def main():
    if not __debug__:
        raise RuntimeError("请使用默认 Python 模式，复核依赖 assert。")
    upper, loss, ceiling = common_bounds()
    assert upper == F(122295231620428451633644, 31603475830876155380923)
    assert loss == F(3156749409662739641001984, 82*comb(WALL, 26))
    assert ceiling == 1-loss/upper < F("0.99856022")
    print("C3, C5, C6", upper, loss, ceiling)

    gross, cost, net = greedy_bound()
    assert gross == F(86730696308577063531754340237356505017,
                     41475507124582831391567857420991201250)
    assert cost == F(257572228174843026654071662409, 2235264860130332612051843359350)
    assert net == F(40975712148437869029480520742991414671,
                   20737753562291415695783928710495600625)
    assert net/upper > F("0.51061095") > F(1, 2)
    print("G4, G16, G17", cost, gross, net, net/upper)

    assert [len(list(supports(k))) for k in range(3, 7)] == [3, 8, 18, 37]
    assert [len(outer_weights(s)[0]) for s in (frozenset({3}), frozenset({1, 2, 3}))] == [9, 16]
    simple, _, size, _ = four_cuts({3}, False)
    assert size == 81
    assert simple == F(893935556028874520053452240107832479,
                      307225978700613565863465610525860750)
    _, slots, _, size = four_cuts({1, 2, 3}, True)
    assert size == 275
    assert slots == F(55197403823049035471633000787138917, 18809753797996748930416261868930250)
    correction = F(4, Q)
    assert (simple-correction)/upper > F("0.75192340") > F(3, 4)
    assert (slots-correction)/upper > F("0.75833459")
    print("S15, S16, S17", simple, slots, (slots-correction)/upper)
    print("所有有理数复核通过，起手总质量为", comb(WALL, FIRST))


if __name__ == "__main__":
    main()
