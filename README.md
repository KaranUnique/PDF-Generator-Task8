# PDF report generator

FlyRank Internship · Backend Track · W4 · A8

Query some data with SQL, render it into a real PDF report, and serve the file
by link from a plain FastAPI endpoint — no background jobs required.

**Dataset:** Option A — the little shop. `report.db` has one `orders` table
(`id, customer, product, amount, created_at`), seeded with ~200 random orders.

## How to run

```bash
# 1. install
pip install -r requirements.txt
playwright install chromium

# 2. seed the database (safe to run more than once — it wipes and refills)
python seed.py

# 3. start the API
uvicorn app:app --reload
```

The API runs at `http://localhost:8000`.

## Endpoints

| Method | Path                  | What it does                                              |
|--------|-----------------------|-------------------------------------------------------------|
| GET    | `/health`              | `{"status": "ok"}`                                         |
| POST   | `/reports`             | Runs query → render → store, returns `201` + `id` + file link (or `200` + the existing report if one was already made today — see idempotency below) |
| GET    | `/reports/{id}`        | The report's metadata, `404` if unknown                    |
| GET    | `/reports/{id}/file`   | Streams the PDF from disk                                   |

## The aggregation SQL (Stage 2)

```sql
-- total orders
SELECT COUNT(*) AS n FROM orders;

-- total revenue
SELECT SUM(amount) AS revenue FROM orders;

-- top 5 products by revenue
SELECT product, SUM(amount) AS revenue
FROM orders
GROUP BY product
ORDER BY revenue DESC
LIMIT 5;

-- orders per day, last 7 days
SELECT date(created_at) AS day, COUNT(*) AS count
FROM orders
WHERE date(created_at) >= date('now', '-7 days')
GROUP BY day
ORDER BY day;
```

## POST → download proof

```
$ curl -i -X POST http://localhost:8000/reports
HTTP/1.1 201 Created
content-type: application/json

{"id":1,"file":"/reports/1/file"}

$ curl -o my-report.pdf http://localhost:8000/reports/1/file
$ file my-report.pdf
my-report.pdf: PDF document, version 1.4, 6 page(s)
```

(Verified live: `POST /reports` returned `201` in 0.67s with `{"id":1,"file":"/reports/1/file"}`,
and the downloaded file was a real 6-page PDF.)

## Stage 4 sentence — when would this move out of the request?

The first `POST /reports` takes under a second here because the dataset is
tiny (200 rows, 6 pages). The moment the query gets expensive or the report
grows to thousands of rows — or more than one user hits the endpoint at the
same time — I'd move generation into a background job (the A7 pattern):
`POST /reports` would return `202` + an id immediately, a worker would do
query → render → save as separate steps, and the client would poll
`GET /reports/{id}` for a `pending` → `done` status instead of waiting on
the open connection.

## Stage 5 — idempotency

**What the check protects against:** a user double-clicking "Generate
report" (or a flaky client retrying a slow request) firing the pipeline
twice for the same day, which would waste a browser render, write a
duplicate file to disk, and leave two rows pointing at (functionally) the
same report. `POST /reports` looks for a report already created today
before doing any work, and returns that existing `id`/link with `200`
instead of generating again. Passing `{"force": true}` skips the check and
always makes a fresh one.

**Real-world example:** the workshop's own rule — never email a customer
twice — is this same idea with money attached. If "generate report" were
"charge this invoice" or "send this shipment confirmation," a missing
idempotency check turns one click into a duplicate charge or a customer
getting two emails, and that's a support ticket (or a refund) instead of a
mildly wasteful PDF.

**Proof — two rapid POSTs, same id, one new file:**

```
$ curl -s -X POST http://localhost:8000/reports
{"id":1,"file":"/reports/1/file"}
$ curl -s -X POST http://localhost:8000/reports
{"id":1,"file":"/reports/1/file"}
$ curl -s -X POST http://localhost:8000/reports -d '{"force": true}'
{"id":2,"file":"/reports/2/file"}
$ ls reports/
1.pdf  2.pdf
```

Both rapid POSTs returned `id: 1` and only `1.pdf` was created by them;
`force: true` produced a genuinely new `id: 2` / `2.pdf`. (This is the
actual output of a live run, not a mock-up.)

## Report screenshot (page 1)

![Report page 1](report-page1.png)

## Notes

- `reports/` and `report.db` are gitignored — they're generated artifacts,
  not source. `seed.py` is the recipe that recreates the data.
- The PDF is built as a normal HTML page (`render.py`) and printed by
  headless Chromium via Playwright — never drawn by hand.
- The page-break trap (a table row sliced across two pages) is fixed with
  `tr { break-inside: avoid; }` plus `<thead>` so the header repeats on
  every page — visible on pages 2+ of the generated PDF.
# PDF-Generator-Task8
