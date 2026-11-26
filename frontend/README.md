# NephroAI frontend

Responsive React, TypeScript, and Vite workspace for CKD research support. Dashboard analytics, activity records, report entries, and knowledge-base metrics are clearly labeled demonstration content; they are not patient statistics or live backend data.

## Run locally

```sh
npm install
Copy-Item .env.example .env.local
npm run dev
```

Set `VITE_API_BASE_URL` in `.env.local` to the FastAPI origin. The default is `http://127.0.0.1:8000`. Do not put secrets in Vite environment variables; values prefixed with `VITE_` are public in the browser bundle.

## Backend integration currently available

The frontend calls only routes verified in `backend/app/main.py` and `backend/app/api/routes/`:

- `GET /health`
- `POST /api/v1/agent/chat` with `{ "question": "..." }`. The UI displays returned answer text and source/chunk references when provided.
- `POST /api/v1/prediction/predict` with the backend's CKD feature fields. The UI displays the returned prediction, probabilities, and disclaimer.
- `GET /api/v1/knowledge-base/documents`
- `GET /api/v1/knowledge-base/documents/{document_name}` with optional `offset` and `limit` pagination.
- `GET /api/v1/knowledge-base/search?q=...&top_k=...` using the existing hybrid retriever.
- `GET /api/v1/knowledge-base/stats`

The Knowledge Base page reads real document/chunk metadata from ChromaDB and displays retrieved evidence from the backend search route. Prediction history and research reports still have no corresponding backend routes and remain clearly labeled local sample content.

## Checks

```sh
npm run build
npm run lint
```

Prediction outputs and assistant responses are research support only, not medical advice or a diagnosis. Do not enter identifiable patient information.
