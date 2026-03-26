# Q&A Defense Preparation — Workflow Design & Technical Decisions

> Anticipated questions from the Agentic AI course professor, with prepared answers.
> Focus: workflow design, automation logic, LangGraph usage, and technical trade-offs.

---

## Part 1: Workflow Architecture

### Q1: What are the automated decision points in your workflow?

There are **three decision points** in the entire pipeline:

1. **Input routing** (`input_router` node) — The only LangGraph conditional edge. Checks which input field is populated: `audio_path` → voice transcription, `document_path` → document parsing, otherwise → text passthrough. Priority: audio > document > text.

2. **Translation decision** (`language_detect` node, internal if/else) — LLM detects the input language. If English, text passes through with zero overhead. If non-English, the text is chunked and translated to English, with technical terms automatically preserved in a `preserved_terms` list.

3. **Question generation gate** (`question_generate` node, internal if/else) — Only triggers LLM call if there are Error or Warning severity issues. If the requirements are clean (no errors/warnings), this step returns an empty list without calling the LLM, saving time and cost.

---

### Q2: Why LangGraph instead of simple asyncio chaining?

LangGraph provides five capabilities we would otherwise have to build from scratch:

| Capability | LangGraph | Manual implementation |
|-----------|-----------|----------------------|
| **Parallel fan-out/fan-in** | `add_edge(START, node)` for 3 quality checks | Manual `asyncio.gather` + state merge logic |
| **State management** | Automatic dict merge across nodes, reducer support (`operator.add`) | Manual state passing and conflict resolution |
| **Subgraph nesting** | Each Agent is an independently compiled subgraph | Flat function chain with no encapsulation |
| **Streaming** | `graph.astream()` yields per-node progress | Manual event emitter implementation |
| **Checkpointing** | `MemorySaver` for state snapshots | Custom serialization logic |

Estimated savings: ~500 lines of infrastructure code we did not have to write.

---

### Q3: Which workflow steps run in parallel and why?

**Parallel point 1 — Quality checks** (Quality Agent subgraph):

```
START ──┬── ambiguity_check   ──┐
        ├── conflict_check    ──┼── quality_merge
        └── completeness_check──┘
```

These three checks read the same input (`requirements` list), write to different state keys (`ambiguity_issues`, `conflict_issues`, `completeness_issues`), and have no data dependency on each other. LangGraph runs them via `asyncio.gather` — true I/O concurrency. This reduces quality check time from ~15s (serial) to ~5s (parallel).

**Parallel point 2 — Translation output** (`translate_output` node, internal):

- 2 languages (zh, ms) translated concurrently
- Within each language: 3 structured data translations + 1 document translation = 4 concurrent LLM calls
- Total: 8 concurrent LLM calls via `asyncio.gather`

---

### Q4: How does the workflow handle node failures?

**Layer 1 — JSON parsing (7-strategy fallback):**

| Strategy | What it fixes |
|----------|--------------|
| 1. Direct parse | Clean JSON output |
| 2. Strip markdown code blocks | LLM wrapped JSON in ` ```json ``` ` |
| 3. Extract `{...}` substring | Extra text before/after JSON |
| 4. Fix unquoted keys | `{title: "x"}` → `{"title": "x"}` |
| 5. Clean comments & trailing commas | LLM added `// comment` or trailing `,` |
| 6. Fix interior quotes (state machine) | Unescaped `"` inside Chinese text breaking JSON |
| 7. Repair truncated JSON | Context window overflow producing incomplete `{...` |

**Layer 2 — Automatic retry:**
`invoke_json()` retries up to 3 times on parse failure. Same prompt, same LLM — relies on non-determinism to get valid output on retry.

**Layer 3 — Translation fallback:**
If translation to Chinese or Malay fails entirely, `translate_output` catches the exception and falls back to the English version. The system degrades gracefully — users see English instead of nothing.

**No fake data:** The system never fabricates fallback data. If all retries fail, it raises an error rather than returning incorrect results.

---

### Q5: What are the input/output boundaries of this workflow?

**Input** (one of three, mutually exclusive):
- Raw text (any language)
- Document file (PDF, DOCX, PPTX, TXT, Markdown)
- Audio file (WAV, MP3, M4A, WebM, OGG, FLAC)

**Output** (fixed schema, always all of these):
- `requirements[]` — Structured list with req_id, title, description, priority, acceptance_criteria, type, category
- `quality_report` — Issue counts, quality score (0.0–1.0), issues grouped by requirement and by type
- `supplementary_questions[]` — Clarification questions for error/warning issues
- `requirements_document` — Full SRS Markdown document
- `translations{en, zh, ms}` — Pre-computed translations of all structured data and document
- `original_transcript` — Original-language text before translation

---

### Q6: Can this workflow be generalized to other domains?

Yes. The graph topology is domain-agnostic. Only the **prompt templates** (`src/prompts/*.txt`) are specific to software requirements analysis. Examples:

| Domain | Swap prompts for | Graph stays the same |
|--------|-----------------|---------------------|
| Contract review | Split clauses → Identify risks → Check compliance | Same 4-stage pipeline |
| Medical records | Extract symptoms → Classify urgency → Check completeness | Same parallel quality checks |
| Legal requirements | Split regulations → Structure obligations → Conflict check | Same fan-out/fan-in |

The preprocessing stage (voice/document/language) and output stage (document generation/translation/export) are fully reusable.

---

## Part 2: LangGraph Specifics

### Q7: How does state flow between nodes?

