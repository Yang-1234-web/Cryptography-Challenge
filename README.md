# 第五届密码数学挑战赛赛题一：序列的 k-错线性逼近

本仓库包含赛题一的求解代码、实验数据和最终提交结果。

## 赛题概述

给定 7 条长度为 1000 的二进制序列 `s`，寻找逼近序列 `s'`，使得：

- `k = dH(s, s')`（汉明距离，即翻转的比特数）
- `l = LC(s')`（逼近序列的线性复杂度）
- 目标：最小化 `k + l`

评分公式：`score_i = (1000 / (k + l) - 1.5) * i`，总分 = Σ score_i。

## 最终结果

| 序列 | 原始 LC | k | 逼近 LC | k+LC | 得分 | 来源 |
|---|---|---|---|---|---|---|
| 序列1 | 530 | 1 | 495 | 496 | 0.516129 | combo_search |
| 序列2 | 502 | 2 | 493 | 495 | 1.040404 | combo_search |
| 序列3 | 502 | 1 | 495 | 496 | 1.548387 | combo_search |
| 序列4 | 499 | 1 | 494 | 495 | 2.080808 | combo_search |
| 序列5 | 500 | 2 | 493 | 495 | 2.601010 | combo_search |
| 序列6 | 499 | 1 | 494 | 495 | 3.121212 | combo_search |
| 序列7 | 502 | 3 | 492 | 495 | 3.641414 | combo_search |

**估计总分：14.549364**

最终结果文件：
- `final_results/final_results.json` — 完整 JSON（含极小多项式系数、错误位置、逼近序列）
- `final_results/final_summary.csv` — CSV 摘要
- `final_results/final_report.txt` — 可读报告
- `final_results/approx_sequences/` — 每条序列的逼近序列文本文件

所有结果通过 `validate_results.py` 独立校验：
- 逼近序列长度 = 1000
- 极小多项式可生成对应的逼近序列
- `LC(s') < LC(s)`

## 项目结构

```
.
├── README.md                          # 本文件
├── SUBMISSION_NOTES.md                # 提交说明
├── scheme2_README.md                  # 方案二详细说明
├── scheme3_README.md                  # 方案三详细说明
│
├── scheme2_solver/                    # 方案二核心库
│   ├── bm.py                          #   Berlekamp-Massey 算法（列表实现）
│   ├── search.py                      #   局部翻修搜索
│   └── sequence_io.py                 #   序列读写 & 评分工具
│
├── scheme3_solver/                    # 方案三核心库
│   └── enhanced_search.py             #   增强搜索（SA + 1024嵌入引导）
│
├── bitset_bm.py                       # ★ 阶段0: bitset 加速版 BM（6.3x 提速）
├── benchmark_bm.py                    # ★ 阶段0: BM 正确性 & 速度基准测试
├── scorer.py                          # ★ 阶段1: 扰动评分 + 多信号候选位评分
├── combo_search.py                    # ★ 阶段2: k-受限组合搜索 + 贪心扩展
├── validate_results.py               # ★ 独立校验最终结果
├── select_best_results.py            # ★ 跨实验目录择优
│
├── scheme2_run_all.py                 # 方案二一键运行
├── scheme2_step1_baseline.py          # 方案二 Step 1: 基线计算
├── scheme2_step2_optimize.py          # 方案二 Step 2: 搜索优化
├── scheme2_step3_report.py            # 方案二 Step 3: 报告生成
│
├── scheme3_run_all.py                 # 方案三一键运行
├── scheme3_step1_embed_baseline.py    # 方案三 Step 1: 嵌入基线
├── scheme3_step2_optimize.py          # 方案三 Step 2: 增强搜索
├── scheme3_step3_report.py            # 方案三 Step 3: 报告生成
│
├── final_results/                     # ★ 最终提交结果
├── combo_outputs/                     # ★ 阶段2搜索结果
├── scheme2_outputs/                   # 方案二默认参数输出（gitignored）
├── scheme3_outputs/                   # 方案三默认参数输出（gitignored）
├── test_runs/                         # 参数扫描 & 边界测试输出
│
├── 赛题一附件/                         # 原始输入数据（序列1~7.txt）
├── 第五届密码数学挑战赛赛题一(1).pdf    # 赛题原文
└── 第五届密码数学挑战赛赛题一_重点解读汇报.pptx
```

## 方案演进

### 初版：方案二 & 方案三

**方案二**（`scheme2_solver/`）：BM 算法计算线性复杂度 → 围绕 BM 跳跃点和不匹配点构造候选位置 → 贪心单比特翻转搜索。参数少，速度快，适合快速获得合法基线。

**方案三**（`scheme3_solver/`）：在方案二基础上增加：(1) 1024=2^10 周期域嵌入引导候选生成；(2) 模拟退火接受准则允许偶尔接受较差解。理论上搜索空间更大，但实验表明与方案二得分接近。

### 改进：阶段 0-2（本仓库新增）

初版方案二和方案三经过 18 组参数扫描后，总分始终在 14.0~14.2 之间，继续调参不再有效。新方案从三个层面改进：

#### 阶段 0：bitset BM 加速（`bitset_bm.py`）

将 BM 算法从 Python `list[int]` 逐位循环改写为 Python `int` 位运算：

- 序列存储为单个 Python int（LSB = bit[0]），连接多项式同理
- 不一致性计算：`(c_rev & window).bit_count() & 1`，一次 C 级 popcount 替代 Python 内积循环
- 多项式更新：`c ^= b << shift`，单条 int 指令替代逐元素循环
- LFSR 生成：`(c_rev & reg).bit_count() & 1`，同样用 popcount

