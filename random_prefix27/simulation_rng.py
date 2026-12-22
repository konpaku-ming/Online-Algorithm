"""可复现的四人模拟平局随机器。

该模块只处理平局选择，不负责牌墙洗牌。调用方必须先把同分候选按
固定的规范键排序，再调用 ``choose_index`` 或 ``choose``。同一个主种子、
玩家、轮次和事件标签总是得到同一个索引。不同玩家的索引由消息域分开，
不会共享可变的随机数状态。
"""

from __future__ import annotations

import hashlib
import hmac
import struct
from typing import Sequence, TypeVar


T = TypeVar("T")
_DOMAIN = b"OnlineAlgorithm/random_prefix27/tie-break/v1"
_BITS = 128
_MODULUS = 1 << _BITS


def _field(value: bytes) -> bytes:
    """Encode a byte field without concatenation ambiguity."""

    return struct.pack(">I", len(value)) + value


def _seed_key(master_seed: int) -> bytes:
    if not isinstance(master_seed, int) or isinstance(master_seed, bool):
        raise TypeError("master_seed must be a non-negative integer")
    if master_seed < 0:
        raise ValueError("master_seed must be non-negative")
    return b"integer:" + str(master_seed).encode("ascii")


class TieBreakRNG:
    """由一个主种子派生的玩家级平局随机流。

    ``player`` 使用 1 至 4 的座位编号。``round_no`` 是从 1 开始的摸牌
    轮次。``event`` 是调用方定义的稳定标签，例如 ``"discard"``、
    ``"slot-plan"`` 或 ``"slot-reselect:2"``。事件标签必须在同一轮中
    唯一表示一个平局位置。候选列表由调用方按规范键预先排序。

    每次选择都通过 HMAC-SHA256 和拒绝采样产生无偏的 ``[0, n)`` 索引。
    不维护全局游标，因此一个玩家的调用次数不会改变其他玩家的结果。
    """

    def __init__(self, master_seed: int):
        self._key = _seed_key(master_seed)

    @staticmethod
    def _validate(player: int, round_no: int, event: str, n: int) -> None:
        if player not in (1, 2, 3, 4):
            raise ValueError("player must be one of 1, 2, 3, 4")
        if round_no < 1:
            raise ValueError("round_no must be positive")
        if not isinstance(event, str) or not event:
            raise ValueError("event must be a non-empty string")
        if n < 1 or n >= _MODULUS:
            raise ValueError("n must satisfy 1 <= n < 2**128")

    def _word(self, player: int, round_no: int, event: str, counter: int) -> int:
        message = (
            _DOMAIN
            + _field(struct.pack(">B", player))
            + _field(struct.pack(">I", round_no))
            + _field(event.encode("utf-8"))
            + _field(struct.pack(">Q", counter))
        )
        digest = hmac.new(self._key, message, hashlib.sha256).digest()
        return int.from_bytes(digest[:16], "big")

    def choose_index(self, n: int, *, player: int, round_no: int, event: str) -> int:
        """Return an unbiased deterministic index in ``range(n)``."""

        self._validate(player, round_no, event, n)
        limit = _MODULUS - (_MODULUS % n)
        counter = 0
        while True:
            word = self._word(player, round_no, event, counter)
            if word < limit:
                return word % n
            counter += 1

    def choose(
        self,
        candidates: Sequence[T],
        *,
        player: int,
        round_no: int,
        event: str,
    ) -> T:
        """Choose from a caller-provided canonically sorted candidate sequence."""

        if not candidates:
            raise ValueError("cannot choose from an empty candidate sequence")
        return candidates[
            self.choose_index(len(candidates), player=player, round_no=round_no, event=event)
        ]


def tie_rng(master_seed: int) -> TieBreakRNG:
    """Construct the simulation tie-break generator."""

    return TieBreakRNG(master_seed)
