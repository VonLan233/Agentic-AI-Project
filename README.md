# Multilingual Software Requirements Analysis AI Agent

An AI-powered agent built with **LangGraph** that automatically analyzes, structures, quality-checks, and translates software requirements across Chinese, English, and Malay.

> Input requirements in any language and format. Get a structured SRS document, quality report, and actionable improvement suggestions — in minutes, not hours.

---

## Highlights

- **Multi-input**: text, document upload (PDF/DOCX/PPTX/TXT/MD), voice recording
- **Multilingual**: Chinese (Simplified), English, Malay — auto-detected, zero config
- **13-node AI pipeline**: splitting, structuring, classification, parallel quality checks
- **Real-time progress**: WebSocket streaming shows each pipeline node as it runs
- **Quality scoring**: deterministic formula with error/warning/info severity levels
- **Export**: Word, PDF, Markdown — in any supported language
- **Online editing**: add, edit, delete, reorder requirements after analysis
- **Switchable LLMs**: OpenAI GPT-4o, Anthropic Claude, Ollama (fully offline)

---

## Architecture

```mermaid
flowchart TD
    Input["User Input\n(Audio / Document / Text)"]

    Input --> Router{"Autonomous\nRouting"}

    Router -->|Audio| STT["Speech-to-Text\n(Whisper)"]
    Router -->|Document| Parse["Document Parsing\n(PDF / DOCX / PPTX)"]
    Router -->|Text| Pass["Text\nPass-through"]

    STT --> Lang
    Parse --> Lang
    Pass --> Lang

    Lang["Language Detection\n& Terminology Preservation"]
    Lang --> Split["Requirement Splitting"]
    Split --> Structure["Structuring\n& Classification"]

    Structure --> QA1["Ambiguity\nDetection"] & QA2["Conflict\nDetection"] & QA3["Completeness\nCheck"]

    QA1 --> Merge["Quality Merge\n& Scoring"]
    QA2 --> Merge
    QA3 --> Merge

    Merge --> Questions["Question\nGeneration"]
    Questions --> Report["SRS Document\nGeneration"]
    Report --> Translate["Multi-language\nTranslation"]

    style Router fill:#f59e0b,color:#000
    style QA1 fill:#3b82f6,color:#fff
    style QA2 fill:#3b82f6,color:#fff
    style QA3 fill:#3b82f6,color:#fff
    style Merge fill:#10b981,color:#fff
    style Input fill:#6366f1,color:#fff
    style Translate fill:#6366f1,color:#fff
```

The pipeline is organized as a **supervisor graph** with 4 agent subgraphs:

| Agent | Nodes | Responsibility |
|-------|-------|----------------|
| **Preprocessing** | `input_router`, `voice_transcribe`, `document_parse`, `language_detect` | Route input, transcribe audio, parse documents, detect & translate language |
| **Structuring** | `req_splitter`, `req_structurer`, `req_classifier` | Split bulk text into atomic requirements, add structure (ID, title, acceptance criteria), classify (functional/non-functional + 13 categories) |
| **Quality** | `ambiguity_check`, `conflict_check`, `completeness_check`, `quality_merge`, `question_generate` | Parallel quality analysis, score computation, clarification question generation |
| **Output** | `doc_generate`, `translate_output` | SRS document generation, pre-compute translations for en/zh/ms |

---

## Tech Stack

### Backend

