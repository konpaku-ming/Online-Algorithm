# 修正目标区间：`1/4≤λ≤3/4` 的在线 charging 方案

本文把目标范围修正为

\frac14\le \lambda=\frac rq\le\frac34.
对所有

主模型为

$$
\operatorname{Tile}(r,q),
\qquad B=3q,
\qquad \operatorname{count}_{\sigma}(\tau)\le4.
$$

结论分成两部分：

1. 一个覆盖整个目标范围的、无前瞻的随机化算法；
2. 一个严格的确定性边界说明：现有确定性算法只能覆盖若干子区间，不能把尚未完成的确定性方案写成全区间定理。

随机化算法面对 oblivious adversary。竞争比采用期望在线收益：

$$
\mathbb E[\operatorname{ALG}(\sigma)]
\ge \frac1\rho\operatorname{OPT}(\sigma).
$$

---

## 1. 共享循环窗口算法

令

$$
a=\min\left\{r,\left\lfloor\frac q4\right\rfloor\right\}.
$$

算法在读入第一张牌以前，均匀随机选择一个长度为 $a$ 的循环区间

$$
I=\{z,z+1,\ldots,z+a-1\}\subseteq\mathbb Z_r.
$$

三种花色使用同一个随机平移 $z$。若牌型 $(s,i)$ 满足 $i\in I$，则该牌型的四张库存全部列为保护牌；区间外牌型没有保护配额。

保护容量为

$$
3\cdot4a=12a\le3q=B.
$$

在线规则如下：

1. 保护牌到达时，只要该牌型的保护库存尚未达到四张，就保留它；
2. 若当前手牌未满，则保留新牌；
3. 若当前手牌已满，则丢弃任意一张未保护牌；新牌未受保护时也可以直接丢弃。

所有选择只依赖随机窗口、当前手牌和当前到牌，不使用未来信息。保护牌永远不会被丢弃。

当 $a=r$ 时，所有牌型都受保护。特别地，当 $\lambda\le1/4$ 时，

$$
12r\le3q,
$$

所有合法输入都能完整保留，竞争比精确为 $1$。

---

## 2. 固定离线最优集合

固定输入 $\sigma$，再固定一个离线最优的互不重叠面子集合

$$
F=F_K\mathbin{\dot\cup}F_S,
$$

其中 $F_K$ 是刻子集合，$F_S$ 是顺子集合。记

$$
m_K=|F_K|,
\qquad
m_S=|F_S|,
\qquad
m=m_K+m_S=\operatorname{OPT}(\sigma).
$$

这里的 $m$ 是该输入的真实离线面子数，不预先替换成 $q$。这点很重要：输入可能很短、牌型分布稀疏，或者最优解主要由顺子组成，因此一般不能假设 $m=q$。

对每个 $f\in F$ 定义指标变量

$$
X_f(I)=
\mathbf 1\{f\text{ 所需的全部牌型都属于 }I\}.
$$

若 $X_f(I)=1$，则 $f$ 所需的所有实际牌都属于受保护牌型。由于保护的是每个牌型的全部四张库存，$f$ 的三张实际牌全部存在于在线最终手牌中。

而 $F$ 中的面子两两不共享实际牌，所以所有满足 $X_f=1$ 的面子可以同时保留。因此逐点有

$$
\operatorname{ALG}(\sigma,I)
\ge \sum_{f\in F}X_f(I).
\tag{2.1}
$$

这正是算法特异性的 charging 入口：不是先对任意最终手牌使用结构界，而是直接把离线面子逐个收费给一个确定的保护事件。

---

## 3. 单个面子的保护概率

### 3.1 刻子

固定刻子只涉及一个牌型。长度为 $a$ 的循环区间包含该牌型的概率为

$$
\Pr[X_f=1]=\frac ar.
\tag{3.1}
$$

### 3.2 顺子

固定顺子涉及三个连续牌型。若 $3\le a<r$，一个长度为 $a$ 的循环区间完整包含这三个牌型，当且仅当起点位于连续的 $a-2$ 个位置之一。因此

$$
\Pr[X_f=1]=\frac{a-2}{r}.
\tag{3.2}
$$

