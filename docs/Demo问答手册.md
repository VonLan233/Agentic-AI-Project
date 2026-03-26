# Demo 问答手册 — 多语言需求分析 AI Agent (Multilingual Requirements Analysis AI Agent)

> 面向明天 Demo 的高频问题 + 标准答案，按主题分类，直接背即可。

---

## 一、架构类 (Architecture) — 必问

### Q1: 你的系统整体架构是什么？

**答：** 基于 LangGraph 构建的四阶段 AI 管线 (pipeline)，组织为一个 supervisor graph（主控图）+ 4 个 agent 子图 (subgraph)：

| Agent | 节点 (Nodes) | 职责 |
|-------|------|------|
| Preprocessing（预处理） | input_router → voice/doc/text → language_detect | 输入路由 (routing)、转写/解析、语言检测与翻译 |
| Structuring（结构化） | req_splitter → req_structurer → req_classifier | 拆分 (splitting)、结构化、分类 (classification) |
| Quality（质量检查） | ambiguity ‖ conflict ‖ completeness → quality_merge → question_generate | 并行 (parallel) 质量检查、评分 (scoring)、生成补充问题 (supplementary questions) |
| Output（输出） | doc_generate → translate_output | SRS 文档生成、三语言预计算翻译 (pre-computed translation) |

共 **13 个处理节点 (processing nodes)**，通过 WebSocket 逐节点推送进度。

### Q2: 为什么叫 supervisor graph？它和简单的四步 chain 有什么区别？

**答：** supervisor 层（`graph.py`）本身确实是四个子图的固定顺序链接——**智能路由下沉到了子图内部 (routing logic is delegated to subgraphs)**。比如 Preprocessing 子图有 `conditional_edges`（条件边），根据输入类型（voice/document/text）动态路由到不同节点；Quality 子图用 fan-out/fan-in（扇出/扇入）实现三路并行检查。所以"supervisor + 子图"的分层设计 (layered design) 是为了关注点分离 (separation of concerns) 和独立可测试 (independently testable)，不是简单的线性 chain。

### Q3: Quality 子图的并行 (parallel execution) 是怎么实现的？

**答：** LangGraph 的 fan-out 机制——`START` 节点同时连接三条边 (edges) 到 `ambiguity_check`（歧义检查）、`conflict_check`（冲突检查）、`completeness_check`（完整性检查），底层用 `asyncio.gather` 实现异步 I/O 并发 (async I/O concurrency)。三个节点同时发出 LLM 请求，谁先返回谁先完成，全部返回后才进入 `quality_merge` 节点。

**追问：用 Ollama 时也是并发吗？**
答：代码层面是并发的（三个协程 (coroutines) 同时 await），但 Ollama 服务端默认 `OLLAMA_NUM_PARALLEL=1`，所以请求会在服务端排队 (queued)，实际效果接近串行 (sequential)。这是 Ollama 的限制，不是我们的架构问题。

### Q4: State（状态）是怎么设计的？并行写入会不会冲突？

**答：** 使用 `TypedDict(total=False)` 定义全局 state，所有节点共享同一个 state 对象。三个并行质量检查写入**不同的 key**（`ambiguity_issues`、`conflict_issues`、`completeness_issues`），不存在 key 冲突，所以不需要 reducer（归约器）。唯一使用 reducer 的是 `thinking_log`（思维链日志），它用 `Annotated[list[dict], operator.add]` 做追加合并 (append-merge)，因为所有节点都往这个 key 写。

---

## 二、LLM 与 Provider 类（高频）

### Q5: 怎么切换 LLM 提供商 (provider)？

**答：** 改 `.env` 文件的 `LLM_PROVIDER` 一个环境变量即可，支持 `openai`、`anthropic`、`ollama` 三个选项。`config.py` 的 `get_llm()` 函数根据这个变量返回对应的 LangChain chat model（`ChatOpenAI` / `ChatAnthropic` / 自定义 `OllamaThinkingChat`）。对上层节点完全透明 (transparent)，都是统一的 `AIMessage` 接口。

### Q6: 为什么要自己写 OllamaThinkingChat（自定义 Ollama 封装）？

**答：** 官方 `langchain_ollama` 包在解析 Ollama 响应时会丢弃 `thinking` 字段（思维链）。我们需要把 LLM 的 thinking chain（思维链）展示给用户（增加透明度），所以自己封装了一个直接调用 Ollama `/api/chat` 接口的 wrapper（包装器），把 `thinking` 内容保留在 `AIMessage.additional_kwargs` 中。

### Q7: JSON 输出怎么保证可靠？