| Component | Technology |
|-----------|-----------|
| AI Orchestration | [LangGraph](https://github.com/langchain-ai/langgraph) (stateful DAG with parallel fan-out) |
| LLM Providers | OpenAI GPT-4o / Anthropic Claude / Ollama (Qwen, etc.) |
| API | [FastAPI](https://fastapi.tiangolo.com/) — REST + WebSocket |
| Voice | OpenAI Whisper API + [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (local fallback) |
| Document Parsing | PyMuPDF (PDF), python-docx (DOCX), python-pptx (PPTX) |
| Export | python-docx (Word), fpdf2 (PDF) |
| Vector Store | ChromaDB (optional RAG knowledge base) |
| Language | Python 3.11+ |

### Frontend

| Component | Technology |
|-----------|-----------|
| Framework | [React 19](https://react.dev/) + [Vite 8](https://vite.dev/) |
| UI | Custom CSS + [Lucide React](https://lucide.dev/) icons |
| Markdown | react-markdown + remark-gfm |
| Animations | [Framer Motion](https://motion.dev/) |
| i18n | Custom context (EN / ZH / MS) |
| Theming | CSS variables (light / dark) |

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- An API key for OpenAI or Anthropic (or a running Ollama instance for offline mode)

### macOS / Linux

```bash
# Backend
cd requirements-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env
# Edit .env — set your API key and LLM_PROVIDER

uvicorn src.api.main:app --reload --port 8000
# API docs: http://localhost:8000/docs

# Frontend (new terminal)
cd web
npm install
npm run dev
# Open http://localhost:5173
```

### Windows

```cmd
:: Backend
cd requirements-agent
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"

copy .env.example .env
:: Edit .env — set your API key and LLM_PROVIDER

uvicorn src.api.main:app --reload --port 8000
:: API docs: http://localhost:8000/docs

:: Frontend (new terminal)
cd web
npm install
npm run dev
:: Open http://localhost:5173
```

#### Windows + Ollama (remote GPU server)

If running Ollama on a remote Windows GPU server (e.g., via Tailscale):

```cmd
:: On the remote GPU server — set Ollama to listen on all interfaces
setx OLLAMA_HOST 0.0.0.0
:: Restart Ollama (or double-click the Ollama desktop app)
ollama serve

:: On your local machine — configure .env to point to the remote server
:: .env
:: LLM_PROVIDER=ollama
:: OLLAMA_BASE_URL=http://<remote-ip>:11434
:: OLLAMA_MODEL=qwen3.5:9b
```

> **Note:** If using SSH to start Ollama on the remote server, keep the SSH session open — closing it will terminate the `ollama serve` process. Alternatively, start Ollama via the desktop app (system tray icon) which persists across SSH sessions.

### Docker (alternative)

```bash
docker-compose up -d
# Frontend: http://localhost:80
# Backend:  http://localhost:8000
```

---

## Configuration

All configuration is via `.env`. Copy `.env.example` to get started.

### LLM Provider

```bash
LLM_PROVIDER=openai          # "openai", "anthropic", or "ollama"
```

| Provider | Model | When to use |
|----------|-------|-------------|
| `openai` | GPT-4o | Recommended — best quality |
| `anthropic` | Claude Sonnet | Alternative cloud provider |
| `ollama` | Qwen 3.5, etc. | Fully offline / private deployment |

### Ollama (offline mode)

```bash
# Start Ollama locally or tunnel to a remote server
ssh -L 11434:localhost:11434 your-server -N

# .env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3.5
EMBEDDING_PROVIDER=ollama
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
```

### Embedding Provider

```bash
EMBEDDING_PROVIDER=openai     # "openai" (default) or "ollama"
```

> Switching embedding models requires re-ingesting: `rm -rf data/chroma_requirements && python -m src.rag.ingest`

### LangSmith Tracing (optional)

```bash
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls-...
LANGCHAIN_PROJECT=requirements-agent
```

---

## API Reference

### Analysis

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/analyze/text` | Analyze text requirements |
| `POST` | `/api/v1/analyze/document` | Upload and analyze a document |
| `POST` | `/api/v1/analyze/audio` | Upload and analyze audio |
| `POST` | `/api/v1/analyze/documents` | Batch document upload |

### WebSocket (real-time streaming)

| Path | Description |
|------|-------------|
| `/api/v1/ws/analyze` | Text analysis with node-by-node progress |
| `/api/v1/ws/analyze/document` | Document analysis stream |
| `/api/v1/ws/analyze/audio` | Audio analysis stream |

Progress message format:
```json
{
  "type": "progress",
  "node": "req_structurer",
  "status": "running",
  "detail": "Structuring 12 requirements..."
}
```

### Session Management

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/sessions/{id}` | Retrieve full session |
| `PUT` | `/api/v1/sessions/{id}/requirements/{req_id}` | Edit a requirement |
| `POST` | `/api/v1/sessions/{id}/requirements` | Add a requirement |
| `DELETE` | `/api/v1/sessions/{id}/requirements/{req_id}` | Delete a requirement |
| `PUT` | `/api/v1/sessions/{id}/requirements/reorder` | Reorder requirements |
| `PUT` | `/api/v1/sessions/{id}/questions/{req_id}/{idx}` | Mark question resolved |
| `POST` | `/api/v1/sessions/{id}/requirements/{req_id}/comments` | Add a comment |

### Export

```
POST /api/v1/sessions/{id}/export
```

| Parameter | Values | Description |
|-----------|--------|-------------|
| `format` | `word`, `pdf`, `markdown` | Export format |
| `report_type` | `full`, `summary` | Full SRS or executive summary |
| `language` | `en`, `zh`, `ms`, `auto` | Output language |

### Translation

```
POST /api/v1/sessions/{id}/translate
```
Returns pre-computed translations — frontend switches languages with zero API latency.

### Health

```
GET /health
```

### Example

```bash
curl -X POST http://localhost:8000/api/v1/analyze/text \
  -H "Content-Type: application/json" \
  -d '{"text": "系统需要支持用户注册和登录功能，使用JWT认证。管理员可以管理所有用户的权限。系统应能快速响应。"}'
```

---

## Project Structure

```
requirements-agent/
├── src/
│   ├── api/                    # FastAPI application
│   │   ├── main.py             # App entry, CORS, WebSocket endpoints
│   │   ├── routes.py           # Analysis endpoints
│   │   ├── edit_routes.py      # CRUD for requirements
│   │   ├── export_routes.py    # Word/PDF/Markdown export
│   │   ├── translate_routes.py # Translation endpoint
│   │   ├── session_store.py    # In-memory session persistence
│   │   └── schemas.py          # Pydantic request/response models
│   ├── agents/                 # LangGraph agent subgraphs
│   │   ├── preprocessing.py    # Input routing + transcription + parsing + language
│   │   ├── structuring.py      # Splitting + structuring + classification
│   │   ├── quality.py          # Parallel quality checks + merge + questions
│   │   └── output.py           # Document generation + translation
│   ├── nodes/                  # Individual pipeline nodes (13)
│   │   ├── input_router.py
│   │   ├── voice_transcribe.py
│   │   ├── document_parse.py
│   │   ├── language_detect.py
│   │   ├── req_splitter.py
│   │   ├── req_structurer.py
│   │   ├── req_classifier.py
│   │   ├── ambiguity_check.py
│   │   ├── conflict_check.py
│   │   ├── completeness_check.py
│   │   ├── quality_merge.py
│   │   ├── question_generate.py
│   │   ├── doc_generate.py
│   │   └── translate_output.py
│   ├── prompts/                # LLM prompt templates (text files)
│   ├── export/                 # Word & PDF export engines
│   ├── rag/                    # ChromaDB RAG knowledge base (optional)
│   ├── graph.py                # Main LangGraph supervisor graph
│   ├── state.py                # TypedDict state schema
│   ├── config.py               # LLM provider configuration
│   └── json_utils.py           # 7-layer JSON extraction & repair
├── web/                        # React frontend
│   ├── src/
│   │   ├── App.jsx             # Main application
│   │   ├── api.js              # Backend API client
│   │   ├── i18n.jsx            # Internationalization (EN/ZH/MS)
│   │   ├── styles.css          # Global styles + theming
│   │   └── components/
│   │       ├── ResultsView.jsx           # Tabbed results display
│   │       ├── ExportDialog.jsx          # Export format/language picker
│   │       ├── AudioRecorder.jsx         # Browser mic recording
│   │       ├── RequirementEditor.jsx     # Add/edit requirements
│   │       ├── EditableRequirementCard.jsx # Inline editing cards
│   │       ├── ProgressSteps.jsx         # Pipeline progress visualization
│   │       └── ScoreRing.jsx             # Quality score ring chart
│   ├── Dockerfile              # Nginx-based production build
│   └── nginx.conf
├── tests/
│   ├── test_mock_e2e.py        # Full pipeline mock tests (no API keys)
│   ├── test_nodes.py           # Unit tests for individual nodes
│   ├── test_graph.py           # Graph compilation & integration tests
│   ├── test_data/              # Sample input files
│   └── MANUAL_TEST_GUIDE.md
├── docs/
│   └── agent-flowchart.mmd     # Mermaid architecture diagram
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
└── .env.example
```

---

## Quality Scoring

The quality score is computed deterministically after all three checks complete:

```
score = 1.0 - (errors × 0.15 + warnings × 0.05 + info × 0.01) / total_requirements
```

| Severity | Weight | Meaning |
|----------|--------|---------|
| **Error** | 0.15 | Must fix — contradictions, critical gaps |
| **Warning** | 0.05 | Should fix — vague terms, missing details |
| **Info** | 0.01 | Nice to fix — suggestions for improvement |

Score is clamped to [0, 1]. Issues are grouped by requirement and by type for easy navigation.

---

## Multilingual Support

| Language | Code | Input | Output | UI |
|----------|------|-------|--------|----|
| English | `en` | Yes | Yes | Yes |
| Chinese (Simplified) | `zh` | Yes | Yes | Yes |
| Bahasa Melayu | `ms` | Yes | Yes | Yes |

**How it works:**
1. **Input**: Auto-detect language, translate non-English to English (preserving technical terms)
2. **Processing**: All analysis runs in English for consistency
3. **Output**: Pre-compute translations to all 3 languages at pipeline end
4. **Frontend**: Switch languages instantly from cache — no additional API calls

---

## Testing

```bash
# Unit + mock E2E tests (no API keys needed)
pytest tests/ -k "not integration" -v

# Integration tests (requires API keys in .env)
pytest tests/ -m integration
```

Test coverage:
- **Mock E2E** (`test_mock_e2e.py`): Full 13-node pipeline with FakeLLM, validates state passing and parallel execution
- **Unit** (`test_nodes.py`): Input routing, quality merge, score computation, edge cases
- **Graph** (`test_graph.py`): Graph compilation and structural validation

Sample test data is included in `tests/test_data/` (English, Chinese, mixed-language requirements + PPTX).

---

## Screenshots

The frontend provides:
- **Chat-style interface** with text input, document upload, and voice recording
- **Real-time progress** showing each pipeline node as it executes
- **Tabbed results**: Summary, Requirements, Issues, Questions, SRS Document, Transcript, Thinking
- **Inline editing** of requirements with drag-to-reorder
- **Export dialog** with format, report type, and language selection
- **Dark/light theme** toggle
- **Language switcher** (EN/ZH/MS) for the entire UI

---

## License

This project was developed for Xiamen University Malaysia (XMUM) Agentic AI course.
