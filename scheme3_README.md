# Scheme 3 增强版说明

## 方法定位
- 目标：落地“Stamp-Martin 引导 + Sălăgean 有限长嵌入”的增强方案。
- 做法：把长度 `1000` 的序列嵌入到 `1024=2^10` 周期域，用周期域复杂度变化指导候选翻转，再在有限长目标 `k+LC(s')` 上优化。

## 执行顺序
1. `scheme3_step1_embed_baseline.py`
2. `scheme3_step2_optimize.py`
3. `scheme3_step3_report.py`

一键运行：

```bash
python scheme3_run_all.py
```

## 输出目录
- `scheme3_outputs/step1_embed_baseline.json`
- `scheme3_outputs/step2_solutions.json`
- `scheme3_outputs/step3_report.txt`
- `scheme3_outputs/step3_summary.csv`（若被占用会自动生成带时间戳文件）
- `scheme3_outputs/approx_sequences/序列X_approx.txt`

## 可调参数（run_all 或 step2）
- `--max-iters` 搜索轮数
- `--max-candidates` 每轮候选位上限
- `--radius` 周期域关键位投影半径
- `--random-probe` 每轮随机探测数
- `--start-temp` / `--end-temp` 退火温度范围
- `--seed` 随机种子

