# CKD AI Agent Backend API

Inspected on 2026-11-21. This document describes the implementation currently registered by `app/main.py`; it does not propose or create endpoints.

## Application entry point

- **FastAPI application:** `app/main.py`, object `app`
- **Run from the `backend` directory:** `uvicorn app.main:app --reload`
- **OpenAPI metadata:** title `CKD AI Agent API`, version `1.0.0`
- **Configured CORS:** all origins, methods, and headers are allowed, with credentials enabled. This is permissive and should be reviewed before production deployment.

`main.py` registers `app.api.routes.prediction.router` and `app.api.routes.agent.router`, then defines the root and health routes directly. FastAPI's default interactive documentation routes are also enabled.

## Registered endpoints

| Method | Path | Purpose | Request | Success response |
|---|---|---|---|---|
| `GET` | `/` | Basic service-running message | None | `{"message": "CKD AI Agent API is running", "status": "success"}` |
| `GET` | `/health` | Basic health response | None | `{"status": "healthy", "service": "CKD AI Agent Backend"}` |
| `POST` | `/api/v1/agent/chat` | LangGraph CKD research assistant | `AgentRequest` JSON below | `AgentResponse` JSON below |
| `POST` | `/api/v1/prediction/predict` | CKD classification model | `CKDPredictionRequest` JSON below | `CKDPredictionResponse` JSON below |
| `GET` | `/openapi.json` | FastAPI-generated OpenAPI schema | None | OpenAPI JSON |
| `GET` | `/docs` | Swagger UI | None | Interactive API documentation |
| `GET` | `/redoc` | ReDoc UI | None | Interactive API documentation |

The three documentation paths are FastAPI defaults, not custom route handlers in this project. There are no registered `PUT`, `PATCH`, or `DELETE` API handlers.

## AI assistant

**Endpoint:** `POST /api/v1/agent/chat`  
**Route module:** `app/api/routes/agent.py`  
**Execution:** calls the compiled LangGraph workflow `ckd_agent` from `app/agent/graph.py`.

Request model:

```json
{
  "question": "What does the retrieved evidence say about CKD evaluation?",
  "patient_data": null
}
```

| Field | Type | Constraints / behavior |
|---|---|---|
| `question` | string | Required; minimum 2 and maximum 2,000 characters |
| `patient_data` | object or `null` | Optional, untyped dictionary; forwarded into the graph |

Response model (`AgentResponse`):

```json
{
  "question": "What does the retrieved evidence say about CKD evaluation?",
  "intent": "medical_info",
  "answer": "Generated response, evidence, and disclaimer...",
  "sources": [
    {
      "source": "KDIGO-2024-CKD-Guideline.pdf",
      "chunk_index": 12
    }
  ],
  "status": "completed"
}
```

`intent` may be a string or `null`. `sources` is a list of dictionaries. Each source is currently constructed with `source` and `chunk_index` by `app/agent/nodes.py`. The `answer` may include the model response, retrieved evidence, source-reference section, and medical disclaimer. If there are no retrieved documents, the graph can construct an incomplete answer, but the route does not return it as a normal success (see findings below).

The graph detects intent, optionally runs prediction when patient data is supplied, retrieves evidence, and generates a response. Retrieval is **internal**, not an HTTP API: `app/services/rag/vector_store.py` performs ChromaDB retrieval with BM25 and reranking; the graph also uses an Ollama `ChatOllama` model. The retrieval service and model are initialized during application imports.

## CKD prediction

**Endpoint:** `POST /api/v1/prediction/predict`  
**Route module:** `app/api/routes/prediction.py`  
**Model implementation:** `app/services/ml_service.py`, loading `models/best_ckd_model.joblib`.

All request fields are optional in the Pydantic schema. `age` is the only field with explicit numeric bounds. Numeric field types are floats; categorical values are strings and have no schema-level enumerated-value validation.

| Field | Type | Schema validation |
|---|---|---|
| `age` | number or `null` | `0 <= age <= 120` |
| `bp` | number or `null` | None beyond numeric type |
| `sg` | number or `null` | None beyond numeric type |
| `al` | number or `null` | None beyond numeric type |
| `su` | number or `null` | None beyond numeric type |
| `bgr` | number or `null` | None beyond numeric type |
| `bu` | number or `null` | None beyond numeric type |
| `sc` | number or `null` | None beyond numeric type |
| `sod` | number or `null` | None beyond numeric type |
| `pot` | number or `null` | None beyond numeric type |
| `hemo` | number or `null` | None beyond numeric type |
| `pcv` | number or `null` | None beyond numeric type |
| `wc` | number or `null` | None beyond numeric type |
| `rc` | number or `null` | None beyond numeric type |
| `rbc` | string or `null` | No enum validation |
| `pc` | string or `null` | No enum validation |
| `pcc` | string or `null` | No enum validation |
| `ba` | string or `null` | No enum validation |
| `htn` | string or `null` | No enum validation |
| `dm` | string or `null` | No enum validation |
| `cad` | string or `null` | No enum validation |
| `appet` | string or `null` | No enum validation |
| `pe` | string or `null` | No enum validation |
| `ane` | string or `null` | No enum validation |

The model service normalizes categorical strings to lowercase and passes all 24 model features to the loaded model. It returns:

```json
{
  "prediction": "ckd",
  "ckd_probability": 0.72,
  "notckd_probability": 0.28,
  "disclaimer": "This prediction is for research and screening support only. It is not a medical diagnosis. Consult a qualified healthcare professional for clinical interpretation."
}
```

The response schema requires `prediction` (string), `ckd_probability` (float), `notckd_probability` (float), and `disclaimer` (string). The implementation documents these scores as model classification scores, not calibrated clinical probabilities or diagnoses.

