# 第五届密码数学挑战赛赛题一

本仓库用于整理“第五届（2020）全国高校密码数学挑战赛赛题一：序列的 `k`-错线性逼近”的资料、求解脚本、实验输出和汇报材料。

## 项目目标

给定 7 条长度为 `1000` 的二进制序列，寻找逼近序列 `s'`，使得：

- `dH(s, s') = k`
- `LC(s') = l`
- 优化目标为最小化 `k + l`

每条序列最终需要给出：

- 逼近序列的极小多项式
- 错误比特位置（从 `0` 开始编号）
- 逼近序列本身

## 仓库结构

```text
.
├─ README.md
├─ scheme2_README.md
├─ scheme3_README.md
├─ scheme2_run_all.py
├─ scheme2_step1_baseline.py
├─ scheme2_step2_optimize.py
├─ scheme2_step3_report.py
├─ scheme3_run_all.py
├─ scheme3_step1_embed_baseline.py
├─ scheme3_step2_optimize.py
├─ scheme3_step3_report.py
├─ scheme2_solver/
├─ scheme3_solver/
├─ 赛题一附件/
├─ scheme2_outputs/
├─ scheme3_outputs/
├─ test_runs/
├─ 第五届密码数学挑战赛赛题一(1).pdf
└─ 第五届密码数学挑战赛赛题一_重点解读汇报.pptx
```

## 两套方案

### 方案二：`B-M` 局部修复

- 入口脚本：`scheme2_run_all.py`
- 核心思路：用 `Berlekamp-Massey` 算法计算线性复杂度与极小多项式，再围绕复杂度跳变位置做局部翻转搜索。
- 适用定位：保底、稳定、运行快，适合先得到一组可提交结果。

详细说明见 `scheme2_README.md`。

### 方案三增强版：`Stamp-Martin` 引导 + `Sălăgean` 嵌入

- 入口脚本：`scheme3_run_all.py`
- 核心思路：把长度 `1000` 的有限序列嵌入到 `1024 = 2^10` 周期域中，用周期域复杂度变化指导候选翻转，再在有限长目标 `k + LC(s')` 上做增强搜索。
- 适用定位：冲分方案，通常比方案二更强，但参数更敏感、耗时更高。

详细说明见 `scheme3_README.md`。

## 输入数据

- 原始输入目录：`赛题一附件/`
- 文件命名：`序列1.txt` 到 `序列7.txt`
- 题面 PDF：`第五届密码数学挑战赛赛题一(1).pdf`

## 输出结果

### 方案二输出

- `scheme2_outputs/step1_baseline.json`
- `scheme2_outputs/step2_solutions.json`
- `scheme2_outputs/step3_report.txt`
- `scheme2_outputs/step3_summary.csv`
- `scheme2_outputs/approx_sequences/`

### 方案三输出

- `scheme3_outputs/step1_embed_baseline.json`
- `scheme3_outputs/step2_solutions.json`
- `scheme3_outputs/step3_report.txt`
- `scheme3_outputs/step3_summary.csv`
- `scheme3_outputs/approx_sequences/`

### 参数与边界测试输出

- `test_runs/`

这里保存了边界测试和参数压力测试的结果，可用于比较不同参数组合的稳定性、耗时和估计得分。

## 运行方式

### 运行方案二

```bash
python scheme2_run_all.py
```

### 运行方案三

```bash
python scheme3_run_all.py
```

### 方案三推荐参数

根据当前测试结果，方案三的这一组参数表现较好：

```bash
python scheme3_run_all.py --max-iters 4 --max-candidates 16 --radius 3 --random-probe 6 --start-temp 1.0 --end-temp 0.15
```

## GitHub 上传建议

建议保留以下内容上传：

- 所有 `.py` 源码
- `scheme2_solver/`、`scheme3_solver/`
- `README.md`、`scheme2_README.md`、`scheme3_README.md`
- 题面 PDF
- 演示文稿 `.pptx`
- `赛题一附件/`
- 如需展示实验结果，可选择性保留 `scheme2_outputs/`、`scheme3_outputs/`、`test_runs/`

不建议上传：

- `node_modules/`
- `__pycache__/`
- 临时运行缓存

## 当前结论

- 方案二更稳、更快，适合作为基础解法。
- 方案三增强版在中等参数下得分更优，但对参数更敏感。
- 当前测试中，方案三中压参数优于高压参数，说明继续增大搜索强度不一定带来更好结果。