三种花色共享同一个随机平移是算法的统一定义。由于每个面子只属于一门花色，即使三门独立抽样，单个面子的概率仍是式 $(3.2)$；证明只使用线性期望，不需要跨花色独立性。

由式 $(2.1)$、$(3.1)$ 和 $(3.2)$，当 $3\le a<r$ 时，得到

$$
\begin{aligned}
\mathbb E[\operatorname{ALG}(\sigma)]
&\ge \frac ar m_K+\frac{a-2}{r}m_S\\
&=\frac{a-2}{r}\operatorname{OPT}(\sigma)+\frac2r m_K.
\end{aligned}
\tag{3.3}
$$

因此对每个固定输入都有更精细的输入相关比值

$$
\frac{\mathbb E[\operatorname{ALG}(\sigma)]}
     {\operatorname{OPT}(\sigma)}
\ge
\frac{a-2+2\theta_F}{r},
\qquad
\theta_F:=\frac{m_K}{m_K+m_S},
\tag{3.4}
$$

只要 $m>0$。刻子比例越高，算法越好；最坏情况是离线最优集合几乎完全由顺子组成，而不是“OPT 必然有 $q$ 个面子”。

舍去额外的刻子项，得到统一保证

$$
\boxed{
\mathbb E[\operatorname{ALG}(\sigma)]
\ge\frac{a-2}{r}\operatorname{OPT}(\sigma)
}
\qquad (3\le a<r).
\tag{3.5}
$$

从而

$$
\boxed{
\rho_{\mathrm{win}}(r,q)
\le\frac r{a-2},
\qquad
 a=\left\lfloor\frac q4\right\rfloor.
}
\tag{3.6}
$$

---

## 4. 小整数容量的完整定义

当 $a<3$ 时，共享窗口对顺子没有正的逐面子概率。为了让算法对目标范围内的每个有限整数点都有定义，使用以下 fallback：均匀随机选择一个合法面子模板。

- 选中刻子模板时，保护该牌型的全部四张库存；
- 选中顺子模板时，保护三个牌型各自的全部四张库存。

目标区间中 $q\ge4$，所以保护容量分别为 $4$ 和 $12$，都不超过 $B=3q$。合法模板总数为

$$
L=3r+3(r-2)=6r-6.
$$

令 $h_g$ 表示固定离线最优集合 $F$ 中使用模板 $g$ 的面子数。选中模板 $g$ 时，$F$ 中属于 $g$ 的全部实际牌都受到保护，因此在线收益至少增加 $h_g$。于是

$$
\mathbb E[\operatorname{ALG}(\sigma)]
\ge\frac1{6r-6}\sum_g h_g
=\frac{\operatorname{OPT}(\sigma)}{6r-6}.
\tag{4.1}
$$

所以 fallback 的有限竞争比为

$$
\boxed{
\rho_{\mathrm{fallback}}(r,q)\le6r-6.
}
\tag{4.2}
$$

在当前目标区间中，$q\ge4$，因此这个分支只负责有限个小参数点；固定密度渐近分析使用主分支 $a\ge3$。

---

## 5. 严格优于三牌型静态界

三牌型静态基准写为

$$
 c_3(r,q)=\frac{5q}{2(3q-2A_r)},
\qquad
 A_r=3\left(r-\left\lfloor\frac r3\right\rfloor\right),
$$

它只在 $3q>2A_r$ 时是有限的。主分支的有限参数严格比较条件是

$$
\frac r{\lfloor q/4\rfloor-2}
<
\frac{5q}{2(3q-2A_r)}.
\tag{5.1}
$$

等价地，

$$
2r(3q-2A_r)
<
5q\left(\left\lfloor\frac q4\right\rfloor-2\right).
\tag{5.2}
$$

因此，严格比较必须逐个整数参数检查；不能把一个渐近不等式错误地写成所有小参数点的结论。

固定任意

$$
\frac14<\lambda<\frac34
$$

并令 $q\to\infty$、$r/q\to\lambda$。由于

$$
\frac{a}{q}\to\frac14,
\qquad
\frac{A_r}{q}\to2\lambda,
$$
式 $(3.6)$ 归一化为

