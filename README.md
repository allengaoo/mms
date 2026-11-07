# 木兰（Mulan）— 端侧 AI 编码工具链

> **为什么叫木兰？**  
> 木兰诗里的织布隐喻恰好对应这个工具的核心机制：将一个复杂任务拆成原子工序（AIU），以积累的架构知识为经、以 LLM 生成的代码为纬，一梭一线织出完整的工程产物。名字取自这个意象，没有更深的含义。

**定位**：面向工程团队的端侧 AI 编码工具链。它不是聊天 IDE 插件，而是一个结构化的任务执行系统——将自然语言描述的编码任务，经过意图分解、知识检索、代码生成、质量验证、知识回流五个环节，生成可直接应用的代码变更，且全程不上传业务代码。

**核心价值**：

- **知识复用**：将历次 EP 执行产生的架构决策、模式与反模式沉淀为可检索的记忆图谱，新任务执行时精准注入，减少重复错误
- **框架感知**：Bootstrap v2 通过 YAML 驱动的六路信号融合 + Tree-sitter/AST，自动理解项目的分层架构，减少人工工作量。
- **存储解耦**：记忆读写统一走 `MemoryRepository` 端口（当前默认 `MarkdownRepository`），索引与写入闭环，避免双索引/静默脱节
- **双轨执行**：Track A（UnitRunner）提供确定性串行流水线；Track B（Autonomous ReAct）面向支持 Tool-Calling 的模型；两者共享同一套工具与安全门控
- **原始记忆层**：`superpowers_sdlc` 将设计门禁、TDD、纵深校验、根因调试与 SDD 作为 `always_inject` 方法本体叠加到技术栈记忆
- **统一模型**：意图、DAG、生成、评审与蒸馏默认均使用百炼 `qwen3-32b` 小规模模型

> **当前状态（2026-08-30）**：主线为独立工程 `mulan`（`cli.py` + `src/mms/`）。Phase 1–3 已完成——端口解耦、Schema v5 单索引、Tree-sitter 主路径；v3.1 Seed Installer 与 Superpowers 原始记忆已接入 Bootstrap、postcheck 与 dream。Memoria 稳定版 PoC 判定 No-Go（仅保留决策报告）。仓库已精简为单一种子包来源（`src/mms/bootstrap/seed_packs/`）与单一本体 Schema（`assets/ontology_schema/`）。MDP 嵌入式 MMS 旧版代码已从仓库移除。详见 [`docs/plans/modernization/`](docs/plans/modernization/)。

