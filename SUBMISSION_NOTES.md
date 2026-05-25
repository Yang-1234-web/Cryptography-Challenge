# 提交说明与当前最优结果

## 当前状态

本仓库已在同学初版基础上补齐了结果合法性校验、最终结果择优和跨目录运行能力。

当前可提交结果位于：

- `final_results/final_results.json`
- `final_results/final_summary.csv`
- `final_results/final_report.txt`
- `final_results/approx_sequences/`

当前估计总分：

```text
14.265303
```

## 最终结果概览

| 序列 | 原始 LC | k | 逼近 LC | k+LC | 估计得分 |
|---|---:|---:|---:|---:|---:|
| 序列1 | 530 | 1 | 497 | 498 | 0.508032 |
| 序列2 | 502 | 2 | 496 | 498 | 1.016064 |
| 序列3 | 502 | 3 | 494 | 497 | 1.536217 |
| 序列4 | 499 | 2 | 496 | 498 | 2.032129 |
| 序列5 | 500 | 2 | 496 | 498 | 2.540161 |
| 序列6 | 499 | 3 | 495 | 498 | 3.048193 |
| 序列7 | 502 | 2 | 495 | 497 | 3.584507 |

所有最终结果均满足：

- 逼近序列长度为 1000
- 错误位置与原序列实际差异一致
- 极小多项式可生成对应逼近序列
- `LC(s') < LC(s)`

## 复现命令

从已有实验结果中自动选择每条序列的最优合法结果：

```bash
python select_best_results.py
```

独立验证最终结果：

```bash
python validate_results.py
```

运行方案二：

```bash
python scheme2_run_all.py
```

运行方案三：

```bash
python scheme3_run_all.py
```

## 代码层面的关键修正

- `scheme2_run_all.py`、`scheme3_run_all.py` 现在可以从任意工作目录调用。
- `scheme2_step2_optimize.py`、`scheme3_step2_optimize.py` 现在会标记 `approximation_valid`。
- 计分逻辑现在只对合法逼近结果计分；若 `final_lc >= baseline_lc`，该条按 0 分处理。
- 新增 `validate_results.py`，用于独立检查最终提交结果。
- 新增 `select_best_results.py`，用于从多轮实验结果中按序列择优。

## 报告建议

报告中不要只贴最终表格。建议明确说明：

1. 使用 Berlekamp-Massey 算法计算线性复杂度和极小多项式。
2. 使用局部翻转搜索、候选位置筛选、随机探测和参数扫寻找较小的 `k + LC`。
3. 对每条序列独立验证错误位置、极小多项式和 `LC(s') < LC(s)`。
4. 最终结果由 `select_best_results.py` 从多组实验中择优得到，并由 `validate_results.py` 验证。
