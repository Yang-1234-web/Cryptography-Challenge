# Domain Hallucination Guard System - Structure Review

## 1. 项目总览

本系统目标：对模型输出中的链接、域名、GitHub 仓库与引用信息进行提取、验证、语义一致性检查、幻觉检测与风险决策，最终输出可控的回答结果。

核心原则：
- `extraction/` 只做提取与结构化
- `verification/` 做真实性/可达性检查
- `hallucination_detection/` 做幻觉信号聚合
- `scoring/` 做风险评分
- `control/` 做策略决策与输出重写

---

## 2. 目录结构（审查用）

```text
domain_hallucination_guard_system/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── input_analysis/
├── extraction/
├── async_pool/
├── cache/
├── verification/
├── semantic_check/
├── rag/
├── llm/
├── hallucination_detection/
├── scoring/
├── control/
├── knowledge_base/
├── data/
├── logs/
├── tests/
└── docs/
```

---

## 3. 主流程图

```mermaid
flowchart TD
    A["User Query"] --> B["llm/generation.py<br/>生成原始回答"]
    B --> C["input_analysis/*<br/>问题预处理与意图识别"]
    B --> D["extraction/extract_all()<br/>URL/域名/GitHub/引用提取"]
    D --> E["async_pool/verification_pool.py<br/>并发验证调度"]
    E --> F["verification/*<br/>DNS/HTTP/GitHub/WHOIS/搜索/信誉"]
    B --> G["semantic_check/*<br/>语义相关性检查"]
    D --> H["hallucination_detection/*<br/>幻觉信号聚合"]
    F --> H
    G --> H
    H --> I["scoring/score_calculator.py<br/>风险分计算"]
    I --> J["scoring/level_mapper.py<br/>等级映射"]
    J --> K["control/decision_engine.py<br/>放行/警告/拦截决策"]
    K --> L["control/recalibration_controller.py<br/>输出重写"]
    L --> M["control/output_builder.py<br/>最终结构化响应"]
```

---

## 4. 各子目录作用

## 4.1 `input_analysis/`
- 作用：分析用户问题类型，为后续检测策略提供上下文信号。
- 输出：预处理文本、意图类别、是否是域名/链接相关任务。

## 4.2 `extraction/`
- 作用：从文本抽取 URL、域名、GitHub 仓库、引用对象并结构化。
- 边界：不做网络访问、不做真假判断、不评分。

## 4.3 `async_pool/`
- 作用：并发任务编排层，控制 verification 并发度与熔断。
- 价值：降低串行验证耗时，提升整体吞吐。

## 4.4 `cache/`
- 作用：缓存 DNS/HTTP/GitHub 等校验结果，减少重复请求。
- 支持：内存缓存、Redis 缓存、统一缓存管理器。

## 4.5 `verification/`
- 作用：对抽取对象做客观验证（可解析、可访问、格式合法等）。
- 输出：各验证器的原始检查结果，供检测层消费。

## 4.6 `semantic_check/`
- 作用：判断链接内容与用户问题/模型回答是否语义相关。
- 输出：相关性分、低相关 URL 列表等信号。

## 4.7 `rag/`
- 作用：检索可信知识，辅助解释与证据拼装（可选增强链路）。
- 场景：需要证据化输出或可信域知识补充时启用。

## 4.8 `llm/`
- 作用：统一模型调用与回答生成入口。
- 价值：隔离不同模型/服务端接入差异。

## 4.9 `hallucination_detection/`
- 作用：汇总 verification + semantic 信号，识别域名/链接幻觉迹象。
- 输出：幻觉信号集合与摘要结论。

## 4.10 `scoring/`
- 作用：把幻觉信号映射为数值风险分和风险等级。
- 依赖：规则文件 `score_rules.yml`。

## 4.11 `control/`
- 作用：根据风险等级做策略决策，并在必要时对回答进行重构。
- 输出：可直接返回给上游系统的最终响应。

## 4.12 `knowledge_base/`
- 作用：静态知识资产（白名单域名、已知仓库、黑名单等）。
- 场景：规则增强、先验可信度校准。

## 4.13 `data/`
- 作用：样例输入/输出、评估集与伪造样本数据。
- 场景：离线评估、回归测试、规则迭代。

## 4.14 `logs/`
- 作用：检测过程日志沉淀，便于审计与追踪。

## 4.15 `tests/`
- 作用：单元/集成测试，保障核心模块行为稳定。

## 4.16 `docs/`
- 作用：系统设计、流程、评分规则与 IRS 设计文档。

---

## 5. 各文件作用（py/json 重点）

## 5.1 根目录
- `app.py`：系统入口，串联生成、提取、验证、检测、评分、决策、输出。
- `config.py`：全局配置项（阈值、开关、服务参数等）。
- `requirements.txt`：Python 依赖清单。
- `README.md`：项目说明与快速开始。

## 5.2 `input_analysis/*.py`
- `query_preprocessor.py`：问题文本清洗、标准化、噪声处理。
- `intent_classifier.py`：识别用户意图类型（查询、比较、推荐、链接请求等）。
- `domain_task_detector.py`：检测是否触发域名幻觉检测流程。