All 14 nodes read from and write to a single **shared `RequirementsState` TypedDict** (20+ fields). Each node:
- Reads only the fields it needs (e.g., `ambiguity_check` reads `requirements`)
- Returns a dict with only the fields it produces (e.g., `{"ambiguity_issues": [...]}`)
- LangGraph **automatically merges** the returned dict into the shared state

For parallel nodes writing to the **same key**, a reducer is required. We use `Annotated[list[dict], operator.add]` on `thinking_log` to concatenate lists from multiple nodes instead of overwriting. The three quality check nodes write to **different keys**, so no reducer is needed.

---

### Q8: What is the role of subgraph nesting?

The supervisor graph contains 4 compiled subgraphs:

```python
preprocessing = build_preprocessing_graph().compile()  # Has conditional routing
quality = build_quality_graph().compile()              # Has parallel fan-out/fan-in

supervisor.add_node("preprocessing", preprocessing)    # Treated as a single node
supervisor.add_node("quality", quality)                # Internally parallel
```

Benefits:
- **Encapsulation** — Each Agent's internal topology is hidden from the supervisor
- **Independent testing** — Each subgraph can be compiled and tested in isolation
- **Extensibility** — Adding a new check (e.g., feasibility_check) only modifies the quality subgraph, not the supervisor

---

### Q9: Is the parallelism real concurrency or just logical?

**Real async I/O concurrency.** LangGraph resolves the graph topology, identifies nodes with no unmet dependencies, and dispatches them via `asyncio.gather`. Since our nodes are `async def` functions making HTTP calls to LLM APIs, the three quality check requests are **simultaneously in flight**.

However: if using a local Ollama instance with a single GPU, the LLM server processes requests **serially** (one model inference at a time). So the requests are sent concurrently, but the server-side processing is sequential. With cloud APIs (OpenAI/Anthropic), it is true end-to-end parallelism.

---

## Part 3: Technical Trade-offs

### Q10: How do you ensure LLM output structure consistency across 3 providers?

**Three-layer defense:**

1. **Prompt engineering** — Every prompt ends with an explicit JSON schema description and `Return ONLY valid JSON`
2. **Ollama JSON mode** — `format="json"` parameter forces valid JSON at the token sampling level (only for Ollama)
3. **7-layer JSON repair + 3x retry** — Catches and fixes common LLM formatting errors

We deliberately avoided provider-specific features (OpenAI Structured Output, Anthropic Tool Use) to maintain **cross-provider compatibility**. This is a lowest-common-denominator approach — less robust than native JSON mode, but works identically across all three providers.

---

### Q11: What is the cost and latency of processing one document?

**With Ollama (local, free):**
- ~20 LLM calls for a 10-15 requirement Chinese document
- Processing time: **2-3 minutes**
- Cost: **$0**

**With OpenAI GPT-4o:**
- Same ~20 LLM calls
- ~20K input tokens + ~20K output tokens total
- Processing time: **40-60 seconds** (benefits from cloud-side parallelism)
- Cost: **~$0.25 per document** ($2.5/M input + $10/M output)

This is why we support Ollama — for high-frequency usage, cloud API costs accumulate.

---

### Q12: Why is session storage in-memory? What happens on restart?

**Current state:** Pure Python dict in `session_store.py`. All data lost on server restart.

**Why:** PRD NFR-11 explicitly states "current version uses in-memory storage, data does not persist to disk." This was a deliberate scope decision for the demo phase — adding database persistence (SQLite/PostgreSQL) would require schema design, migration logic, and connection pooling, which was deprioritized in favor of completing the core AI pipeline.

**Mitigation:** In practice, analysis results are consumed immediately (viewed in UI, exported as Word/PDF). Long-term persistence is a production-readiness concern, not a demo blocker.

---

### Q13: The quality score formula — is it fair?

Formula: `score = 1.0 - (errors × 0.15 + warnings × 0.05 + info × 0.01) / total_reqs`

**Known bias:** Dividing by `total_reqs` means large documents are scored leniently (100 reqs with 7 errors → 98.9%) while small documents are scored harshly (1 req with 7 errors → clamped to 0%).

**Design rationale:** The formula measures **issue density** (issues per requirement), not absolute issue count. A document with 7 issues out of 100 requirements genuinely has better overall quality than one with 7 issues out of 1 requirement.

**Acknowledged limitation:** The formula lacks a floor on the denominator and has no non-linear scaling. A better formula would use `max(total_reqs, 10)` as denominator to prevent extreme scores on small documents. The current formula was accepted by the client in PRD v1.2 (FR-2.3.4).

---

### Q14: What if the user inputs non-requirement content (e.g., a love letter)?

**No input validation exists.** The system will process any text — a love letter would be split into "requirements" and structured with REQ-IDs. The quality checks would likely flag numerous issues, resulting in a low score, but the system would not reject the input.

This is a known gap. A content classification node (between `language_detect` and `req_splitter`) could detect non-requirement content and return an early warning instead of processing garbage.

---

### Q15: Why is this a workflow and not an autonomous agent?

This is intentional. The task is **deterministic and well-structured** — every requirements document needs the same processing steps in the same order. An autonomous agent that dynamically plans its next action would add complexity without benefit:

| Aspect | Our workflow | Autonomous agent |
|--------|-------------|-----------------|
| Predictability | Same input → same output | Non-deterministic execution path |
| Debuggability | Fixed topology, easy to trace | Dynamic planning, hard to reproduce |
| Latency | Optimal — no planning overhead | Extra LLM calls for routing decisions |
| Correctness | Every step always runs | Agent might skip important checks |

The workflow approach is the right fit for a **structured, repeatable analysis task**. Autonomous agents are better suited for open-ended tasks like "research this topic and write a report."