实测加速 **6.3x**（19.9ms → 3.2ms/call），与原始 BM 输出完全一致（LC、coeffs、jumps、discrepancies 全部通过校验）。

#### 阶段 1：扰动评分 + 多信号候选位评分（`scorer.py`）

核心思路：直接测量每个位置翻转后的 LC 变化，而非依赖 BM 跳跃点间接猜测。

评分信号（按权重排序）：

1. **扰动评分（主导）**：逐位翻转 → 跑 bitset BM → 记录 `LC_delta = baseline_LC - new_LC`。正数表示翻转该位可降低 LC。1000 次 BM 评估约 3 秒/序列
2. **正向 BM 跳跃点 & 不匹配点**：跳跃点 +2，邻域 +0.5，不匹配点 +1
3. **反向 BM**：同上，权重减半，映射回原始坐标
4. **最优逼近序列的 BM**：提供当前最佳解的位点信息
5. **已知错误位邻域**：±2 范围加分
6. **随机补位**：20 个未评分位置的弱填充，防止候选集封闭

输出 H40 / H60 / H80 三档候选集。H40 对当前最优错误位覆盖率 50%~100%。

#### 阶段 2：k-受限组合搜索（`combo_search.py`）

使用 bitset BM 作为评估器，系统搜索多比特翻转组合：

- **k=1**：利用阶段 1 扰动评分结果，所有 `LC_delta > 0` 的位置
- **k=2**：从扰动排名 Top-35~45 中穷举 `C(n,2)` 对（780~990 对）
- **k=3~8**：从上一轮最优解贪心扩展，每次从当前逼近序列的 BM 跳跃点/不匹配点选候选位，增加一位后评估
- **局部精炼**：对 Top-30 解尝试单点删除、单点替换、邻域移动
- **多样性控制**：去重（frozenset visited），相似状态剪枝（Jaccard > 0.8）
- **预算倾斜**：序列 5~7 使用双倍搜索预算（更大的候选集、更宽的 beam、更深的 k）

## 复现命令

### 运行完整新方案（推荐）

```bash
python combo_search.py                      # 运行组合搜索，输出到 combo_outputs/
python validate_results.py --results-json combo_outputs/step2_solutions.json
```

### 跨实验择优 & 生成最终结果

```bash
python select_best_results.py               # 从所有输出目录中按序列择优
python validate_results.py                  # 校验 final_results/final_results.json
```

### 运行原始方案

```bash
python scheme2_run_all.py                   # 方案二
python scheme3_run_all.py                   # 方案三
```

### 基准测试

```bash
python benchmark_bm.py                      # 验证 bitset BM 正确性 & 速度
```

## 关键设计决策

1. **bitset BM 而非 C 扩展**：Python int 位运算在 1000 位规模下已有足够加速，且零编译依赖
2. **扰动评分而非纯 BM 信号**：BM 跳跃点描述的是当前序列的 LFSR 结构，不是"翻转后的效果"。实验证实纯 BM 信号对已知错误位的覆盖率为 0%，扰动评分覆盖率达 50%~100%
3. **穷举 k≤2 而非全程贪心**：C(45,2) = 990 对在 bitset BM 下约 3 秒，穷举保证不遗漏双位组合
4. **k≥3 贪心扩展而非穷举**：C(40,3) = 9880 组合约 30 秒/序列，C(40,4) = 91390 约 274 秒/序列，贪心扩展在保证速度的同时从最优解出发覆盖最可能的高阶组合
5. **不做 GPU / 不做 1024 周期深度分析**：当前方法（扰动 + 穷举 + 贪心）已在合理时间内穷尽了单比特能探索的组合空间。更深的结构分析留待后续探索

## 实验数据说明

### test_runs/ 目录

包含 18 组参数扫描实验，按来源分类：

- `codex_review_*` — 最小参数快速验证
- `codex_runall_*` — 默认参数全量运行
- `codex_sweep_*` — 不同 seed 的参数扫描
- `scheme2_pressure_*` / `scheme3_pressure_*` — 不同强度的压力测试
- `scheme2_boundary_*` / `scheme3_boundary_*` — 边界参数测试

每个目录包含 `step2_solutions.json`（搜索结果）和 `step3_report.txt`（分数报告）。所有实验分数在 14.0~14.2 之间，说明单比特贪心搜索已耗尽。

### combo_outputs/

阶段 2 组合搜索的输出。`step2_solutions.json` 包含每条序列的 Top-200 候选解。

## 依赖

- Python 3.10+
- 无第三方依赖（仅标准库：`itertools`, `random`, `argparse`, `json`, `csv`, `dataclasses`, `pathlib`, `time`）

## 参考文献

- Berlekamp, E.R. *Algebraic Coding Theory*. McGraw-Hill, 1968.
- Massey, J.L. "Shift-register synthesis and BCH decoding." *IEEE Trans. Information Theory*, 1969.
- Sălăgean, A. "On the computation of the linear complexity and the k-error linear complexity of binary sequences with period a power of two." *IEEE Trans. Information Theory*, 2005.
- Stamp, M. and Martin, C.F. "An algorithm for the k-error linear complexity of binary sequences with period 2^n." *IEEE Trans. Information Theory*, 1993.
- Lauder, A.G.B. and Paterson, K.G. "Computing the error linear complexity spectrum of a binary sequence of period 2^n." *IEEE Trans. Information Theory*, 2003.
- Alecu, A. and Sălăgean, A. "Approximating the k-error linear complexity." *IMA Cryptography and Coding*, 2007.