$$
\rho_{\mathrm{win}}(\lambda)
\le4\lambda+o(1).
\tag{5.3}
$$

而

$$
4\lambda
<
=c_3(\lambda).
\tag{5.4}
验证如下：

$$
4\lambda<\frac5{2(3-4\lambda)}
\iff
32\lambda^2-24\lambda+5>0,
$$

右侧二次式的判别式为

$$
(-24)^2-4\cdot32\cdot5=-64<0.
$$

因此得到完整的固定密度结论

$$
\boxed{
\rho_{\mathrm{win}}(\lambda)
\le4\lambda+o(1)
<\frac5{2(3-4\lambda)}
\qquad
\left(\frac14<\lambda<\frac34\right).
}
\tag{5.5}
$$

在 $\lambda=1/4$，算法可完整保留所有合法输入，竞争比为 $1$；在 $\lambda=3/4$，共享窗口给出 $3+o(1)$ 的有限期望比，而三牌型分式的渐近分母趋于零。

---

## 6. 为什么不能把 `OPT` 直接写成 $q$

证明的核心是式 $(3.3)$，它对每个输入使用

$$
 m=\operatorname{OPT}(\sigma)=m_K+m_S,
$$

而不是先写成 $m\le q$ 再估算算法收益。若输入只有一个顺子，式 $(3.3)$ 仍给出对这个单个面子的捕获概率；若输入有很多面子，所有被同一窗口完整覆盖的面子同时进入式 $(2.1)$。

只有在需要与容量上界比较时，才可以额外使用

$$
\operatorname{OPT}(\sigma)\le q.
$$

例如可以写成

$$
\mathbb E[\operatorname{ALG}(\sigma)]
\ge
\max\left\{
\frac{a-2}{r}\operatorname{OPT}(\sigma),
0
\right\},
$$

但不能把右侧替换成 $\frac{a-2}{r}q$。后者在 $\operatorname{OPT}(\sigma)\ll q$ 时不是对该输入的有效收益下界。

---

## 7. 确定性算法的真实状态

“最好做到确定性”不能通过把随机窗口的平移固定为某个常数来实现。固定窗口会被输入选择在窗口外的面子击穿；随机证明中的

$$
\Pr[X_f=1]=\frac{a-2}{r}
$$

正是依赖随机平移平均掉这个选择。

当前可以严格保留的确定性结果是：

- $\lambda\le1/3$ 时，三张核心牌算法 $\mathcal A_3$ 合法；它在一个低密度子区间可用丢弃量 charging 严格改善三牌型界；
- $1/3<\lambda<3/8$ 的特定整除参数上，动态五牌型证书算法给出确定性上界，但数值仍主要来自五牌型局部不等式；
- 这两段不能拼成覆盖整个 $[1/4,3/4]$ 的确定性算法定理；尤其不能把尚未证明的槽位移动收费写成结果。

因此，本笔记的完整全区间结论采用随机化算法。对于当前修正后的区间，$\lambda>3/4$ 的确定性无穷下界不再落在目标内部，所以不能借此声称目标内确定性不可能；目标内的全区间确定性 charging 仍是开放的设计问题。

---

## 8. 结论

在主模型和 oblivious adversary 下，修正后的目标

$$
\frac14\le\lambda\le\frac34
$$

已经有一个完整的、无前瞻的随机化在线 charging 算法：

$$
\boxed{
\mathbb E[\operatorname{ALG}(\sigma)]
\ge
\frac{\lfloor q/4\rfloor-2}{r}\operatorname{OPT}(\sigma)
}
$$

在 $\lfloor q/4\rfloor\ge3$ 且 $a<r$ 时成立；$a=r$ 时竞争比为 $1$。固定密度上，其竞争比为

$$
4\lambda+o(1),
$$

严格小于三牌型静态基准

$$
\frac5{2(3-4\lambda)}
$$

对所有

$$
\frac14<\lambda<\frac34.
$$

这份结论满足“放弃结构界、做在线 charging”的要求；但“确定性”目前只能作为后续目标，不能在没有新交换引理的情况下冒充已经完成。
