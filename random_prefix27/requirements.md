# 模拟牌局的运行依赖

本文件说明四人牌局模拟器和并行批量模拟器的运行要求。模拟器位于
`random_prefix27/`，不依赖当前目录之外的历史资料。

## 1. 必需环境

- Python 3.9 或更新版本。推荐 Python 3.10 及更新版本。
- Python 标准库。程序使用 `argparse`、`csv`、`dataclasses`、`functools`、`fractions`、`hashlib`、`hmac`、`itertools`、`math`、`multiprocessing`、`pathlib`、`statistics`、`time` 和 `concurrent.futures`。
- 一个可写的输出目录。批量模拟默认写入 `random_prefix27/results.csv`。

不需要安装 NumPy、Pandas、SciPy、麻将专用库或其他第三方 Python 包。仓库中没有 `pip` 依赖清单，使用系统 Python 即可运行。

## 2. 主线文件

运行模拟时需要保留以下文件，建议从仓库根目录执行命令。

| 文件 | 用途 |
| --- | --- |
| `random_prefix27/simulator.py` | 四位玩家、牌墙、摸牌弃牌流程和终局面子计算 |
| `random_prefix27/simulation_rng.py` | 基于 HMAC-SHA256 的玩家级平局随机流 |
| `random_prefix27/simulate_many.py` | 多副独立牌墙的并行运行、CSV 写入和统计汇总 |
| `random_prefix27/simulation.md` | 牌局规则、运行入口和参数说明 |
| `random_prefix27/simulation_randomness.md` | 随机种子、平局处理和复现约定 |

理论证明文件不是模拟器的运行依赖。`archive/`、30 张模型文件和旧 DRGM 文件也不参与模拟。

## 3. 单局模拟

从仓库根目录执行：

```bash
python3 -m random_prefix27.simulator 20261222
```

主种子是一个非负整数。相同代码版本、相同牌墙洗牌规则和相同主种子会得到相同的牌墙、平局选择和终局结果。

## 4. 并行批量模拟

批量模拟使用 Python 多进程。需要足够的 CPU 核心数和内存，`--workers` 不应超过远程机器适合并行运行的进程数。

```bash
python3 -m random_prefix27.simulate_many \
  --games 10000 \
  --start-seed 20261222 \
  --workers 16 \
  --output results.csv \
  --chunksize 1 \
  --cache-clear-interval 32
```

参数要求如下：

- `--games` 是要运行的牌墙数量，必须为非负整数。
- `--start-seed` 生成连续主种子 `start_seed, ..., start_seed + games - 1`。
- `--workers` 是并行进程数，必须为正整数。
- `--output` 指定 CSV 路径，父目录必须可创建或已存在。
- `--chunksize` 是进程池分发批次大小，必须为正整数。
- `--cache-clear-interval` 是每个 worker 清除进程级算法缓存的局数，默认为 32。清除缓存不会改变结果，只影响跨局缓存复用和运行时间。
- `--resume` 读取已有 CSV，并跳过其中已经出现的种子。

输出 CSV 的每行包含 `seed` 和 `player1_melds` 至 `player4_melds` 五列。每局实际保留的模拟结果是四位玩家的终局面子数，策略均值和差值只在汇总时计算。

Linux 和 macOS 通常使用 `fork` 启动进程。没有 `fork` 的平台会自动回退到 `spawn`。批量入口必须使用 `python3 -m random_prefix27.simulate_many` 形式，以保证子进程能够正确导入模块。

## 5. 可选检查

运行理论公式复核和 Python 语法检查不属于牌局模拟的必要步骤，但适合在远程机器首次运行前执行：

```bash
python3 -B random_prefix27/checks/verify.py
python3 -m py_compile random_prefix27/*.py random_prefix27/checks/*.py
```

这些命令同样只使用 Python 标准库。

## 6. 不需要的服务和权限

- 不需要网络访问、数据库、浏览器或图形界面。
- 不需要安装系统级麻将软件。
- 不需要访问其他玩家的手牌或弃牌数据。
- 只需要读取仓库文件和写入指定 CSV 输出文件的权限。
