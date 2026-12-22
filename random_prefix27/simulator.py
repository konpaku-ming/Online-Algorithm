"""四人随机前缀牌局模拟器。

本文件实现当前约定的完整摸弃流程。每位玩家只知道自己的摸牌历史，
不使用其他玩家的弃牌。牌墙按 1,2,3,4 循环发牌，不允许吃碰杠。

四槽位的评分使用单槽规则的精确不放回概率。局部区间采用四个切点一侧
内部的任意连续区间，同一花色的两个未锁定槽使用同一切点两侧的区间。
若一个六型区域已经锁定面子，第二槽可以在该六型区域内继续选择。
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from fractions import Fraction
from itertools import combinations
from math import comb
from typing import Iterable, Sequence

try:
    from .simulation_rng import TieBreakRNG
except ImportError:  # pragma: no cover - direct script execution
    from simulation_rng import TieBreakRNG


SUITS = 3
RANKS = 9
TYPES = SUITS * RANKS
COPIES = 4
CAPACITY = 12
ROUNDS = 27
Q = 10**15


def tile_code(suit: int, rank: int) -> int:
    if not 0 <= suit < SUITS or not 1 <= rank <= RANKS:
        raise ValueError("invalid suit/rank")
    return suit * RANKS + rank - 1


def suit_of(tile: int) -> int:
    return tile // RANKS


def rank_of(tile: int) -> int:
    return tile % RANKS + 1


def counts_of(tiles: Iterable[int]) -> tuple[int, ...]:
    result = [0] * TYPES
    for tile in tiles:
        result[tile] += 1
    return tuple(result)


def add_one(counts: tuple[int, ...], tile: int) -> tuple[int, ...]:
    result = list(counts)
    result[tile] += 1
    return tuple(result)


def remove_one(counts: tuple[int, ...], tile: int) -> tuple[int, ...]:
    result = list(counts)
    if result[tile] <= 0:
        raise ValueError("tile is not present")
    result[tile] -= 1
    return tuple(result)


def add_counts(a: tuple[int, ...], b: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(x + y for x, y in zip(a, b))


def subtract_counts(a: tuple[int, ...], b: tuple[int, ...]) -> tuple[int, ...]:
    result = tuple(x - y for x, y in zip(a, b))
    if min(result) < 0:
        raise ValueError("negative count")
    return result


def count_sum(counts: tuple[int, ...]) -> int:
    return sum(counts)


def meld_vector(suit: int, ranks: Sequence[int]) -> tuple[int, ...]:
    result = [0] * TYPES
    for rank in ranks:
        result[tile_code(suit, rank)] += 1
    return tuple(result)


def all_meld_vectors() -> tuple[tuple[int, ...], ...]:
    result = []
    for suit in range(SUITS):
        for rank in range(1, RANKS + 1):
            result.append(meld_vector(suit, (rank, rank, rank)))
        for rank in range(1, RANKS - 1):
            result.append(meld_vector(suit, (rank, rank + 1, rank + 2)))
    return tuple(result)


MELDS = all_meld_vectors()


@lru_cache(maxsize=100000)
def melds_in_region(counts: tuple[int, ...], suit: int, left: int, right: int) -> tuple[tuple[int, ...], ...]:
    result = []
    for rank in range(left, right + 1):
        v = meld_vector(suit, (rank, rank, rank))
        if all(counts[i] >= v[i] for i in range(TYPES)):
            result.append(v)
    for rank in range(left, right - 1):
        v = meld_vector(suit, (rank, rank + 1, rank + 2))
        if all(counts[i] >= v[i] for i in range(TYPES)):
            result.append(v)
    return tuple(result)


@lru_cache(maxsize=100000)
def has_meld(counts: tuple[int, ...]) -> bool:
    return bool(melds_in_region(counts, 0, 1, 9) or any(
        all(counts[i] >= v[i] for i in range(TYPES)) for v in MELDS
    ))


def choose_meld(
    counts: tuple[int, ...],
    rng: TieBreakRNG,
    *,
    player: int,
    round_no: int,
    event: str,
) -> tuple[int, ...]:
    candidates = []
    for v in MELDS:
        if all(counts[i] >= v[i] for i in range(TYPES)):
            candidates.append(v)
    candidates.sort()
    if not candidates:
        raise ValueError("no meld available")
    return rng.choose(candidates, player=player, round_no=round_no, event=event)


def _local_options() -> tuple[tuple[tuple[int, ...], ...], ...]:
    """All distinct one-suit vectors using exactly k melds, k <= 4."""

    local_melds = []
    for rank in range(1, RANKS + 1):
        v = [0] * RANKS
        v[rank - 1] = 3
        local_melds.append(tuple(v))
    for rank in range(1, RANKS - 1):
        v = [0] * RANKS
        v[rank - 1 : rank + 2] = [1, 1, 1]
        local_melds.append(tuple(v))

    options = [set() for _ in range(5)]
    options[0].add((0,) * RANKS)

    def visit(start: int, depth: int, value: tuple[int, ...]) -> None:
        if depth == 4:
            return
        for index in range(start, len(local_melds)):
            meld = local_melds[index]
            combined = tuple(x + y for x, y in zip(value, meld))
            if max(combined) > COPIES:
                continue
            options[depth + 1].add(combined)
            visit(index, depth + 1, combined)

    visit(0, 0, (0,) * RANKS)
    return tuple(tuple(sorted(group)) for group in options)


LOCAL_OPTIONS = _local_options()


@lru_cache(maxsize=None)
def local_overlap_values(hand: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(
        max(sum(min(x, y) for x, y in zip(hand, option)) for option in options)
        for options in LOCAL_OPTIONS
    )


@lru_cache(maxsize=None)
def local_meld_feasibility(hand: tuple[int, ...]) -> tuple[bool, ...]:
    return tuple(
        any(all(h >= x for h, x in zip(hand, option)) for option in options)
        for options in LOCAL_OPTIONS
    )


class MeldSolver:
    """Exact maximum disjoint-meld calculations for a 12-card hand."""

    @staticmethod
    @lru_cache(maxsize=None)
    def max_overlap(hand: tuple[int, ...]) -> int:
        per_suit = []
        for suit in range(SUITS):
            hs = hand[suit * RANKS : (suit + 1) * RANKS]
            per_suit.append(local_overlap_values(hs))
        dp = [0] + [-10**9] * 4
        for values in per_suit:
            new = [-10**9] * 5
            for used in range(5):
                if dp[used] < 0:
                    continue
                for extra in range(5 - used):
                    new[used + extra] = max(new[used + extra], dp[used] + values[extra])
            dp = new
        return dp[4]

    @classmethod
    def distance(cls, hand: tuple[int, ...]) -> int:
        if count_sum(hand) != CAPACITY:
            raise ValueError("distance expects 12 cards")
        return CAPACITY - cls.max_overlap(hand)

    @staticmethod
    @lru_cache(maxsize=None)
    def max_melds(hand: tuple[int, ...]) -> int:
        possible = []
        for suit in range(SUITS):
            hs = hand[suit * RANKS : (suit + 1) * RANKS]
            possible.append(local_meld_feasibility(hs))
        dp = [True] + [False] * 4
        for values in possible:
            new = [False] * 5
            for used in range(5):
                if not dp[used]:
                    continue
                for extra in range(5 - used):
                    new[used + extra] |= values[extra]
            dp = new
        return max(i for i, ok in enumerate(dp) if ok)


def exact_meld_count(tiles: Sequence[int]) -> int:
    if len(tiles) > CAPACITY:
        raise ValueError("terminal hand exceeds capacity")
    return MeldSolver.max_melds(counts_of(tiles))


class PlayerBase:
    def __init__(self, player: int, rng: TieBreakRNG):
        self.player = player
        self.rng = rng
        self.hand = (0,) * TYPES
        self.seen = [0] * TYPES
        self.discards: list[int] = []

    def draw(self, tile: int, round_no: int) -> None:
        self.seen[tile] += 1
        if self.seen[tile] > COPIES:
            raise ValueError("seen inventory exceeded")
        self.hand = add_one(self.hand, tile)
        if count_sum(self.hand) > CAPACITY:
            self.process_overflow(round_no)

    def process_overflow(self, round_no: int) -> None:
        raise NotImplementedError

    def final_melds(self) -> int:
        return MeldSolver.max_melds(self.hand)


class GreedyPlayer(PlayerBase):
    """距离优先、有效张数次优的在线算法。"""

    def _effective_count(self, after_discard: tuple[int, ...], d: int) -> int:
        total = 0
        for tile, seen in enumerate(self.seen):
            stock = COPIES - seen
            if stock <= 0:
                continue
            drawn = add_one(after_discard, tile)
            best_after = 10**9
            for discard in range(TYPES):
                if drawn[discard] <= 0:
                    continue
                best_after = min(best_after, MeldSolver.distance(remove_one(drawn, discard)))
            if best_after < d:
                total += stock
        return total

    def process_overflow(self, round_no: int) -> None:
        distances: dict[int, int] = {}
        for discard in range(TYPES):
            if self.hand[discard] <= 0:
                continue
            after = remove_one(self.hand, discard)
            distances[discard] = MeldSolver.distance(after)
        best_distance = min(distances.values())
        candidates = [discard for discard, distance in distances.items() if distance == best_distance]
        effective = {discard: self._effective_count(remove_one(self.hand, discard), best_distance)
                     for discard in candidates}
        best_effective = max(effective.values())
        candidates = [discard for discard in candidates if effective[discard] == best_effective]
        candidates.sort()
        discard = self.rng.choose(
            candidates,
            player=self.player,
            round_no=round_no,
            event=f"greedy-discard:{round_no}",
        )
        self.hand = remove_one(self.hand, discard)
        self.discards.append(discard)


def interval_candidates(suit: int) -> tuple[tuple[int, int, int], ...]:
    # A slot may use any interval contained in one side of one of the four
    # cut points. The union is the intervals contained in [1,6] or [4,9].
    intervals = {
        (suit, left, right)
        for left in range(1, RANKS + 1)
        for right in range(left + 2, RANKS + 1)
        if right <= 6 or left >= 4
    }
    return tuple(sorted(intervals))


def region_counts(counts: tuple[int, ...], suit: int, left: int, right: int) -> tuple[int, ...]:
    return counts[suit * RANKS + left - 1 : suit * RANKS + right]


def interval_key(interval: tuple[int, int, int]) -> tuple[int, int, int]:
    return interval


@lru_cache(maxsize=200000)
def completion_types(
    selected: tuple[int, ...],
    remaining: tuple[int, ...],
    suit: int,
    left: int,
    right: int,
) -> tuple[int, ...]:
    result = []
    for rank in range(left, right + 1):
        meld = meld_vector(suit, (rank, rank, rank))
        if sum(max(0, meld[i] - selected[i]) for i in range(TYPES)) == 1:
            missing = next(i for i in range(TYPES) if meld[i] > selected[i])
            if remaining[missing] > 0:
                result.append(missing)
    for rank in range(left, right - 1):
        meld = meld_vector(suit, (rank, rank + 1, rank + 2))
        missing = [i for i in range(TYPES) if meld[i] > selected[i]]
        if len(missing) == 1:
            if remaining[missing[0]] > 0:
                result.append(missing[0])
    return tuple(sorted(set(result)))


def triple_vectors(pool: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    candidates = set()
    for a in range(TYPES):
        if pool[a] <= 0:
            continue
        for b in range(a, TYPES):
            if pool[b] <= (a == b):
                continue
            for c in range(b, TYPES):
                need = [0] * TYPES
                need[a] += 1
                need[b] += 1
                need[c] += 1
                if all(need[i] <= pool[i] for i in range(TYPES)):
                    candidates.add(tuple(need))
    return tuple(sorted(candidates))


def triple_width(
    triple: tuple[int, ...],
    remaining: tuple[int, ...],
    suit: int,
    left: int,
    right: int,
) -> int:
    full_selected = [0] * TYPES
    full_remaining = [0] * TYPES
    for offset, value in enumerate(triple):
        full_selected[tile_code(suit, left + offset)] = value
    for offset, value in enumerate(remaining):
        full_remaining[tile_code(suit, left + offset)] = value
    completions = completion_types(tuple(full_selected), tuple(full_remaining), suit, left, right)
    return sum(full_remaining[i] for i in completions)


def choose_best_triple(
    pool: tuple[int, ...],
    remaining: tuple[int, ...],
    suit: int,
    left: int,
    right: int,
    rng: TieBreakRNG,
    *,
    player: int,
    round_no: int,
    event: str,
) -> tuple[int, ...]:
    candidates = triple_vectors_local(pool)
    if not candidates:
        raise ValueError("a slot needs at least three available cards")
    widths = [triple_width(c, remaining, suit, left, right) for c in candidates]
    best = max(widths)
    tied = [c for c, width in zip(candidates, widths) if width == best]
    tied.sort()
    return rng.choose(tied, player=player, round_no=round_no, event=event)


def floor_score(probability: Fraction) -> Fraction:
    return Fraction((Q * probability).numerator // (Q * probability).denominator, Q)


class SlotScorer:
    """Exact conditional success probability of one slot."""

    def __init__(
        self,
        rng: TieBreakRNG,
        player: int,
        round_no: int,
        slot_key: str,
    ):
        self.rng = rng
        self.player = player
        self.round_no = round_no
        self.slot_key = slot_key

    def _state_tag(self, counts: tuple[int, ...]) -> str:
        return ",".join(map(str, counts))

    def choose_face(self, pool: tuple[int, ...], event: str) -> tuple[int, ...]:
        candidates = [v for v in MELDS if all(pool[i] >= v[i] for i in range(TYPES))]
        candidates.sort()
        return self.rng.choose(candidates, player=self.player, round_no=self.round_no, event=event)

    def success_probability(
        self,
        hand: tuple[int, ...],
        seen: tuple[int, ...],
        suit: int,
        left: int,
        right: int,
        b: int = 2,
    ) -> Fraction:
        initial = region_counts(hand, suit, left, right)
        stock_full = tuple(COPIES - seen[suit * RANKS + left - 1 + i] for i in range(right - left + 1))
        if any(x < 0 for x in stock_full):
            raise ValueError("invalid stock")
        initial_total = sum(initial)
        stock_total = sum(stock_full)
        total_unknown = 108 - sum(seen)
        if total_unknown != 95:
            raise ValueError("slot scoring is defined at the first discard")
        future = ROUNDS - 13

        def to_full(local: tuple[int, ...]) -> tuple[int, ...]:
            result = [0] * TYPES
            for offset, value in enumerate(local):
                result[tile_code(suit, left + offset)] = value
            return tuple(result)

        def local_completion(selected: tuple[int, ...], remaining: tuple[int, ...]) -> tuple[int, ...]:
            full_selected = to_full(selected)
            full_remaining = to_full(remaining)
            full = completion_types(full_selected, full_remaining, suit, left, right)
            return tuple(i - suit * RANKS - left + 1 for i in full)

        def local_width(selected: tuple[int, ...], remaining: tuple[int, ...]) -> int:
            return sum(remaining[i] for i in local_completion(selected, remaining))

        def choose_local(pool: tuple[int, ...], remaining: tuple[int, ...], label: str) -> tuple[int, ...]:
            candidates = triple_vectors_local(pool)
            widths = [local_width(c, remaining) for c in candidates]
            best = max(widths)
            tied = [c for c, width in zip(candidates, widths) if width == best]
            tied.sort()
            return self.rng.choose(
                tied,
                player=self.player,
                round_no=self.round_no,
                event=f"{label}:{self._state_tag(pool)}:{self._state_tag(remaining)}",
            )

        @lru_cache(maxsize=None)
        def failure_selected(
            draws: int,
            selected: tuple[int, ...],
            retries: int,
            remaining: tuple[int, ...],
        ) -> Fraction:
            if draws == 0:
                return Fraction(1)
            n = sum(remaining)
            if n <= 0:
                return Fraction(1)
            if retries == 0:
                c = sum(remaining[i] for i in local_completion(selected, remaining))
                if draws > n:
                    return Fraction(0)
                return Fraction(comb(n - c, draws), comb(n, draws)) if n - c >= draws else Fraction(0)
            result = Fraction(0)
            for tile, copies in enumerate(remaining):
                if copies <= 0:
                    continue
                next_remaining = list(remaining)
                next_remaining[tile] -= 1
                next_remaining = tuple(next_remaining)
                offset = tile
                trial = list(selected)
                trial[offset] += 1
                trial = tuple(trial)
                if has_meld(to_full(trial)):
                    continue
                next_selected = choose_local(
                    trial,
                    next_remaining,
                    f"slot-reselect:{self.slot_key}:{retries}",
                )
                result += Fraction(copies, n) * failure_selected(
                    draws - 1, next_selected, retries - 1, next_remaining
                )
            return result

        def failure_given_region_draws(draws: int) -> Fraction:
            if draws < 0 or draws > stock_total:
                return Fraction(1)
            if initial_total >= 4:
                full_initial = to_full(initial)
                full_stock = to_full(stock_full)
                if has_meld(full_initial):
                    return Fraction(0)
                selected = choose_local(
                    initial,
                    stock_full,
                    f"slot-initial:{self.slot_key}",
                )
                return failure_selected(draws, selected, b, stock_full)
            needed = 4 - initial_total
            if draws < needed:
                return Fraction(1)
            result = Fraction(0)
            denominator = comb(stock_total, needed)
            for sample, weight in multiset_samples(stock_full, needed):
                pool = tuple(x + y for x, y in zip(initial, sample))
                if has_meld(to_full(pool)):
                    continue
                remaining = tuple(x - y for x, y in zip(stock_full, sample))
                selected = choose_local(
                    pool,
                    remaining,
                    f"slot-initial:{self.slot_key}",
                )
                result += Fraction(weight, denominator) * failure_selected(
                    draws - needed, selected, b, remaining
                )
            return result

        result = Fraction(0)
        denominator = comb(total_unknown, future)
        for m in range(max(0, future - (total_unknown - stock_total)), min(stock_total, future) + 1):
            probability = Fraction(comb(stock_total, m) * comb(total_unknown - stock_total, future - m), denominator)
            result += probability * (1 - failure_given_region_draws(m))
        return result


@lru_cache(maxsize=None)
def triple_vectors_local(pool: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    result = set()
    for a in range(len(pool)):
        for b in range(a, len(pool)):
            for c in range(b, len(pool)):
                need = [0] * len(pool)
                need[a] += 1
                need[b] += 1
                need[c] += 1
                if all(need[i] <= pool[i] for i in range(len(pool))):
                    result.add(tuple(need))
    return tuple(sorted(result))


@lru_cache(maxsize=20000)
def multiset_samples(stock: tuple[int, ...], total: int) -> tuple[tuple[tuple[int, ...], int], ...]:
    """All unordered samples of ``total`` cards from a local inventory."""

    result: list[tuple[tuple[int, ...], int]] = []
    current = [0] * len(stock)

    def visit(index: int, left_to_choose: int, weight: int) -> None:
        if index == len(stock):
            if left_to_choose == 0:
                result.append((tuple(current), weight))
            return
        for take in range(min(stock[index], left_to_choose) + 1):
            current[index] = take
            visit(index + 1, left_to_choose - take, weight * comb(stock[index], take))
        current[index] = 0

    visit(0, total, 1)
    return tuple(result)


def clear_simulation_caches() -> None:
    """Clear process-level memoization used by one or more simulated games.

    The cached functions are pure. Clearing them changes only reuse between
    games, so it is safe for a batch worker to call this at a fixed interval.
    The nested cache inside ``SlotScorer.success_probability`` is local to one
    scoring call and is released when that call returns.
    """

    for function in (
        melds_in_region,
        has_meld,
        local_overlap_values,
        local_meld_feasibility,
        MeldSolver.max_overlap,
        MeldSolver.max_melds,
        completion_types,
        triple_vectors_local,
        multiset_samples,
    ):
        function.cache_clear()


@dataclass(frozen=True)
class SlotPlan:
    intervals: tuple[tuple[int, int, int], ...]
    prelocked: tuple[tuple[int, ...] | None, ...] = ()

    @property
    def sort_key(self) -> tuple:
        locks = tuple(() if lock is None else lock for lock in self.prelocked)
        return self.intervals, locks


@dataclass
class SlotState:
    suit: int
    left: int
    right: int
    selected: tuple[int, ...] | None = None
    waiting: tuple[int, ...] | None = None
    locked: tuple[int, ...] | None = None
    retries_left: int = 2

    @property
    def key(self) -> str:
        return f"{self.suit}:{self.left}:{self.right}"


class FourSlotPlayer(PlayerBase):
    def __init__(self, player: int, rng: TieBreakRNG):
        super().__init__(player, rng)
        self.slots: list[SlotState] = []
        self._score_cache: dict[tuple[tuple[int, ...], tuple[int, ...], tuple[int, int, int]], Fraction] = {}

    def _slot_score(self, interval: tuple[int, int, int], hand: tuple[int, ...] | None = None) -> Fraction:
        active_hand = hand or self.hand
        key = (active_hand, tuple(self.seen), interval)
        cached = self._score_cache.get(key)
        if cached is not None:
            return cached
        suit, left, right = interval
        scorer = SlotScorer(self.rng, self.player, 13, f"{suit}:{left}:{right}")
        probability = scorer.success_probability(active_hand, tuple(self.seen), suit, left, right)
        result = floor_score(probability)
        self._score_cache[key] = result
        return result

    def _interval_faces(self, interval: tuple[int, int, int], hand: tuple[int, ...]) -> list[tuple[int, ...]]:
        suit, left, right = interval
        faces = melds_in_region(hand, suit, left, right)
        return sorted(faces)

    @staticmethod
    def _separated_pair(first: tuple[int, int, int], second: tuple[int, int, int]) -> bool:
        if first[0] != second[0]:
            return False
        return any(
            (first[2] <= cut < second[1]) or (second[2] <= cut < first[1])
            for cut in range(3, 7)
        )

    @staticmethod
    def _six_regions(interval: tuple[int, int, int]) -> tuple[tuple[int, int], ...]:
        _, left, right = interval
        result = []
        if right <= 6:
            result.append((1, 6))
        if left >= 4:
            result.append((4, 9))
        return tuple(result)

    def _local_options_for(self, suit: int) -> dict[int, list[tuple[Fraction, SlotPlan]]]:
        intervals = interval_candidates(suit)
        scores = {interval: self._slot_score(interval) for interval in intervals}
        options: dict[int, list[tuple[Fraction, SlotPlan]]] = {0: [(Fraction(0), SlotPlan(()))], 1: [], 2: []}
        for interval in intervals:
            options[1].append((scores[interval], SlotPlan((interval,), (None,))))
        for first, second in combinations(intervals, 2):
            if self._separated_pair(first, second):
                pair = tuple(sorted((first, second)))
                options[2].append((scores[first] + scores[second], SlotPlan(pair, (None, None))))

        # A face already present in a six-type side may be locked first. The
        # second slot then uses the same side with the three locked cards
        # removed from the available hand. This includes equal intervals.
        special_seen = set()
        for lock_interval in intervals:
            faces = self._interval_faces(lock_interval, self.hand)
            if not faces:
                continue
            for six in self._six_regions(lock_interval):
                for other in intervals:
                    if other[1] < six[0] or other[2] > six[1]:
                        continue
                    lock = self.rng.choose(
                        faces,
                        player=self.player,
                        round_no=13,
                        event=f"slot-plan-lock:{lock_interval}:{other}",
                    )
                    key = (lock_interval, other, lock)
                    if key in special_seen:
                        continue
                    special_seen.add(key)
                    remaining_hand = subtract_counts(self.hand, lock)
                    score = Fraction(1) + self._slot_score(other, remaining_hand)
                    options[2].append((score, SlotPlan((lock_interval, other), (lock, None))))
        for count in (1, 2):
            best = max(score for score, _ in options[count])
            options[count] = [(score, plan) for score, plan in options[count] if score == best]
            options[count].sort(key=lambda item: item[1].sort_key)
        return options

    def _choose_plan(self, round_no: int) -> list[SlotState]:
        options = [self._local_options_for(suit) for suit in range(SUITS)]
        allocations = []
        for a in range(3):
            for b in range(3):
                for c in range(3):
                    if a + b + c != 4:
                        continue
                    score = options[0][a][0][0] + options[1][b][0][0] + options[2][c][0][0]
                    allocations.append((score, (a, b, c)))
        best_score = max(score for score, _ in allocations)
        tied_allocations = sorted(allocation for score, allocation in allocations if score == best_score)
        allocation = self.rng.choose(
            tied_allocations,
            player=self.player,
            round_no=round_no,
            event="slot-allocation",
        )
        result = []
        for suit, count in enumerate(allocation):
            if count == 0:
                continue
            tied_plans = [plan for score, plan in options[suit][count] if score == options[suit][count][0][0]]
            tied_plans.sort(key=lambda plan: plan.sort_key)
            chosen = self.rng.choose(
                tied_plans,
                player=self.player,
                round_no=round_no,
                event=f"slot-plan:{suit}:{count}",
            )
            locks = chosen.prelocked or (None,) * len(chosen.intervals)
            result.extend(
                SlotState(*interval, locked=lock)
                for interval, lock in zip(chosen.intervals, locks)
            )
        return result

    def _initialize_slot(self, slot: SlotState, round_no: int) -> None:
        blocked = [0] * TYPES
        for other in self.slots:
            if other is slot or other.locked is None:
                continue
            for i, value in enumerate(other.locked):
                blocked[i] += value
        available_hand = subtract_counts(self.hand, tuple(blocked))
        if slot.locked is not None:
            return
        pool = available_hand[
            slot.suit * RANKS + slot.left - 1 : slot.suit * RANKS + slot.right
        ]
        full_pool = [0] * TYPES
        for offset, value in enumerate(pool):
            full_pool[tile_code(slot.suit, slot.left + offset)] = value
        full_pool_tuple = tuple(full_pool)
        if has_meld(full_pool_tuple):
            slot.locked = choose_meld(
                full_pool_tuple,
                self.rng,
                player=self.player,
                round_no=round_no,
                event=f"slot-lock:{slot.key}",
            )
            return
        if sum(pool) >= 4:
            remaining = tuple(COPIES - self.seen[tile_code(slot.suit, slot.left + i)] for i in range(slot.right - slot.left + 1))
            slot.selected = choose_best_triple(
                pool,
                remaining,
                slot.suit,
                slot.left,
                slot.right,
                self.rng,
                player=self.player,
                round_no=13,
                event=f"slot-initial:{slot.key}:{','.join(map(str, pool))}:{','.join(map(str, remaining))}",
            )
        else:
            slot.waiting = pool

    def _protected_counts(self) -> tuple[int, ...]:
        result = [0] * TYPES
        for slot in self.slots:
            value = slot.locked or slot.selected or slot.waiting
            if value is None:
                continue
            if len(value) == TYPES:
                for i, x in enumerate(value):
                    result[i] += x
            else:
                for offset, x in enumerate(value):
                    result[tile_code(slot.suit, slot.left + offset)] += x
        return tuple(result)

    def _process_slot_draw(self, slot: SlotState, tile: int, round_no: int) -> None:
        if slot.locked is not None or suit_of(tile) != slot.suit or not slot.left <= rank_of(tile) <= slot.right:
            return
        offset = rank_of(tile) - slot.left
        if slot.waiting is not None:
            pool = list(slot.waiting)
            pool[offset] += 1
            pool_tuple = tuple(pool)
            full_pool = [0] * TYPES
            for i, value in enumerate(pool_tuple):
                full_pool[tile_code(slot.suit, slot.left + i)] = value
            if has_meld(tuple(full_pool)):
                slot.locked = choose_meld(
                    tuple(full_pool), self.rng, player=self.player, round_no=13, event=f"slot-lock:{slot.key}:{round_no}"
                )
                slot.waiting = None
            elif sum(pool_tuple) >= 4:
                remaining = tuple(COPIES - self.seen[tile_code(slot.suit, slot.left + i)] for i in range(len(pool_tuple)))
                slot.selected = choose_best_triple(
                    pool_tuple, remaining, slot.suit, slot.left, slot.right, self.rng,
                    player=self.player, round_no=13,
                    event=f"slot-initial:{slot.key}:{','.join(map(str, pool_tuple))}:{','.join(map(str, remaining))}",
                )
                slot.waiting = None
            else:
                slot.waiting = pool_tuple
            return
        if slot.selected is None:
            return
        selected = list(slot.selected)
        selected[offset] += 1
        pool = tuple(selected)
        full_pool = [0] * TYPES
        for i, value in enumerate(pool):
            full_pool[tile_code(slot.suit, slot.left + i)] = value
        if has_meld(tuple(full_pool)):
            slot.locked = choose_meld(
                tuple(full_pool), self.rng, player=self.player, round_no=13, event=f"slot-lock:{slot.key}:{round_no}"
            )
            slot.selected = None
            return
        if slot.retries_left > 0:
            remaining = tuple(COPIES - self.seen[tile_code(slot.suit, slot.left + i)] for i in range(len(pool)))
            slot.selected = choose_best_triple(
                pool, remaining, slot.suit, slot.left, slot.right, self.rng,
                player=self.player, round_no=13,
                event=(f"slot-reselect:{slot.key}:{slot.retries_left}:"
                       f"{','.join(map(str, pool))}:{','.join(map(str, remaining))}"),
            )
            slot.retries_left -= 1

    def process_overflow(self, round_no: int) -> None:
        raise RuntimeError("FourSlotPlayer.draw handles overflow and slot updates")

    def draw(self, tile: int, round_no: int) -> None:
        self.seen[tile] += 1
        if self.seen[tile] > COPIES:
            raise ValueError("seen inventory exceeded")
        self.hand = add_one(self.hand, tile)
        if not self.slots and count_sum(self.hand) == CAPACITY + 1:
            self.slots = self._choose_plan(round_no)
            for slot in self.slots:
                self._initialize_slot(slot, round_no)
        elif self.slots:
            for slot in self.slots:
                self._process_slot_draw(slot, tile, round_no)
        if count_sum(self.hand) > CAPACITY:
            protected = self._protected_counts()
            candidates = [i for i in range(TYPES) if self.hand[i] > protected[i]]
            if not candidates:
                raise RuntimeError("four-slot capacity invariant violated")
            candidates.sort()
            discard = self.rng.choose(
                candidates,
                player=self.player,
                round_no=round_no,
                event=f"slot-filler-discard:{round_no}",
            )
            self.hand = remove_one(self.hand, discard)
            self.discards.append(discard)


def canonical_wall() -> list[int]:
    return [tile_code(suit, rank) for suit in range(SUITS) for rank in range(1, RANKS + 1) for _ in range(COPIES)]


def wall_word(master_seed: int, position: int, counter: int = 0) -> int:
    # Domain-separated deterministic word for the Fisher-Yates wall shuffle.
    import hashlib
    import hmac
    key = ("integer:" + str(master_seed)).encode("ascii")
    message = b"OnlineAlgorithm/random_prefix27/wall/v1" + position.to_bytes(4, "big") + counter.to_bytes(8, "big")
    return int.from_bytes(hmac.new(key, message, hashlib.sha256).digest()[:16], "big")


def wall_randbelow(master_seed: int, n: int, position: int) -> int:
    modulus = 1 << 128
    limit = modulus - modulus % n
    counter = 0
    while True:
        word = wall_word(master_seed, position, counter)
        if word < limit:
            return word % n
        counter += 1


def shuffled_wall(master_seed: int) -> tuple[int, ...]:
    wall = canonical_wall()
    for i in range(len(wall) - 1, 0, -1):
        j = wall_randbelow(master_seed, i + 1, i)
        wall[i], wall[j] = wall[j], wall[i]
    return tuple(wall)


@dataclass(frozen=True)
class GameResult:
    seed: int
    wall: tuple[int, ...]
    hands: tuple[tuple[int, ...], ...]
    meld_counts: tuple[int, ...]
    discards: tuple[tuple[int, ...], ...]


def simulate_game(seed: int) -> GameResult:
    rng = TieBreakRNG(seed)
    players: list[PlayerBase] = [
        GreedyPlayer(1, rng),
        FourSlotPlayer(2, rng),
        GreedyPlayer(3, rng),
        FourSlotPlayer(4, rng),
    ]
    wall = shuffled_wall(seed)
    for index, tile in enumerate(wall):
        player_index = index % 4
        round_no = index // 4 + 1
        players[player_index].draw(tile, round_no)
    return GameResult(
        seed=seed,
        wall=wall,
        hands=tuple(player.hand for player in players),
        meld_counts=tuple(player.final_melds() for player in players),
        discards=tuple(tuple(player.discards) for player in players),
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="simulate one four-player mahjong game")
    parser.add_argument("seed", nargs="?", type=int, default=20261222)
    result = simulate_game(parser.parse_args().seed)
    print(result.meld_counts)