**答：** 两层保障：

1. **Prompt 层**：要求 LLM 返回纯 JSON，Ollama 额外开启 `format="json"` 强制 JSON mode
2. **解析层 (parsing layer)**：`json_utils.py` 实现了 7 层容错解析策略 (7-layer fault-tolerant parsing)——直接解析 → 剥 Markdown 代码块 (strip code blocks) → 提取 `{...}` 子串 (substring extraction) → 修复未加引号的 key (fix unquoted keys) → 清理注释/尾逗号/控制字符 (cleanup) → 修复字符串内部未转义引号 (fix interior quotes) → 修复截断 JSON (repair truncated JSON)

全部失败则自动重试 (retry) 最多 3 次，3 次都失败才抛异常 (raise exception)，**不会编造假数据 (no hallucinated fallback)**。

**追问：为什么不用 function calling 或 structured output？**
答：为了兼容三个 provider 的最低公共分母 (lowest common denominator)——Ollama 本地模型不支持 function calling。用 prompt + 容错解析的方案，三个 provider 通用。实测成功率接近 100%。

---

## 三、多语言处理 (Multilingual Processing) — 必问

### Q8: 多语言是怎么工作的？

**答：** 三阶段策略 (three-phase strategy)：

1. **输入端 (Input)**：`language_detect` 节点自动检测语言 (auto-detect)，非英文内容通过 LLM 分块翻译 (chunked translation) 为英文，存入 `english_text`。原文保留在 `original_transcript`（原始转录）
2. **处理端 (Processing)**：全部 13 个节点统一在英文下工作 (English as working language)，保证分析一致性
3. **输出端 (Output)**：`translate_output` 节点预计算 (pre-compute) en/zh/ms 三种语言版本（结构化数据 + SRS 文档），前端切换语言**零延迟 (zero latency)**，无需额外 API 调用

### Q9: 翻译时技术术语 (technical terms) 怎么保留？

**答：** `language_detect` 节点在翻译前提取技术术语列表 (`preserved_terms`)，翻译 prompt 中明确要求"保留这些术语不翻译 (preserve these terms untranslated)"。术语识别基于一个**静态正则匹配集合 (static regex pattern set)**（约 24 个常见技术词如 API、JWT、CRUD 等）。

**已知局限 (known limitation)：** 静态列表无法覆盖项目专有术语 (domain-specific terms)。如果文档中有领域特有名词不在列表里，可能在翻译时丢失语义 (semantic loss)。

### Q10: 翻译阶段为什么要多花那么多时间？

**答：** `translate_output` 对 zh 和 ms 两种语言，每种内部并发 4 路翻译（需求 requirements + 问题 questions + issues + 文档 document），共 8 路 `asyncio.gather`。用 OpenAI GPT-4o 约多花 10-20 秒；换来前端语言切换零延迟 (zero-latency language switching) 的用户体验。

---

## 四、质量评估 (Quality Assessment) — 高频

### Q11: 质量评估包含哪些维度 (dimensions)？

**答：** 当前实现了 PRD 定义的 6 个维度中的 4 个：

| 维度 | 覆盖情况 | 实现方式 |
|------|---------|---------|
| 完整性 (Completeness) | ✅ 已覆盖 | `completeness_check`：缺失错误处理 (error handling)、NFR（非功能性需求）、CRUD、角色权限 (role permissions)、数据验证 (data validation)、集成细节 (integration details) |
| 清晰性 (Clarity / Unambiguity) | ✅ 已覆盖 | `ambiguity_check`：模糊量词 (vague quantifiers)、主观术语 (subjective terms)、弱动词 (weak verbs)、被动语态 (passive voice)、缺失边界条件 (missing boundary conditions) |
| 一致性 (Consistency) | ✅ 已覆盖 | `conflict_check`：直接矛盾 (direct contradictions)、资源冲突 (resource conflicts)、优先级冲突 (priority conflicts)、边界重叠 (boundary overlap)、依赖缺口 (dependency gaps) |
| 可验证性 (Verifiability) | ⚠️ 部分覆盖 | 分散在 ambiguity + completeness 检查中，非独立维度 |
| 可行性 (Feasibility) | ❌ 未覆盖 | 无技术可行性分析 |
| 原子性 (Atomicity) | ❌ 未覆盖 | 拆分步骤 (splitting step) 隐式处理，但无拆分后质量回检 |

### Q12: 评分公式 (scoring formula) 怎么算的？

**答：** `score = 1.0 - (errors × 0.15 + warnings × 0.05 + info × 0.01) / total_reqs`，clamp（钳制）到 [0, 1]。这是确定性公式 (deterministic formula)，不依赖 LLM，在 `quality_merge` 节点（纯 Python，无 LLM 调用）中计算。