## Knowledge base, retrieval, history, and reports

- **Knowledge-base listing, detail, search, and statistics APIs:** see the implemented routes below.
- **Evidence retrieval:** the search route reuses `app.services.rag.vector_store.retrieval_service`; this is the same ChromaDB/BM25/reranking singleton used by the LangGraph workflow.
- **Prediction history API:** none.
- **Research report listing/generation/download API:** none.

No history or reports route modules are present under `app/api/routes/`.

### Knowledge-base endpoints

The router is `app/api/routes/knowledge.py`, registered at prefix `/api/v1/knowledge-base`. It reads the existing `ckd_medical_knowledge` Chroma collection and does not create another client or collection.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/knowledge-base/documents` | List indexed source names, per-source chunk counts, and metadata field names |
| `GET` | `/api/v1/knowledge-base/documents/{document_name}` | Return one source's metadata and chunks; supports `offset` (default `0`) and `limit` (default `20`, maximum `100`) |
| `GET` | `/api/v1/knowledge-base/search?q={query}&top_k={n}` | Search with existing hybrid retrieval and reranking; `q` is 2–2,000 characters, `top_k` defaults to `5` and is limited to `1–20` |
| `GET` | `/api/v1/knowledge-base/stats` | Return indexed document count, chunk count, and available metadata field names |

List response shape:

```json
{
  "documents": [
    {
      "name": "KDIGO-2024-CKD-Guideline.txt",
      "chunk_count": 1287,
      "metadata_fields": ["chunk_index", "source"]
    }
  ],
  "total": 1
}
```

Document details include the same summary fields plus `chunks`, `offset`, and `limit`. Each chunk contains `chunk_index`, `content`, and sanitized metadata. Results are ordered by chunk index. The endpoint returns `404` for an unknown source and `503` if collection access fails.

The search response contains `query`, `results`, and `total`. Each result contains `source`, `chunk_index`, `content`, `score` (number or `null`), and sanitized `metadata`.

`score` is the retrieval service's `final_score` when available; it is a ranking score, not a medical confidence value. Empty collections return empty document/search results and zero counts. Errors are logged server-side and return a non-path-revealing `503` detail. Metadata fields and values are filtered to avoid exposing local paths or keys that appear sensitive.

## Validation and error behavior

- Invalid JSON or Pydantic request values are rejected by FastAPI with HTTP `422` and a validation error response.
- The prediction handler catches model/service exceptions and raises HTTP `500` with a `detail` string prefixed `Prediction failed:`.
- The chat handler raises HTTP `500` if the graph result status is anything other than exactly `completed`; unexpected exceptions also become HTTP `500` with an `AI Agent error:` detail.
- HTTP errors generally follow FastAPI's `{"detail": ...}` response shape.

### Findings and implementation limitations

1. **Partial chat results are converted to HTTP 500.** The graph can return `incomplete`, `validation_failed`, `completed_with_warnings`, or `response_failed` statuses. The route accepts only `completed`, so no-evidence responses and responses with service warnings are rejected as HTTP 500 even when the graph prepared an explanatory answer and/or sources.
2. **The chat request always requires a question.** Although `patient_data` is optional and the graph can classify prediction intent, `AgentRequest.question` is required. Prediction-only requests must use `/api/v1/prediction/predict`; the chat endpoint can include patient data only alongside a question.
3. **Prediction request validation is permissive.** All feature values can be omitted; only `age` has range constraints; categorical strings are not constrained to known model categories. Missing or unsupported values may fail later in the ML service/model and surface as HTTP 500.
4. **Health route module is not mounted.** `app/api/routes/health.py` defines another `GET /health` handler, but `main.py` does not import/include that router. The live `/health` route is the one defined in `main.py`, with the `service` response field. The `health.py` handler's distinct `message` response is not active.
5. **No authentication or authorization dependency is attached to the handlers.** The source inspected contains no route-level authentication setup.
6. **CORS is broadly permissive.** The application allows all origins, methods, and headers and enables credentials. This should not be assumed suitable for a production deployment.
7. **Heavy services initialize during import.** The ML service loads its joblib model, while the retrieval service opens the Chroma collection and loads embedding and reranking models when modules are imported. Missing artifacts, model-loading failures, or unavailable dependencies can therefore prevent application startup; this inspection did not execute a live backend startup.
8. **No live history/report endpoints exist.** Frontend views for those features cannot load or persist real data through the current HTTP API.

No backend source code was modified while preparing this inspection.

## Frontend connection map

| Frontend page/feature | Current backend connection |
|---|---|
| Dashboard | No aggregate dashboard endpoint. Its charts, metrics, and activity table require future APIs; current values are frontend demo data. |
| AI Research Assistant | Connects to `POST /api/v1/agent/chat`. It can display `answer` and returned `sources`; citation details are `source` and `chunk_index`. |
| CKD Prediction | Connects to `POST /api/v1/prediction/predict`. Form fields map to the request schema; result uses `prediction`, both probability fields, and `disclaimer`. |
| Knowledge Base | Uses `/api/v1/knowledge-base/documents`, `/documents/{document_name}`, `/search`, and `/stats` for indexed source information, chunk details, hybrid evidence retrieval, and collection counts. |
| Prediction History | No history/list/detail endpoint. A prediction response is returned to its caller, but this backend does not persist or expose a prediction-history collection. |
| Research Reports | No report create/list/detail/download endpoint. The backend currently cannot supply report records or generated PDFs. |
| Settings | No profile, preference, or notification endpoints. Settings must remain client-side until a backend contract is implemented. |

The frontend's current Axios default base URL is `http://127.0.0.1:8000` and can be overridden with `VITE_API_BASE_URL`.
