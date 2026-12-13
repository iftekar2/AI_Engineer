# Support Ticket Triage API

A FastAPI service powered by Claude (`claude-haiku-5-5`) that classifies incoming customer support tickets by **category** and **urgency** and generates a **draft reply** using structured Pydantic outputs.

## Project Structure

- `main.py` — FastAPI application exposing `/health`, `/triage`, and `/triage/stream`
- `customer_service_project.py` — Pydantic models (`Ticket`, `Triage`), Anthropic structured parsing, streaming generator, and retry/error handling
- `tickets.json` — 20-ticket evaluation dataset covering standard cases and edge cases (very short, angry, non-English, multi-issue, nonsense, and prompt injection)
- `evaluate.py` — Evaluation script that sends all 20 tickets through `POST /triage` and scores category, urgency, and exact matches

---

## Setup & Usage

1. **Install dependencies:**
   ```bash
   pip install fastapi uvicorn anthropic pydantic python-dotenv httpx
   ```

2. **Configure environment variables:**
   Create a `.env` file in the project root:
   ```env
   ANTHROPIC_API_KEY=your_api_key_here
   ```

3. **Run the API server:**
   ```bash
   uvicorn main:app --reload
   ```

4. **Run the 20-ticket evaluation:**
   ```bash
   python evaluate.py
   ```

---

## Endpoints & Example Request / Response

### `GET /health`
Health check endpoint returning `{"status": "ok"}`.

### `POST /triage`
Validates the incoming ticket (`1–5000` non-whitespace characters) and returns a validated `Triage` JSON payload:
- `category`: `"billing" | "technical" | "subscription" | "feedback" | "other"`
- `urgency`: `"low" | "medium" | "high"`
- `draft_reply`: Suggested customer response

#### Example Request
```bash
curl -X POST http://127.0.0.1:8000/triage \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hi, I was charged twice for my subscription this month and nobody has replied to my email."
  }'
```

#### Example Response (`200 OK`)
```json
{
  "category": "billing",
  "urgency": "high",
  "draft_reply": "Hi there, I sincerely apologize for the duplicate charge and the delay in getting back to you. I am escalating your account right now to verify the duplicate transaction and issue an immediate refund. Please reply with the last 4 digits of the card billed or your account email so we can resolve this within the hour."
}
```

#### Error Responses
- **`422 Unprocessable Entity`** — Empty, whitespace-only, or `>5000`-character ticket text.
- **`502 Bad Gateway`** — Returned when classification/parsing fails after 2 attempts:
  ```json
  {
    "error": "Sorry, we couldn't process this ticket automatically. A human agent will review it."
  }
  ```

---

## The Streaming Trade-Off (`/triage` vs. `/triage/stream`)

The service exposes both a synchronous JSON endpoint (`POST /triage`) and a streaming endpoint (`POST /triage/stream`). Choosing between them involves three main trade-offs:

1. **Perceived Latency vs. Atomic Validation**
   - `/triage/stream` lowers **time-to-first-token (TTFT)** by yielding text chunks as soon as the model produces them, which feels noticeably faster when rendering a long `draft_reply` live for a support agent.
   - `/triage` waits until generation finishes, but guarantees the client *only* ever receives a complete, schema-validated `Triage` JSON object.

2. **Mid-Stream Error & Retry Semantics**
   - In `/triage`, `client.messages.parse()` validates the Pydantic schema *before* FastAPI sends HTTP headers. If attempt 1 fails or gets truncated, the retry is invisible to the caller; if both attempts fail, the server cleanly returns HTTP `502`.
   - In `/triage/stream`, `StreamingResponse` commits HTTP `200 OK` headers as soon as the first chunk is flushed. `Triage.model_validate_json(full_text)` can only run *after* all tokens have already been streamed to the client—meaning you can no longer switch the status code to `502`, and mid-stream retries or errors (`[retrying...]`, `[error]`) corrupt the raw JSON stream unless the client implements a custom framing protocol (e.g., SSE events).

3. **Downstream Consumption**
   - Ticket-routing pipelines need discrete `category` and `urgency` values before acting, so streaming partial JSON adds client-side parsing complexity with little benefit. Non-streaming `/triage` is safer for backend automation, whereas `/triage/stream` is best reserved for human-facing UIs displaying the draft reply in real time.

---

## Prompt Evaluation Results

Evaluated across the 20 test cases in `tickets.json` via `evaluate.py`:

| Run | Prompt Change | Category | Urgency | Exact Match | Notes / Observations |
| --- | --- | --- | --- | --- | --- |
| **Baseline** | Original prompt (urgency tier definitions only) | `XX / 20` | `XX / 20` | `XX / 20` | _Add baseline misses from `python evaluate.py` here_ |
| **Iteration 1** | _Describe the single prompt change made_ | `XX / 20` | `XX / 20` | `XX / 20` | _Describe which misses improved and any remaining edge cases_ |