**追问：这个公式对大文档太宽容 (lenient)、小文档太严苛 (harsh)？**
答：是的，这是已知特性。除以需求总数 (total_reqs) 意味着 100 条需求中 7 个 error 只扣 1%，但 1 条需求 7 个 error 就直接归零。PRD v1.2 已确认采用此公式。改进方向是用 per-requirement 打分 (per-requirement scoring) 再取加权平均 (weighted average)，但当前阶段此公式已被甲方认可。

### Q13: 质量标准依据是什么？IEEE 830？

**答：** 受 IEEE 830（IEEE 软件需求规格说明推荐实践标准）启发但不是严格遵循 (inspired by, not strictly compliant)。质量检测维度与 IEEE 830 的需求质量属性 (requirement quality attributes)——完整性 (completeness)、无歧义性 (unambiguity)、一致性 (consistency)、可验证性 (verifiability)——高度吻合，评分公式是项目自定义的。可以说"质量评估维度参考了 IEEE 830 标准中的需求质量属性"。

---

## 五、PRD 差异类 (PRD Gap Analysis) — 甲方必问

### Q14: PRD 要求但你们没实现的有哪些？

**答（按影响排序）：**

| 优先级 | 未实现项 | 应对话术 |
|--------|---------|---------|
| 高 | 结构化字段 (structured fields) 缺少"功能目标 (functional objective)、输入 (input)、输出 (output)" | PRD v1.2 新增了验收标准字段 (acceptance criteria) 替代，且我们额外实现了 type/category/acceptance_criteria 增强字段 |
| 中 | FR-2.2.4 无法填充的字段标记【待补充 (TBD)】 | 可通过修改 prompt 低成本实现 |
| 中 | FR-3.6 编辑历史 (edit history) / 撤销重做 (undo/redo) | 当前定位为"导出前人工精修 (manual refinement before export)"，非完整 IDE |
| 低 | FR-2.3.5 企业专属质量标准 (custom enterprise quality standards) | PRD 标记为"可以实现 (nice-to-have)"，RAG 架构已就绪可扩展 |
| 低 | FR-4.6/4.7/4.8 导出转录/录音/结构图 | PRD v1.2 已降级为"暂不实现 (deferred)" |

### Q15: 你们额外做了但 PRD 没要求的有哪些？

**答（挑重点说）：**

- **验收标准字段 (acceptance criteria)**——每条需求自动生成 2-4 条可测试条件 (testable conditions)
- **SRS 文档生成 (SRS document generation)**——完整的 Markdown SRS，含执行摘要 (executive summary)、追溯矩阵 (traceability matrix)、术语表 (glossary)
- **WebSocket 实时进度 (real-time progress)**——逐节点状态推送 (node-by-node status streaming)
- **JSON 7 层容错解析 (7-layer fault-tolerant JSON parsing)**——保证系统稳定性 (system robustness)
- **多 LLM 提供商切换 (multi-provider LLM switching)**——OpenAI/Anthropic/Ollama 三家一键切换
- **完全离线模式 (fully offline mode)**——Ollama + faster-whisper，零云端依赖 (zero cloud dependency)
- **三语言预计算翻译 (pre-computed trilingual translation)**——前端切语言零延迟
- **Docker 容器化部署 (containerized deployment)**

### Q16: PRD v1.0 和 v1.2 有什么变化？

**答：** v1.2 做了三件事：
1. **落实了 v1.0 的待决事项 (open items)**——10 条中 7 条已确认（技术方案、部署方案、语言范围）
2. **将我们超额完成的功能写入 PRD (formalized our over-delivered features)**——评分公式、13 子类别、WebSocket、JSON 容错等
3. **降级了暂不实现的需求 (deferred unimplemented requirements)**——泰米尔语、FR-4.6~4.8、RBAC（基于角色的访问控制）、AES-256 等标注"暂不实现"

**结论：v1.2 对我们更有利——它确认了我们做的，降级了我们没做的。**

---

## 六、技术细节类 (Technical Details) — 可能追问

### Q17: 语音输入用什么引擎 (Speech-to-Text engine)？

**答：** 双引擎 (dual engine)：有 OpenAI API Key 时用 **Whisper API**（云端，25MB 文件大小限制，约 30-40 分钟 MP3），没有时 fall back（回退）到 **faster-whisper** 本地模型（离线，无大小限制但速度取决于硬件）。没有分段处理 (no chunking)，整个音频一次性发送。