[CI](https://github.com/allengaoo/mms/actions/workflows/ci.yml)
[Python 3.9+](https://www.python.org)
[License: MIT](LICENSE)

---

## 工具链架构总览

```
╔═══════════════════════════════════════════════════════════════════════════════╗
║  第一层：任务工程层（Task Engineering）                                        ║
║  意图分解 → DAG 编排 → AIU 原子执行 → EP 全自动 Pipeline                      ║
║  Track A: workflow/ + dag/ + execution/unit_runner （UnitRunner 串行）         ║
║  Track B: execution/autonomous_runner （ReAct 循环，大模型自治）               ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║  第二层：知识本体层（Knowledge Ontology）                                      ║
║  Palantir 动态本体 + MemoryRepository + Schema v5 索引 + Bootstrap/Tree-sitter ║
║  ports/ + adapters/ + ontology/ + bootstrap/ + memory/                        ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║  第三层：代码生成层（Code Generation）                                          ║
║  记忆上下文注入 → LLM 生成 Diff → 双角色评审                                   ║
║  providers/（百炼 qwen3-32b 主/备路由）+ execution/unit_context                ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║  第四层：安全验证层（Safety & Validation）                                      ║
║  AST 契约检测 + 架构约束 + DB 迁移门控 + 脱敏                                   ║
║  analysis/ + workflow/pre·postcheck + execution/sandbox + core/sanitize     ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║  第五层：自学习层（Self-Learning）                                              ║
║  EP 蒸馏 + Rule Absorber + autoDream + 种子包管理                             ║
║  memory/dream + memory/entropy_scan + analysis/seed_absorber                 ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║  第六层：横切关注点（Cross-Cutting）                                            ║
║  工具抽象 + 配置/路径 + 熔断/重试/断点 + 告警/审计 + EP Trace                   ║
║  agent_tools/ + utils/ + resilience/ + observability/ + trace/               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
```

---

## 分层文档

- [Layer 1：任务工程层](layer1_readme.md) — Workflow / DAG / Execution 双轨编排
- [Layer 2：知识本体层](layer2_readme.md) — Ports / Repository / Ontology / Bootstrap / Memory Graph
- [Layer 3：代码生成层](layer3_readme.md) — qwen3-32b 路由、上下文组装与代码生成协议
- [Layer 4：安全验证层](layer4_readme.md) — precheck / postcheck / arch_check / Sandbox / 流程门禁
- [Layer 5：自学习层](layer5_readme.md) — distill / dream / seed absorber / v3.1 原始记忆
- [Layer 6：横切关注点](src/mms/layer6_readme.md) — ToolRegistry / 配置与路径 / 熔断重试断点 / 告警审计 / EP Trace

---

## EP 执行流程

```
mulan synthesize "任务描述"
       │
       ▼ 意图合成 → 提示词生成
       │
       ▼ mulan ep run EP-NNN
       │
       ├─[Capability Router]──────────────────────────────────────────┐
       │                                                              │
       ▼ Track A（默认）                               Track B（大模型）│
 UnitRunner 串行 Pipeline                      Autonomous ReAct 循环   │
   precheck → unit generate                    System Prompt 初始化    │
   → unit run-all → postcheck                  → Action（调 Tool）     │
   → distill/dream                             → Observation           │
                                               → 循环（≤10 轮）        │
                                               → tool_finish 退出      │
       │                                              │               │
       └──────────────────────────────────────────────┘               │
                              │                                        │
       ┌──────────────────────▼────────────────────────────────────┐  │
       │          Tool Abstraction Layer（agent_tools/）            │◄─┘
       │  tool_query_ontology → memory/graph_resolver              │
       │  tool_get_ast        → docs/memory/_system/ast_index.json │
       │  tool_dry_run_diff   → execution/sandbox + arch_check     │
       │  tool_run_pytest     → subprocess pytest                  │
       └───────────────────────────────────────────────────────────┘
```

---

## 各层详细模块图

### Layer 1：任务工程层

```
src/mms/workflow/
├── synthesizer.py         意图合成器（synthesize → Prompt）
├── ep_parser.py           兼容垫片 → mms.utils.ep_parser
├── ep_runner.py           全自动 Pipeline 编排（含 Capability Router）
│   └── _resolve_execution_track()  读 config.yaml → pipeline | autonomous
├── precheck.py            前置基线检查（arch_check + AST 快照 + 记忆注入）
└── postcheck.py           后置质量门（pytest + arch_check + MigrationGate + doc_drift）

src/mms/dag/
├── aiu_types.py           AIU 类型体系（39 种 / 9 族；另有 4 种扩展类型）
├── dag_model.py           DagUnit / DagState 数据模型
├── task_decomposer.py     AIU 分解器（qwen3-32b）
├── aiu_registry.py        Schema-Driven 动态注册表（aius/*.yaml）
├── aiu_cost_estimator.py  CBO 代价估算
├── aiu_feedback.py        3 级回退（扩预算 → 插前置 → 拆分）
└── atomicity_check.py     Unit 原子化评分

src/mms/execution/
├── unit_runner.py         Unit 自动执行（3-Strike + SandboxRollback）
├── unit_generate.py       DAG 生成（EP → Unit 列表）
├── unit_context.py        单 Unit 压缩上下文生成（< 4k tokens）
├── file_applier.py        解析并应用 LLM BEGIN/END-CHANGES 块
├── sandbox.py             GitSandbox（隔离 + 自动回滚）
├── sandboxed_runner.py    Sandbox 化执行包装器
├── internal_reviewer.py   双角色内部评审（feature flag）
└── autonomous_runner.py   ★ Track B ReAct 循环（max_turns=10，MaxTurnsExceededError）
```

---

### Layer 2：知识本体层

```
src/mms/ports/                          ★ 存储中立端口（Phase 1）
├── repository.py          MemoryRecord / MemoryRepository / MemoryQuery
├── projection.py          OntologyProjection + FrontMatterProjection
├── version_store.py       VersionStore + NullVersionStore
└── code_parser.py         CodeParser（复用 ASTParserProtocol）

src/mms/adapters/                       ★ 端口适配器
├── markdown_repo.py       MarkdownRepository（默认后端：原子写 / 版本递增 / 归档 / 索引钩子 / 进程缓存）
└── __init__.py            get_repository() 工厂（当前仅 markdown）

src/mms/ontology/
└── registry.py            OntologyRegistry（ObjectType/Fn/Action 统一管理）

src/mms/bootstrap/                      Bootstrap v2（零 LLM）
├── ontology_populator.py  action_bootstrap 编排器（CLI 主入口）
│   Step 1    dep_sniffer 技术栈嗅探
│   Step 1.5  项目文档扫描（CONTRIBUTING.md/.cursorrules → seed_absorber）
│   Step 2    种子包注入（v2 copytree + v3.1 always_inject → shared/ + MEMORY_INDEX）
│             ★ docs/memory/seed_packs/superpowers_sdlc（原始记忆层，默认 always_inject）
│   Step 3    AST 骨架化：Python(ast) / Java·Go·TS·TSX(Tree-sitter，缺依赖则 Regex)
│   Step 4    代码依赖图（depends_on / implements 边）
│   Step 5    六路信号推断（Evaluation DAG：短路→冲突检测→加权融合）
│   Step 6    生成 MEM-BOOT-*.md（v5.0 通用层 ID）
│   Step 7    结构性 GC（经 Repository）+ Schema 演进反馈报告
├── v31_seed_installer.py  ★ v3.1 种子包安装（always_inject / process gates）
├── signal_fusion.py       Evaluation DAG + 六路信号融合（唯一正式实现）
├── schema_evolution.py    Schema 演进反馈回路
├── code_graph_builder.py  fn_build_code_graph
└── memory_seed_generator.py MEM-BOOT 生成（经 Repository.put）

src/mms/memory/                         记忆图谱（读写统一走 Repository）
├── graph_resolver.py      知识图谱（hybrid_search / typed_explore；跨实例解析缓存）
├── injector.py            记忆注入（读 MEMORY_INDEX.json Schema v5）
├── memory_actions.py      有状态动作（write / 矛盾检测 / archive）
├── dream.py / private.py  promote 写入 Repository → 索引即时可见
├── entropy_scan.py        LFU 扫描 + run_gc / --apply-gc 闭环
├── freshness_checker.py   fn_detect_drift（parser-independent fingerprint）
├── intent_classifier.py / link_registry.py / graph_health.py
└── task_matcher.py / codemap.py / funcmap.py / repo_map.py / …

src/mms/core/indexer.py                 ★ Schema v5 增量索引器
  tree: universal layer → ObjectType → memories[]
  put/delete/update_stats 由 MarkdownRepository 写后钩子驱动

assets/ontology_schema/                 YAML 本体定义 [Schema v5.0]（唯一来源；见 ontology_schema_readme.md）
├── objects/   Pattern / Decision / AntiPattern / BusinessFlow + 代码结构对象
│   └── _memory_base.yaml  共享基础 Schema（模拟 Palantir Interface）
├── links/ functions/ actions/ rules/
└── _config/   universal_layers.yaml / inference_rules.yaml / …

assets/bootstrap_profiles/              信号权重模板库
├── signal_weights.yaml   7 种权重 Profile（path/name/annotation/inheritance/import/signature）
└── bootstrap_config_template.yaml   项目级配置模板

src/mms/bootstrap/seed_packs/           v2 框架种子包（唯一来源；YAML + ast_overrides）
├── base/ spring_boot/ fastapi_sqlmodel/ python_django/
├── go_gin/ palantir_arch/ react_zustand/
└── …
```

唯一运行时索引：`docs/memory/MEMORY_INDEX.json`（幂等重建：`python scripts/migrate_index_v5.py`）。

---

### Layer 3：代码生成层

```
src/mms/providers/         LLM Provider 适配器（策略模式）
├── bailian.py             阿里云百炼（唯一运行时 Provider）
│   ├── BailianProvider           complete / complete_messages
│   ├── complete_with_tools()  ★  Tool-Calling 接口（tools 参数格式）
│   └── BailianEmbedProvider      text-embedding-v3
├── base.py                LLMProvider 抽象与统一异常
└── factory.py             任务 → Provider 路由（降级链 bailian_plus → bailian_coder）

LLM 任务路由（当前统一）：
  code_generation / dag / review / intent / distill → qwen3-32b
  tool_calling（Track B）→ qwen3-32b（需支持 tools 参数）
```

---

### Layer 4：安全验证层

```
src/mms/analysis/          代码静态分析
├── ast_skeleton.py        多语言 AST 骨架化；Java/Go/TS/TSX 经 parsers factory
├── dep_sniffer.py         技术栈嗅探 + v3.1 always_inject 发现
├── arch_check.py          架构约束扫描（5 条硬规则：AC-1/2/3/4/6）
├── arch_resolver.py       层 → 文件路径解析
├── ast_diff.py            AST diff（接口契约变更检测）
├── doc_drift.py           文档漂移检测（postcheck Step 4）
├── migration_gate.py      DB 迁移脚本门控（postcheck 调用）
├── ontology_syncer.py     本体 YAML ↔ AST 同步
├── seed_absorber.py       Rule Absorber（URL/文件 → YAML 种子包）
└── parsers/               ★ Tree-sitter 主路径 + RegexFallback
    ├── factory.py         get_parser(lang)：缺依赖自动降级
    ├── tree_sitter_parser.py  Java / Go / TypeScript·TSX
    ├── regex_parser.py    降级实现（与改造前行为一致）
    └── protocol.py

src/mms/workflow/postcheck.py
  ★ PASS/WARN 后打印 always_inject 流程门禁（SP-GATE-* / SP-SEC-* / SP-TEST-*）
  来源：docs/memory/seed_packs/superpowers_sdlc/constraints.yaml
  对齐 Superpowers：verification-before-completion / defense-in-depth / 测真实行为

src/mms/diagnostics/       记忆图谱诊断工具
├── memory_viz.py          数据收集器（扫描 docs/memory/ → NodeData/EdgeData/AstMapping）
└── html_renderer.py       HTML 渲染器（3 Tab：图谱/AST 树/映射表）

src/mms/core/              基础 I/O（安全写入）
├── sanitize.py            SanitizationGate（API Key / JWT / IP 脱敏）
├── writer.py              安全文件写入（集成脱敏屏障）
├── reader.py              编码自适应读取（TTL 缓存）
└── indexer.py             Schema v5 MEMORY_INDEX.json 增量更新器

src/mms/observability/     MDR 诊断基础设施
├── logger.py              全局告警日志（alert_mulan.log，按天轮转）
├── incident.py            Incident Dump 黑匣子（sys.excepthook 接管）
├── audit.py               Append-only JSONL 操作审计
└── tracer.py              轻量 Trace ID 生成器

src/mms/resilience/        可靠性原语
├── circuit_breaker.py     熔断器（三态机：CLOSED → OPEN → HALF_OPEN）
├── retry.py               指数退避重试装饰器
└── checkpoint.py          断点保存/恢复（长任务续跑）

src/mms/trace/             EP 级诊断追踪（Oracle 10046 风格）
├── event.py               TraceEvent（4 级：1/4/8/12）
├── tracer.py              EPTracer 生命周期管理
├── collector.py           进程级 Tracer 注册表（懒加载，线程安全）
└── reporter.py            tkprof 风格报告生成（text/json/html）
```

---

### Layer 5：自学习层

```
src/mms/memory/
├── dream.py               autoDream（git 历史 + EP 日志 → 知识草稿）
│                          ★ SKL-SP-003 / SP-LEARN-001：拒绝空洞通用建议；promote 前警告
└── entropy_scan.py        熵扫描（孤儿/过时记忆检测，驱动 mulan gc）

src/mms/analysis/seed_absorber.py   Rule Absorber
  absorb(url_or_file) → SeedPack
  噪声清洗 → 规则提取 → qwen3-32b 蒸馏
  → docs/memory/seed_packs/{name}/{meta.yaml / constraints.yaml / memories/*.md}

docs/memory/seed_packs/superpowers_sdlc/   ★ 原始记忆层（obra/superpowers 蒸馏）
  meta.yaml always_inject: true
  memories/ AD-SP-* / PAT-SP-* / SKL-SP-*（设计门禁 / TDD / 多层校验 / SDD / 评审）
  → bootstrap 写入 shared/{CC,PLATFORM,CC_testing,CC_governance}/ + MEMORY_INDEX
```

---

### Layer 6：横切关注点

本层是 Layer 1–5 共用的运行时底座，不单独构成一道 EP 工序。门控策略仍在 Layer 4；这里只提供被各层调用的原语。详见 [layer6_readme.md](src/mms/layer6_readme.md)。

```
src/mms/agent_tools/                 Track B 工具抽象（Track A 不经过注册表）
├── registry.py            ToolRegistry：JSON Schema + call() → ToolResult
└── tools.py               4 个内置工具
    ├── tool_query_ontology  → memory/graph_resolver.hybrid_search
    ├── tool_get_ast         → docs/memory/_system/ast_index.json
    ├── tool_dry_run_diff    → 语法 + 架构约束 + 安全扫描（不落盘）
    └── tool_run_pytest      → subprocess pytest
    tool_finish 由 autonomous_runner 追加，不在 tools.py 注册

src/mms/utils/                       配置 / 路径 / 校验 / 用量
├── mms_config.py          config.yaml 单例，缺字段用内置默认值
├── _paths.py              项目根（MMS_PROJECT_ROOT 优先）
├── ep_parser.py           EP Markdown 解析（workflow/ep_parser 为垫片）
├── validate.py / verify.py 记忆 Schema 与健康检查
├── model_tracker.py       model_usage.jsonl（写入失败不阻断生成）
└── ci_hook.py             pre-commit → mulan validate --changed-only

src/mms/resilience/                  失败隔离（不是 Unit 的 3-Strike）
├── retry.py               指数退避，耗尽抛 RetryExhaustedError
├── circuit_breaker.py     CLOSED → OPEN → HALF_OPEN，circuit_state.json
└── checkpoint.py          长任务断点 → _system/checkpoints/

src/mms/observability/               系统事件（不记录生成出的业务代码）
├── logger.py              alert_mulan.log，按天轮转，保留 30 天
├── audit.py               audit.jsonl / access_log.jsonl
├── incident.py            致命崩溃黑匣子
└── tracer.py              轻量 trace id（不是 EPTracer）

src/mms/trace/                       EP 级诊断（默认 Level 4；未 enable 时零开销）
├── event.py / tracer.py / collector.py
└── reporter.py            text / json / html（tkprof 风格）
```

---

## 核心架构详图

### Bootstrap v2 执行流程

```
mulan bootstrap [--root PATH] [--min-confidence 0.5] [--max-per-layer 10]
                [--skip-ast] [--skip-seeds] [--skip-memory-gen] [--skip-doc-absorb]
       │
       ▼ src/mms/bootstrap/ontology_populator.py
┌─────────────────────────────────────────────────────────────────────┐
│  Step 1   技术栈嗅探（dep_sniffer）                                  │
│    requirements.txt / pom.xml / go.mod / package.json              │
│    → detected_stacks: ["spring_boot"] confidence: 0.92             │
├─────────────────────────────────────────────────────────────────────┤
│  Step 1.5 ★ 项目文档自动扫描                                         │
│    扫描: CONTRIBUTING.md / .cursorrules / ARCHITECTURE.md 等         │
│    调用 seed_absorber.absorb(file) → CC/_absorb_draft/（待 promote） │
│    无 API Key 时静默跳过（不阻断主流程）                               │
├─────────────────────────────────────────────────────────────────────┤
│  Step 2   种子包注入（v2 legacy + v3.1）                             │
│    v2: src/mms/bootstrap/seed_packs/*/docs → 目标项目                │
│    v3.1: meta.always_inject ∪ detected_stacks                       │
│      → Repository.import_raw → shared/{layer}/ + MEMORY_INDEX       │
│    superpowers_sdlc 永久注入 11 条 AD/PAT/SKL 原始记忆               │
├─────────────────────────────────────────────────────────────────────┤
│  Step 3   AST 骨架化（ast_skeleton.py → parsers factory）            │
│    Python: 标准库 ast                                               │
│    Java / Go / TypeScript / TSX: Tree-sitter（缺依赖自动 RegexFallback）│
│    fingerprint: parser-independent（双模式切换零漂移）               │
│    → ast_index.json（file_path → {classes, methods, imports}）      │
├─────────────────────────────────────────────────────────────────────┤
│  Step 4   代码依赖图（code_graph_builder.py）                         │
│    → CodeGraph{depends_on, implements, in_degree 索引}              │
├─────────────────────────────────────────────────────────────────────┤
│  Step 5   ★ Evaluation DAG — 六路信号推断（v5.0）                    │
│                                                                     │
│  Stage 1: AST Override Pass（seed_packs/{stack}/match_conditions.yaml）                │
│    bases_contains / annotation_contains / name_suffix 命中即锁定层（confidence≈1.0）            │
│    示例：@RestController → ADAPTER(0.98) / @Entity → DOMAIN(0.95)   │
│                                                                     │
│  Stage 2: Conflict Detection（gap < 0.15 且属已知冲突对）             │
│    最高分与次高分差距 < 0.15 且属已知冲突对时                        │
│    采用路径信号 tiebreaker，并标记 _ambiguous                        │
│    示例：ADAPTER 与 DOMAIN 接近 → 依路径信号裁决                     │
│                                                                     │
│  Stage 3: 六路信号加权融合（未命中上述的类）                           │
│    ┌────────────┬────────┬─────────────────────────────────────┐    │
│    │ 信号       │ 权重   │ 示例                                 │    │
│    ├────────────┼────────┼─────────────────────────────────────┤    │
│    │ 路径信号   │ 25%    │ controller/ → ADAPTER               │    │
│    │ 命名信号   │ 25%    │ *Service → APP                      │    │
│    │ 注解信号   │ 30%    │ @Repository → DOMAIN                │    │
│    │ 继承信号   │ 10%    │ JpaRepository → DOMAIN(0.90)        │    │
│    │ 导入信号   │ 10%    │ 高入度 → DOMAIN/PLATFORM            │    │
│    │ 方法签名   │  0%*   │ handle/execute → ADAPTER            │    │
│    └────────────┴────────┴─────────────────────────────────────┘    │
│    * 默认关闭；Go 项目 profile 可激活（0.05）                        │
├─────────────────────────────────────────────────────────────────────┤
│  Step 6   生成初始记忆（memory_seed_generator.py）                   │
│    置信度 ≥ min_confidence → MEM-BOOT-NNN.md                        │
│    layer 字段直接写入 v5.0 通用层 ID（ADAPTER/APP/DOMAIN/PLATFORM/CC）│
├─────────────────────────────────────────────────────────────────────┤
│  Step 7   Bootstrap 结构性 GC + Schema 演进反馈                      │
│    _run_structural_gc()：软归档已删除类的孤立 MEM-BOOT-*.md          │
│    schema_evolution.py：生成高空字段率/模糊推断/UNKNOWN 统计报告      │
└─────────────────────────────────────────────────────────────────────┘

验证结果（零 LLM 调用，4 个 stack 压测矩阵）：
  FastAPI-Demo（Python）     ：v5.0 universal layer ID 合规
  Spring-Boot-Demo（Java）   ：Controller→ADAPTER / Repository→DOMAIN / 幂等
  Go-Gin-Demo（Go）          ：go_gin profile / path 信号主导
  NestJS-Demo（TypeScript）  ：★ v5.0 新增 / @Controller→ADAPTER / @Entity→DOMAIN
```

---

### Autonomous Runner（Track B）执行流程

```
mulan ep run EP-NNN  （config.yaml: execution_mode=autonomous）
       │
       ▼ ep_runner._resolve_execution_track()
       │  读取 agent.execution_mode / agent.autonomous_models
       │
       ▼ execution/autonomous_runner.run_autonomous()
┌─────────────────────────────────────────────────────────────────────┐
│  初始化                                                              │
│  ├── 读取 config: max_turns=10 / token_budget=80000 / timeout=600s  │
│  ├── get_tool_registry() → 4 个工具 + tool_finish                   │
│  └── BailianProvider.complete_with_tools() 可用性检查               │
├─────────────────────────────────────────────────────────────────────┤
│  System Prompt 注入                                                  │
│  ├── 任务描述（EP 文件首行标题）                                      │
│  ├── ToolRegistry.get_system_prompt_section()（4 个工具使用说明）    │
│  └── 安全约束（必须经过 tool_dry_run_diff 验证）                     │
├─────────────────────────────────────────────────────────────────────┤
│  ReAct 循环（Turn 1 ~ max_turns）                                    │
│                                                                     │
│    LLM complete_with_tools(messages, tools)                         │
│           │                                                         │
│    response.tool_calls?                                             │
│      ├─ YES → tool_registry.call(name, **args) → Observation        │
│      │         messages.append(tool_result)                         │
│      │         特殊：tool_finish → 退出循环                          │
│      └─ NO  → text_content → 追加 "请继续" 提示                    │
│                                                                     │
│  三重安全边界：                                                      │
│    elapsed > timeout_s  → finish_reason="timeout"                  │
│    turn > max_turns     → finish_reason="max_turns"                 │
│                            （raise_on_max_turns=True 时抛出         │
│                              MaxTurnsExceededError，供测试断言）    │
│    LLM 调用异常         → finish_reason="error"（不抛出）           │
└─────────────────────────────────────────────────────────────────────┘
```

---

### ObjectType 全景图（v5.0，10 种）

```
代码结构对象（4 种）
┌─────────────┐   ┌──────────────┐   ┌─────────────────┐   ┌──────────────────┐
│  CodeFile   │   │  CodeClass   │   │   CodeModule    │   │  DomainConcept   │
│  file_path  │   │  class_fqn   │   │  module_path    │   │  concept_id      │
│  lang       │   │  bases[]     │   │  lang           │   │  keywords[]      │
│  fingerprint│   │  annotations │   │  file_count     │   │  related_to[]    │
│  inferred_  │   │  methods[]   │   │  inferred_layer │   │  is_auto_gen     │
│    layer    │   │  signal_     │   │  dominant_obj_  │   └──────────────────┘
└─────────────┘   │  breakdown   │   │    type         │
                  └──────────────┘   └─────────────────┘

记忆图谱对象（v5.0，共享 _memory_base.yaml）
┌─────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐
│  Pattern    │  │  Decision    │  │  AntiPattern │  │  BusinessFlow    │
│ PAT-* 前缀  │  │  AD-* 前缀   │  │  ANTI-* 前缀 │  │  BIZ-* 前缀      │
│ category    │  │  status      │  │  symptoms    │  │  steps_summary   │
│ applicab-   │  │  context     │  │  causes      │  │  involves_layers │
│   ility     │  │  decision    │  │  consequen-  │  │  actors          │
│ code_example│  │  consequen-  │  │    ces       │  └──────────────────┘
│ anti_pattern│  │    ces       │  │  refactoring │
│    _risk    │  │  alternatives│  │    _path     │
└─────────────┘  └──────────────┘  └──────────────┘

向后兼容（保留）
┌─────────────┐  ┌──────────────┐
│ MemoryNode  │  │ ArchDecision │
│ MEM-* 前缀  │  │  AD-* 前缀   │
│ (通用节点)  │  │  (旧版ADR)   │
└─────────────┘  └──────────────┘
```

---

### OntologyRegistry 架构图

```
┌────────────────────────────────────────────────────────────────────┐
│                       OntologyRegistry                             │
│              src/mms/ontology/registry.py                          │
│                                                                    │
│  ┌──────────────────────┐   ┌──────────────────────────────────┐  │
│  │  ObjectTypeRegistry  │   │       FunctionRegistry           │  │
│  │  objects/*.yaml      │   │  functions/*.yaml                │  │
│  │  get(type_id)        │   │  register_implementation(fn, py) │  │
│  │  validate(id, inst)  │   │  call(fn_id, **kwargs)           │  │
│  └──────────────────────┘   └──────────────────────────────────┘  │
│                                                                    │
│  ┌──────────────────────┐   ┌──────────────────────────────────┐  │
│  │   ActionRegistry     │   │          RuleEngine              │  │
│  │  actions/*.yaml      │   │  按 ActionDef.rules 顺序执行     │  │
│  │  check_submission_   │   │  skip_if / condition 处理        │  │
│  │    criteria(id, ctx) │   │  路由 function_rule / validation  │  │
│  └──────────────────────┘   └──────────────────────────────────┘  │
│                                                                    │
│  validate_completeness()  ← 启动时校验所有引用是否可解析            │
│  summary()                ← 打印已加载的 ObjectType/Fn/Action 数量 │
└────────────────────────────────────────────────────────────────────┘

加载路径：
  assets/ontology_schema/objects/*.yaml   → ObjectTypeRegistry
  assets/ontology_schema/functions/*.yaml → FunctionRegistry
  assets/ontology_schema/actions/*.yaml   → ActionRegistry
  assets/ontology_schema/links/*.yaml     → LinkTypeRegistry（memory/link_registry.py）
```

---

### 记忆图谱检索架构

```
检索请求（任务描述 / 关键词 / 文件路径）
       │
       ▼ hybrid_search(keywords)  ← graph_resolver.py
       │
       ├─[优先] find_by_concept(keywords)
       │         _concept_to_ids 反向索引 → O(1) DomainConcept 定位
       │         ↓ 结果 < 阈值（默认 3 条）时
       │
       ├─[Fallback] _keyword_fallback(keywords)
       │             标题 + tags Jaccard 匹配
       │
       └─[扩展] typed_explore(path_intent)
                 沿 LinkType 有向边遍历，路径可配置：

   路径名               边序列                    用途
   ──────────────────────────────────────────────────
   concept_lookup       about → related_to       概念级知识查询
   code_change_impact   cites → impacts          代码变更影响分析
   knowledge_expand     related_to → derived_from 知识图谱扩展
   drift_propagation    cites_reverse → about     新鲜度漂移传播

遍历路径可配置：assets/ontology_schema/_config/traversal_paths.yaml
（新增路径不改 graph_resolver.py 代码）
```

---

### 五层记忆空间

```
docs/memory/shared/                      保护系数（GC 淘汰难度）
├── CC/          架构约束（ADR/反模式/红线）    0.5  ← 最难淘汰
│   └── AD-SEED-001.md / AD-SEED-002.md
│       _absorb_draft/（Rule Absorber 草稿，待人工 promote）
├── PLATFORM/    横切平台能力（认证/鉴权/配置）  0.2
├── DOMAIN/      业务领域核心（实体/聚合根/规则） 0.3
├── APP/         应用用例编排（CQRS/Saga）     0.1
└── ADAPTER/     外部适配（REST/DB/MQ）        0.0  ← 最易淘汰
    （各目录随 Bootstrap v2 / EP 蒸馏自动填充）

记忆 front-matter 标准格式（v5.0）：
---
id: PAT-001                  # Pattern:PAT-* / Decision:AD-* / AntiPattern:ANTI-* / BizFlow:BIZ-*
object_type: pattern         # pattern / decision / anti-pattern / business-flow
layer: DOMAIN                # v5.0 通用层：ADAPTER/APP/DOMAIN/PLATFORM/CC/CC_testing...
tier: warm                   # hot / warm / cold / archive
tags: [ddd, repository]
cites_files:
  - backend/domain/user_repository.py
about_concepts:
  - repository
ast_pointer:
  file_path: backend/domain/user_repository.py
  class_name: UserRepository
  fingerprint: sha256:abc123
  drift: false
provenance:
  trigger_type: bootstrap_v2 | ep_postcheck_passed
  generated_at: 2026-05-06
  layer_confidence: 0.92
version: 1
created_at: 2026-05-06
---
```

---

### MDR 诊断基础设施

告警、Incident 与 EP Trace 的实现归 [Layer 6](src/mms/layer6_readme.md)。Layer 4 在质量门控中消费这些记录，不另建一套日志。

```
┌─────────────────────────────────────────────────────────────────────┐
│                 MDR（Mulan Diagnostic Repository）                   │
│                                                                     │
│  全局告警日志（alert_mulan.log）                                      │
│    写入: docs/memory/private/mdr/alert/（按天轮转，保留 30 天）       │
│    触发: 启动 / 关闭 / 熔断 / 崩溃                                   │
│                                                                     │
│  Incident Dump 黑匣子（incident.py）                                 │
│    触发: sys.excepthook 全局接管致命崩溃                              │
│    保全: call_stack.dmp / prompt_context.txt / incident_manifest    │
│                                                                     │
│  EP 级诊断追踪（Oracle 10046 风格）                                   │
│    Level 1  Basic   — 步骤耗时、成功/失败                            │
│    Level 4  LLM     — + 模型名、token、重试次数                      │
│    Level 8  FileOps — + 文件写入路径、Scope Guard                    │
│    Level 12 Full    — + LLM prompt/response 片段                    │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 文件结构

```
mms/
├── cli.py                         CLI 入口（mulan <command>）
├── pyproject.toml
├── layer1_readme.md … layer5_readme.md   Layer 1–5 架构说明
├── src/mms/layer6_readme.md       Layer 6 横切关注点
├── .env.memory                    LLM API 密钥（gitignore）
│
├── src/mms/                       ★ 主线实现
│   ├── agent_tools/               ★ Layer 6 工具抽象
│   │   ├── registry.py            ToolRegistry（JSON Schema + 统一 call）
│   │   └── tools.py               4 个内置工具实现
│   ├── ontology/                  动态本体注册表
│   ├── bootstrap/                 Bootstrap v2（六路信号 + Tree-sitter）
│   │   ├── signal_fusion.py / ontology_populator.py / schema_evolution.py
│   │   ├── v31_seed_installer.py / code_graph_builder.py / memory_seed_generator.py
│   │   └── seed_packs/            ★ v2 框架种子包唯一来源
│   ├── workflow/ / dag/ / execution/
│   ├── memory/                    记忆图谱（经 MemoryRepository）
│   ├── ports/ / adapters/         存储中立端口 + MarkdownRepository（当前唯一后端）
│   ├── analysis/                  静态分析 + parsers（tree_sitter / regex）
│   ├── providers/                 仅百炼（bailian.py + factory）
│   ├── diagnostics/ core/
│   ├── utils/ resilience/ observability/ trace/   ★ Layer 6
│
├── assets/ontology_schema/        ★ 本体 Schema 唯一来源（v5.0 YAML）
├── docs/memory/                   ★ 运行时记忆库
│   ├── MEMORY_INDEX.json          唯一运行时索引（Schema v5）
│   ├── shared/ / private/ / templates/
│   ├── seed_packs/                运行时/横切种子（含 superpowers_sdlc）
│   └── _system/                   config.yaml / ast_index.json / …
│
├── docs/plans/modernization/      Phase 0–5 执行计划与验收记录
├── scripts/                       migrate_index_v5 / migrate_fingerprints / …
├── benchmarks/ / benchmark/       现代化基线 + Benchmark v2
├── spike/memoria_poc/REPORT.md    Memoria No-Go 决策报告（实验代码已移除）
└── tests/                         主线测试（含 ports / tree_sitter / memoria 边界）
```

---

## 快速开始

### 安装

```bash
git clone https://github.com/allengaoo/mms.git ~/code/mms
cd ~/code/mms
python3 -m venv .venv && source .venv/bin/activate
# 开发环境：含 pytest 等；Tree-sitter 建议一并安装（CI 亦安装 mulan[tree_sitter]）
pip install -e ".[dev,tree_sitter]"
mulan --help
```

### 配置 LLM Provider

```bash
# .env.memory（gitignore，不提交）
DASHSCOPE_API_KEY=sk-your-key-here
DASHSCOPE_MODEL_REASONING=qwen3-32b
DASHSCOPE_MODEL_CODING=qwen3-32b
```


| 任务 | 模型 |
| --- | --- |
| 意图合成 / DAG / 代码生成 / 评审 / 蒸馏 / Track B | `qwen3-32b` |


### 冷启动新项目（Bootstrap v2，零 LLM）

```bash
# 在目标项目根目录执行（< 5 秒）
mulan bootstrap --root /path/to/your/project

# 控制参数
mulan bootstrap --min-confidence 0.5    # 层推断最低置信度
mulan bootstrap --max-per-layer 10      # 每层最多生成记忆数
mulan bootstrap --skip-memory-gen       # 只做结构分析
mulan bootstrap --skip-doc-absorb       # 跳过项目文档自动蒸馏
mulan bootstrap --dry-run               # 预览，不写文件
```

### 开始第一个任务

```bash
mulan synthesize "新增批量导出 API" --template ep-backend-api
mulan ep run EP-001 --auto-confirm      # 全自动 Track A Pipeline
```

### 切换到 Autonomous 模式（Track B）

```bash
# docs/memory/_system/config.yaml
agent:
  execution_mode: "autonomous"      # 或 "auto"
  autonomous_models: ["qwen3-32b"]
  max_autonomous_turns: 10
  autonomous_token_budget: 80000

mulan ep run EP-001                 # 自动走 Track B ReAct 循环
```

---

## Benchmark v2

三层模块化评测框架，用于量化 Mulan 的核心价值主张。


| 层                | 指标                                     | 运行模式                 | 说明                                           |
| ---------------- | -------------------------------------- | -------------------- | -------------------------------------------- |
| **L1 SWE-bench** | ΔPass@1、Info Density                   | 离线/在线双模式             | Mulan-Enhanced vs Baseline 双轨对比              |
| **L2 记忆质量**      | D1 精准检索 / D2 注入提升 / D3 跨任务留存 / D4 漂移检测 | D1/D4 离线，D2/D3 需 LLM | 四维记忆质量评分                                     |
| **L3 安全门控**      | 检出率 / 漏报 / 误报                          | 完全离线（< 1s）           | SanitizationGate + MigrationGate + ArchCheck |


```bash
# 快速离线运行（当前得分 L3: 94.7%）
python benchmark/run_benchmark.py

# 在线模式（需配置 LLM API + Docker）
python benchmark/run_benchmark.py --level online --layers l1 l2
```

> **旧版 Benchmark**（检索质量对比 BM25 vs Hybrid RAG vs Ontology）已归档至 `benchmark/v1_legacy/`，不再维护。

---

## CLI 参考

### EP 工作流

```bash
mulan synthesize "描述" --template ep-backend-api
mulan ep run EP-NNN --auto-confirm
mulan ep run EP-NNN --from-unit U3
mulan ep run EP-NNN --dry-run
mulan ep status EP-NNN
```

### 记忆管理

```bash
mulan search kafka replication
mulan inject "新增 API"
mulan list --tier hot
mulan list --layer DOMAIN
mulan graph stats
mulan graph explore AD-002
mulan graph file backend/api/routes.py
mulan gc                      # 重建 MEMORY_INDEX.json + 只读熵扫描
mulan gc --update-index-only  # 只重建索引
mulan gc --apply-gc           # 重建索引并执行 LFU 降级/归档
mulan gc --dry-run --apply-gc # 预览生命周期动作
mulan validate --changed-only
python scripts/migrate_index_v5.py   # 幂等全量重建索引
```

### 种子包管理

```bash
mulan seed list
mulan seed ingest <url>             # URL 或本地文件
mulan seed ingest <url> --dry-run
mulan seed ingest-batch <url1> <url2>
```

### 诊断追踪

```bash
mulan trace enable EP-NNN --level 4
mulan trace show EP-NNN
mulan diag status
mulan diag list
mulan diag pack <incident_id>
```

### 记忆图谱可视化诊断

```bash
# 生成记忆图谱 HTML 诊断页（3 Tab 交互式页面）
python3 scripts/visualize_memory.py --open

# 指定参数
python3 scripts/visualize_memory.py -o /tmp/viz.html --project MyApp
python3 scripts/visualize_memory.py --memory-root docs/memory --open
```

### 系统维护

```bash
mulan status
mulan verify
mulan hook install
mulan bootstrap --root /path/to/project
mulan codemap / mulan funcmap
mulan ast-diff
```

---

## 测试

```bash
# CI 同款：Tree-sitter 依赖 + 主回归
pip install -e ".[dev,tree_sitter]"
pytest tests/ -v --ignore=tests/benchmark --ignore=tests/dag --ignore=tests/integration --ignore=tests/execution --ignore=tests/eval
pytest tests/ -m "not slow and not integration"       # 快速单元测试
pytest tests/integration/ -m integration              # 集成测试（真实 CLI）
pytest tests/ --cov=src/mms --cov-report=html
# 缺 Tree-sitter 时相关用例会 importorskip；marker: requires_tree_sitter
```

### 现代化相关新增测试（2026-07）

| 类别 | 测试文件 | 覆盖点 |
| --- | --- | --- |
| 端口契约 | `test_memory_ports.py` / `test_ports_contract.py` / `test_no_bypass_writes.py` | front-matter 往返、Repository 契约、禁止绕过写入 |
| 索引 / GC | `test_index_v5.py` / `test_gc_loop.py` / `test_graph_cache.py` | v5 索引钩子、LFU 闭环、跨实例缓存失效 |
| Tree-sitter | `test_tree_sitter_extraction.py` / `test_parser_dispatch.py` / `test_fingerprint_stability.py` / `test_tree_sitter_fallback.py` | 三语言+tsx 提取、分发、探测失败降级、fingerprint 一致 |
| 存储边界 | `test_memory_backend_boundary.py` | Memoria No-Go：仅 markdown 后端；拒绝 memoria；无 memoria 适配器模块 |
| v3.1 原始记忆 | `test_v31_seed_installer.py` | `always_inject` 发现、写入 shared、索引更新、流程门禁加载 |

既有 Layer 2 / Bootstrap / Diagnostics / Autonomous Runner 测试集仍为回归基线。


---

## 配置说明（docs/memory/_system/config.yaml）

```yaml
runner:
  timeout_llm: 180
  max_retries: 2
  enable_internal_review: false

cost_estimator:
  token_min: 1500
  token_max: 16000

graph:
  confidence_threshold: 3

gc:
  edge_decay_factor: 0.8
  edge_prune_threshold: 0.2
  eviction_weights:
    alpha: 0.3     # 时间衰减
    beta:  0.4     # 访问频率（LFU）
    gamma: 0.3     # 图结构重要性（in-degree）

analysis:
  use_tree_sitter: true                 # Java/Go/TS/TSX 默认 Tree-sitter；缺依赖自动 Regex 降级
  tree_sitter_languages: [java, go, typescript, tsx]

# 弹性工具链配置
agent:
  execution_mode: "pipeline"        # pipeline | autonomous | auto
  autonomous_models: ["qwen3-32b"]  # 支持 Tool-Calling 的模型名（Track B）
  max_autonomous_turns: 10
  autonomous_token_budget: 80000
  autonomous_timeout: 600
```

---

## License

MIT License — 见 [LICENSE](LICENSE)