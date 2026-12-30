# Case Desk

A demo of how a locally hosted LLM can help application engineers (AE) and repair engineers (RMA) work through customer cases faster.

Case Desk 是一套客戶服務工作台的展示版：由地端 LLM 協助 AE 與 RMA 工程師，更快看懂案件、找到過去的處理經驗。

> **All cases are simulated.** Customers, contacts, support tickets and repair records in this demo are fictional. Model names, part numbers and trouble codes are there to make the demo realistic; they do not describe real failures or the quality of any real product.
>
> **案件皆為模擬資料**：客戶、聯絡人、客服案件與維修紀錄皆為虛構。機種、料號與不良代碼只用來讓展示貼近實務，不代表任何真實產品的故障紀錄或品質。

## What you can see

- **AE: ticket review** — the LLM reads a ticket together with similar past tickets and repairs, and suggests where to start. A case overview card lays out what happened, why, and what was done.
- **RMA: open repairs** — likely positions to check, highlighted on a board drawing, plus a digest of how similar cases were repaired. When a model has no board drawing, the source record is shown next to the digest with the quoted passage marked.
- **RMA: finished repairs** — the repair record is replayed as a short animation.
- **Traceable AI text** — AI statements link back to the source tickets and repairs. Counts, rankings and part numbers are computed with SQL and rules, not by the model.
- English and Traditional Chinese UI.

## Requirements

- Docker with Compose v2
- An OpenAI-compatible LLM server that supports JSON-schema output, such as [vLLM](https://github.com/vllm-project/vllm)

AI text is generated live, so the LLM is needed for the AI features. Without one you can still browse and search tickets and repairs, see the board drawings, and open the few case overviews that ship with the demo data.

## Quick start

1. Download `case_desk_demo.sql.gz` from the [Releases](../../releases) page and put it in the `db/` folder.
2. Create a `.env` file next to `docker-compose.yml` with your LLM server:

   ```bash
   # A server on the same machine as Docker: use host.docker.internal instead of localhost
   LLM_API_BASE=http://host.docker.internal:8000/v1
   LLM_MODEL=<the model name your server reports at /v1/models>
   # only if your server requires a key
   # OPENAI_API_KEY=<key>
   ```

3. Start everything:

   ```bash
   docker compose up --build
   ```

4. Open http://localhost:8115. The page http://localhost:8115/#/health shows whether the database and the LLM are reachable.

The first start imports the demo data into PostgreSQL. To reset the data, run `docker compose down -v` and start again. To use another port, add `CASE_DESK_PORT=<port>` to `.env`.

After changing `.env`, run `docker compose up -d` again.

### Choosing a model

The prompts and the checks that validate each answer were tuned with Qwen models on vLLM. Other models may leave more statements out, because anything the checks cannot trace back to a source is dropped. AI-generated text can still be wrong; use the linked sources to verify it.

### Animations do not play

The paper plane and the repair replay follow the system setting for reduced motion. On Windows 11, turn on **Settings → Accessibility → Visual effects → Animation effects** and reload the page.

## Project layout

```
backend/    FastAPI API, also serves the built frontend
  prompts/  prompts sent to the LLM
  data/     board drawings
config/     case types, trouble codes, product shapes
frontend/   Vue 3 + Vite + three.js
db/         put the demo data dump here
```

## Running without Docker

You need PostgreSQL 17, Python 3.12 and Node.js 22.

```bash
# Import the demo data into a new, empty database
createdb -U <user> case_desk
gunzip -c db/case_desk_demo.sql.gz | psql -U <user> -d case_desk

# Build the frontend
cd frontend && npm ci && npm run build && cd ..

# Start the backend (serves the frontend too)
pip install -r requirements.txt
export PG_HOST=127.0.0.1 PG_DATABASE=case_desk PG_USERNAME=<user> PG_PASSWORD=<password>
export LLM_API_BASE=http://127.0.0.1:8000/v1 LLM_MODEL=<model>
uvicorn backend.main:app --host 0.0.0.0 --port 8115
```

## License

Copyright 2026 Avalue Technology

Licensed under the [Apache License 2.0](LICENSE).
