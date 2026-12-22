"""并行运行多副独立牌墙并汇总终局面子数。

每个独立牌墙使用一个独立主种子。任务函数只返回小型结果记录，避免把
整副牌墙和手牌传回主进程。输出 CSV 可以用 ``--resume`` 继续未完成任务。
"""

from __future__ import annotations

import argparse
import csv
import math
import multiprocessing as mp
import os
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Iterable

try:
    from .simulator import clear_simulation_caches, simulate_game
except ImportError:  # pragma: no cover - direct script execution
    from simulator import clear_simulation_caches, simulate_game


FIELDS = (
    "seed",
    "player1_melds",
    "player2_melds",
    "player3_melds",
    "player4_melds",
    "greedy_mean",
    "four_slot_mean",
    "difference",
)

DEFAULT_CACHE_CLEAR_INTERVAL = 32
_worker_cache_clear_interval = DEFAULT_CACHE_CLEAR_INTERVAL
_worker_games_since_clear = 0


def initialize_worker(cache_clear_interval: int) -> None:
    """Initialize cache policy independently in every process-pool worker."""

    global _worker_cache_clear_interval, _worker_games_since_clear
    _worker_cache_clear_interval = cache_clear_interval
    _worker_games_since_clear = 0


def run_seed(seed: int) -> tuple[int, int, int, int, int, float, float, float]:
    global _worker_games_since_clear
    try:
        result = simulate_game(seed)
        m1, m2, m3, m4 = result.meld_counts
        greedy = (m1 + m3) / 2.0
        four_slot = (m2 + m4) / 2.0
        return seed, m1, m2, m3, m4, greedy, four_slot, greedy - four_slot
    finally:
        _worker_games_since_clear += 1
        if _worker_games_since_clear >= _worker_cache_clear_interval:
            clear_simulation_caches()
            _worker_games_since_clear = 0


def row_from_tuple(record: tuple[int, int, int, int, int, float, float, float]) -> dict[str, object]:
    return dict(zip(FIELDS, record))


def read_existing(path: Path) -> tuple[list[dict[str, str]], set[int]]:
    if not path.exists():
        return [], set()
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    seeds = {int(row["seed"]) for row in rows}
    return rows, seeds


def write_row(stream, record: tuple[int, int, int, int, int, float, float, float]) -> None:
    writer = csv.DictWriter(stream, fieldnames=FIELDS)
    writer.writerow(row_from_tuple(record))
    stream.flush()


def summarize(rows: Iterable[dict[str, object]]) -> dict[str, float | int]:
    differences = [float(row["difference"]) for row in rows]
    greedy = [float(row["greedy_mean"]) for row in rows]
    four_slot = [float(row["four_slot_mean"]) for row in rows]
    n = len(differences)
    if n == 0:
        return {"games": 0}
    sd = statistics.stdev(differences) if n >= 2 else 0.0
    se = sd / math.sqrt(n) if n >= 2 else 0.0
    return {
        "games": n,
        "greedy_mean": statistics.fmean(greedy),
        "four_slot_mean": statistics.fmean(four_slot),
        "difference_mean": statistics.fmean(differences),
        "difference_sd": sd,
        "difference_se": se,
        "difference_ci95_low": statistics.fmean(differences) - 1.96 * se,
        "difference_ci95_high": statistics.fmean(differences) + 1.96 * se,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="parallel four-player mahjong simulations")
    parser.add_argument("--games", type=int, default=10_000)
    parser.add_argument("--start-seed", type=int, default=20_261_222)
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--output", type=Path, default=Path("random_prefix27/results.csv"))
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--chunksize", type=int, default=1)
    parser.add_argument(
        "--cache-clear-interval",
        type=int,
        default=DEFAULT_CACHE_CLEAR_INTERVAL,
        help="clear process-level simulation caches after this many games per worker",
    )
    args = parser.parse_args()
    if args.games < 0 or args.workers < 1 or args.chunksize < 1 or args.cache_clear_interval < 1:
        raise SystemExit("games, workers, chunksize and cache-clear-interval must be positive")

    existing, existing_seeds = read_existing(args.output) if args.resume else ([], set())
    seeds = [args.start_seed + i for i in range(args.games) if args.start_seed + i not in existing_seeds]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if args.resume and args.output.exists() else "w"
    started = time.monotonic()
    completed = 0
    with args.output.open(mode, newline="", encoding="utf-8") as stream:
        if mode == "w":
            csv.DictWriter(stream, fieldnames=FIELDS).writeheader()
            stream.flush()
        methods = mp.get_all_start_methods()
        context = mp.get_context("fork" if "fork" in methods else "spawn")
        with ProcessPoolExecutor(
            max_workers=args.workers,
            mp_context=context,
            initializer=initialize_worker,
            initargs=(args.cache_clear_interval,),
        ) as executor:
            for record in executor.map(run_seed, seeds, chunksize=args.chunksize):
                write_row(stream, record)
                completed += 1
                if completed % 100 == 0 or completed == len(seeds):
                    elapsed = time.monotonic() - started
                    rate = completed / elapsed if elapsed else 0.0
                    print(f"completed {completed}/{len(seeds)} at {rate:.3f} games/s", flush=True)

    all_rows, _ = read_existing(args.output)
    result = summarize(all_rows)
    result["new_games"] = completed
    result["workers"] = args.workers
    result["cache_clear_interval"] = args.cache_clear_interval
    result["elapsed_seconds"] = time.monotonic() - started
    for key in sorted(result):
        print(f"{key}={result[key]}")


if __name__ == "__main__":
    main()