### Q18: 文档解析 (document parsing) 支持哪些格式？

**答：** PDF（PyMuPDF）、DOCX（python-docx）、PPTX（python-pptx）、TXT、Markdown。在 `document_parse` 节点处理，根据文件扩展名 (file extension) 选择对应解析器 (parser)。

### Q19: 导出 (export) 支持哪些格式？

**答：** Word（python-docx）、PDF（fpdf2）、Markdown（纯文本）。每种格式都支持选择语言（en/zh/ms）和报告类型（full SRS / executive summary）。

### Q20: 数据怎么存储的 (data persistence)？

**答：** 内存存储 (in-memory storage)（`session_store.py` 中的 Python dict）。Demo 阶段的设计选择，不做持久化 (no persistence)。重启全丢 (data lost on restart)。生产环境可迁移到 Redis/PostgreSQL，LangGraph 的 checkpointer（检查点器）从 `MemorySaver` 换成 `SqliteSaver` / `PostgresSaver` 只需改一行代码。

### Q21: 成本 (cost) 和性能 (performance)？

**答（实测数据）：**

| 指标 | OpenAI GPT-4o | Ollama 本地 (local) |
|------|-------------|------------|
| 处理时间 (latency)（10-15 条需求） | 40-60 秒 | 2-3 分钟 |
| 每份文档成本 (cost per document) | ~$0.25 | $0（电费除外） |
| LLM 调用次数 (API calls) | ~20 次 | 同 |

选择支持 Ollama 离线模式的重要原因之一是高频使用时云端成本会累积 (cost accumulation)。

---

## 七、边界场景类 (Edge Cases) — 刁钻追问

### Q22: 如果输入的不是需求文档（比如一封情书），系统会怎样？

**答：** 系统没有输入内容验证机制 (no input validation)。会把任何文本当作需求文档处理——情书会被拆分成 REQ-001 等。更危险的是，如果 LLM 硬编出格式正确的"需求"，质量检查可能一个 issue 都报不出来，评分很高——即 **garbage in, confident garbage out（垃圾输入，高置信度的垃圾输出）**。这是已知缺陷，改进方案是在 `language_detect` 之后加一个内容分类节点 (content classification node) 判断输入是否为需求相关文档。

### Q23: 编辑需求后评分会更新吗？

**答：** 不会。当前管线是单次执行无循环 (single-pass, no loop)，编辑后不重跑质量检查。在线编辑模块的定位是"导出前的人工精修 (manual refinement before export)"，不是重新分析。要实现编辑后重评估 (re-evaluation)，架构上可以把 Quality Agent 抽出来做成独立可调用的 API——LangGraph 子图独立编译 (independently compilable subgraph) 的设计已经为这个扩展留好了口子。

**低成本折中方案 (low-cost workaround)：** 前端把编辑过的需求关联的 issues 标记为 "stale"（可能已过时），让用户知道信息已不是最新的。纯前端改动，无需后端修改。

### Q24: batch_size 溢出上下文窗口 (context window overflow) 怎么办？

**答：** `_BATCH_SIZE = 20` 硬编码 (hardcoded) 在节点文件里，没有动态 catch-and-retry（捕获并缩小批次重试）逻辑。如果 20 条需求拼起来超出上下文窗口，直接报错。实际上 20 条需求的 token 量远低于 GPT-4o 的 128K 窗口，所以正常使用不会触发。PRD v1.2 新增 NFR-4 也建议单次分析 50 条以内。

### Q25: 为什么 req_structurer 的 prompt 没有 type 和 category 字段？

**答：** type（功能性/非功能性分类）和 category（13 子类别）由独立的 `req_classifier` 节点单独处理。structuring 和 classification 故意拆成两步是为了关注点分离 (separation of concerns)——structurer 专注格式化 (formatting)，classifier 专注分类 (classification)。prompt 和 TypedDict 之间的差异不是 bug，是分工设计 (design by division of labor)。

---

## 八、应急话术 (Emergency Responses) — 万能兜底

**被问到没实现的功能时：**
> "这个功能在 PRD v1.2 中已标注为'暂不实现/待确认 (deferred / TBD)'，当前版本聚焦核心管线的完整度和质量。架构设计上已为该功能预留了扩展空间 (extensibility by design)。"

**被问到技术缺陷时：**
> "这是已知的架构限制 (known architectural limitation)，当前是 Demo 阶段的设计选择 (design trade-off)。生产部署时会……（说改进方案）"

**被问到不知道的细节时：**
> "这个我确认一下代码再回复您。"（不要硬编答案）

---

*生成时间：2026-03-25*