## 5.3 `extraction/*.py`
- `__init__.py`：统一入口 `extract_all()` 与导出接口。
- `url_extractor.py`：URL 正则提取、清洗、标准化、协议/路径特征提取。
- `domain_extractor.py`：域名标准化（`normalize_domain`）、拆分、合并去重。
- `github_extractor.py`：GitHub 链接解析（owner/repo/branch/path/link_type）。
- `citation_extractor.py`：提取 arXiv/DOI/RFC/NIST SP/CVE。

## 5.4 `async_pool/*.py`
- `verification_pool.py`：并发启动 DNS/HTTP/GitHub 等验证任务。
- `task_scheduler.py`：有界并发执行器。
- `circuit_breaker.py`：失败率控制，触发熔断保护。

## 5.5 `cache/*.py`
- `memory_cache.py`：本地进程内缓存实现。
- `redis_cache.py`：Redis 缓存实现。
- `cache_manager.py`：统一缓存接口与路由。

## 5.6 `verification/*.py`
- `dns_checker.py`：域名 DNS 解析检测。
- `http_checker.py`：URL HTTP 可达性与状态检测。
- `whois_checker.py`：WHOIS 元数据检查（注册信息等）。
- `github_checker.py`：GitHub 仓库格式/存在性检查。
- `search_checker.py`：搜索引擎证据辅助检查。
- `reputation_checker.py`：域名信誉/风险标签检查。

## 5.7 `semantic_check/*.py`
- `page_title_checker.py`：URL 页面标题与问题语义相关性。
- `github_readme_checker.py`：仓库 README 与问题语义相关性。
- `embedding_matcher.py`：向量相似度计算基础能力。
- `relevance_scorer.py`：聚合语义相关性并给出阈值判定。

## 5.8 `rag/*.py`
- `rag_router.py`：RAG 流程路由与策略选择。
- `retriever.py`：检索器实现。
- `domain_knowledge_base.py`：域名知识库访问层。
- `evidence_formatter.py`：检索证据格式化输出。

## 5.9 `llm/*.py`
- `model_client.py`：模型 API 客户端封装。
- `generation.py`：回答生成逻辑。

## 5.10 `hallucination_detection/*.py`
- `domain_hallucination_checker.py`：主检测器，汇总并输出幻觉结论。
- `fabricated_url_checker.py`：伪造 URL 模式检测。
- `fake_github_checker.py`：伪造 GitHub 仓库检测。
- `phishing_like_checker.py`：钓鱼样式域名/链接检测。
- `evidence_matcher.py`：把验证证据与回答内容对齐。

## 5.11 `scoring/*.py`
- `score_calculator.py`：根据规则计算风险分。
- `score_rules.yml`：评分规则配置（权重/阈值）。
- `level_mapper.py`：分数映射到风险等级。

## 5.12 `control/*.py`
- `decision_engine.py`：按等级输出策略（通过/告警/拦截）。
- `recalibration_controller.py`：对回答做再校准与敏感链接处理。
- `output_builder.py`：构建最终 API/CLI 输出结构。

## 5.13 `knowledge_base/` JSON 文件
- `trusted_domains/official_domains.json`：官方可信域名清单。
- `trusted_domains/vendor_domains.json`：厂商域名清单。
- `trusted_domains/academic_domains.json`：学术机构域名清单。
- `github_repos/known_repos.json`：已知可信仓库清单。
- `github_repos/verified_orgs.json`：可信组织清单。
- `blacklist/phishing_domains.json`：高风险钓鱼域名清单。
- `blacklist/suspicious_tlds.json`：高风险后缀清单。

## 5.14 `data/` JSONL 文件
- `sample_inputs.jsonl`：样例输入集合。
- `sample_outputs.jsonl`：样例输出集合。
- `fake_domains.jsonl`：伪造域名样本。
- `github_fake_repos.jsonl`：伪造仓库样本。
- `evaluation_cases.jsonl`：评估基准样本集。

## 5.15 `logs/`
- `detection_logs.jsonl`：检测过程与结果日志。

## 5.16 `tests/*.py`
- `test_url_extractor.py`：URL提取与清洗测试。
- `test_domain_checker.py`：DNS checker 行为测试。
- `test_github_checker.py`：GitHub checker 行为测试。
- `test_async_verification_pool.py`：并发验证池测试。
- `test_cache_manager.py`：缓存管理测试。
- `test_semantic_relevance.py`：语义相关性测试。
- `test_scoring.py`：评分逻辑测试。
- `test_decision_engine.py`：决策逻辑测试。

## 5.17 `docs/*.md`
- `system_design.md`：系统总体设计。
- `workflow.md`：执行流程说明。
- `scoring_rule.md`：评分规则解释。
- `irs_design.md`：IRS 相关设计说明。

---

## 6. 审查关注点（建议）

1. 模块边界是否清晰，`extraction` 是否无验证副作用。  
2. `app.py` 的输入/输出契约是否与各层一致。  
3. 评分规则是否与检测信号一一对应且可解释。  
4. JSON/JSONL 资产是否具备版本管理与更新策略。  
5. 测试是否覆盖误报/漏报边界与并发异常路径。  
