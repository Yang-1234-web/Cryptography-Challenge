# Scheme 2 串联脚本说明

## 输入
- 目录：`赛题一附件`
- 文件：`序列1.txt` 到 `序列7.txt`

## 执行顺序
1. `scheme2_step1_baseline.py`
2. `scheme2_step2_optimize.py`
3. `scheme2_step3_report.py`

也可一键运行：

```bash
python scheme2_run_all.py
```

## 输出目录
- `scheme2_outputs/step1_baseline.json`
- `scheme2_outputs/step2_solutions.json`
- `scheme2_outputs/step3_report.txt`
- `scheme2_outputs/step3_summary.csv`
- `scheme2_outputs/approx_sequences/序列X_approx.txt`（每条序列的逼近序列文本）

## 可调参数（在 step2 或 run_all 中）
- `--max-iters` 局部搜索轮数
- `--radius` 关键位置窗口半径
- `--max-candidates` 每轮测试的候选翻转位数量
- `--random-probe` 每轮额外随机探测位数量
- `--seed` 随机种子

## 算法映射总结（报告可用）
- `Berlekamp-Massey (B-M)`：当前已落地主算法。用于计算线性复杂度和极小多项式，并驱动局部修复搜索。
- `Stamp-Martin`：理论上适用于周期为 `2^n` 的二元序列。对本题长度 `1000` 的有限序列，不建议直接硬套；更适合作为“嵌入到 `2^n` 周期后”的结构引导器。
- `Sălăgean`：与本题更贴近。核心思想是把有限长序列看作 `2^n` 周期序列的一部分，再利用快速 `k`-错分析做逼近。

## 与三种方案的对应关系
1. 方案一（低复杂度模型枚举）：可借 `Stamp-Martin` 结果缩小枚举空间。
2. 方案二（B-M 局部修复）：工程首发方案，稳定出可提交结果（本仓库已实现）。
3. 方案三（启发式优化）：最适合承接 `Sălăgean` 思路，做冲分增强。

## 分阶段建议
1. 先用方案二拿保底可提交解。
2. 再引入 `2^n` 嵌入 + `Stamp-Martin/Sălăgean` 导向做方案三增强。
3. 最后重点优化高权重序列（`6`、`7`），持续压低 `k + l`。
