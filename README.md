# 在线面子保留问题

当前研究的是均匀随机麻将牌山前 27 张的在线决策。手牌容量为 12，收益按终局能同时组成的面子数计算。

- [27 张模型的定理、引理索引和证明](random_prefix27/README.md)
- [证明方法与计算依赖检查](random_prefix27/audit.md)
- [四人模拟器与并行运行说明](random_prefix27/simulation.md)
- [模拟牌局运行依赖](random_prefix27/requirements.md)

主线代码、理论证明和模拟器均位于 `random_prefix27/`。研究模型统一采用 108 张随机牌山的前 27 张。
