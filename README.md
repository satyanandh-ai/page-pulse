# Page Pulse

A lightweight website auditing tool. Give it a URL, get back an instant vitals
readout: HTTP status, response time, and key on-page SEO signals — served by
a FastAPI backend and rendered in a fast, responsive vanilla JS frontend.

Built for the Digital Heroes Training Task (Role 03 – Software Development).

![Page Pulse home screen](screenshots/home.png)

## Features

- ✔ HTTP status
- ✔ Response time (ms)
- ✔ Page title
- ✔ Meta description
- ✔ H1 count
- ✔ Images missing `alt` text
- ✔ Approximate word count
- ✔ Page quality score — an **additional feature**, clearly separated from
  the required audit report (see [Page quality score](#page-quality-score-extra-feature))

![Page Pulse results screen](screenshots/results.png)

## Tech stack

**Backend:** FastAPI · httpx (async) · BeautifulSoup4 · lxml · Pydantic
**Frontend:** HTML · CSS · vanilla JavaScript
**Deployment:** Render (backend) · Vercel (frontend)

## Project structure

```
page-pulse/
│
├── backend/
│   ├── app.py            # FastAPI app, routes, CORS, exception handlers
│   ├── analyzer.py        # fetch + parse logic, domain-specific exceptions
│   ├── models.py           # Pydantic request/response schemas
│   ├── utils.py             # URL validation helpers
│   └── requirements.txt
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── screenshots/
├── README.md
├── LICENSE
└── .gitignore
```

## API

### `POST /analyze`

**Request**

```json
{ "url": "https://example.com" }
```

**Response — 200 OK**

```json
{
  "url": "https://example.com",
  "status": 200,
  "response_time_ms": 242,
  "title": "Example Domain",
  "meta_description": "Example website",
  "h1_count": 1,
  "missing_alt_images": 3,
  "word_count": 456,
  "analyzed_at": "2026-07-25T15:10:22Z"
}
```

### Error handling

Every failure returns a single, predictable shape: `{ "error": "<message>" }`.

| Scenario                          | Status | Body                                  |
|------------------------------------|:------:|----------------------------------------|
| Malformed or non-http(s) URL       |  400   | `{"error": "Invalid URL"}`             |
| Target took too long to respond    |  504   | `{"error": "Request timed out"}`       |
| Response isn't `text/html`         |  415   | `{"error": "Content is not HTML"}`     |
| DNS failure / connection refused   |  502   | `{"error": "Unable to connect"}`       |
| Anything unexpected                |  500   | `{"error": "Internal server error"}`   |

Backend logic, step by step:

1. Validate the URL (scheme + host).
2. Fetch the page with an async `httpx` client (10s timeout, follows redirects).
3. Measure response time in milliseconds.
4. Check the response's `Content-Type` is `text/html` before parsing anything.
5. Parse the HTML with BeautifulSoup + `lxml`.
6. Extract title, meta description, H1 count, images missing `alt`, and an
   approximate word count.
7. Return a single structured JSON payload.

Interactive API docs are available at `/docs` once the backend is running
(FastAPI's built-in Swagger UI).

## Page quality score (extra feature)

Not part of the required audit contract above — the `/analyze` response
never includes it. The frontend computes a simple 0–100 score client-side
from the data already returned, so the API stays clean and this stays
clearly labeled as a bonus in the UI:

| Check                          | Points |
|----------------------------------|:------:|
| Title present                    |   20   |
| Meta description present         |   20   |
| Exactly one H1                   |   20   |
| No images missing `alt`          |   20   |
| Healthy word count (≥ 200 words) |   20   |

## Running locally

**Backend**

```bash
cd backend
pip install -r requirements.txt
uvicorn app:app --reload
```

The API is now at `http://127.0.0.1:8000` (docs at `/docs`).

**Frontend**

Open `frontend/index.html` directly, or serve it:

```bash
cd frontend
python3 -m http.server 8080
```

By default the frontend calls `http://127.0.0.1:8000`. To point it at a
deployed backend, set `window.PAGE_PULSE_API_BASE_URL` before `script.js`
loads (e.g. add a small inline `<script>` tag in `index.html`), or edit the
`API_BASE_URL` constant at the top of `script.js`.

## Publishing to GitHub

```bash
cd page-pulse
git init
git add .
git commit -m "Page Pulse: FastAPI backend + vanilla JS frontend"
git branch -M main
git remote add origin https://github.com/<your-username>/page-pulse.git
git push -u origin main
```

## Deployment

**Backend — Render**

1. Push this repo to GitHub.
2. On Render: New → Web Service → connect the repo, root directory `backend`.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
5. Once deployed, note the public URL (e.g. `https://page-pulse-api.onrender.com`).

**Frontend — Vercel**

1. On Vercel: New Project → import the repo, root directory `frontend`.
2. Framework preset: "Other" (static site) — no build step needed.
3. Before deploying, update `API_BASE_URL` in `script.js` to your Render URL.
4. Deploy.


## Live URLs

Backend: https://page-pulse-eg9e.onrender.com

Frontend: https://page-pulse-tau-pink.vercel.app
## Screenshots

| Home | Results | Mobile |
|------|---------|--------|
| ![home](screenshots/home.png) | ![results](screenshots/results.png) | ![mobile](screenshots/mobile.png) |

## License

MIT — see [LICENSE](LICENSE).

---

Built for Digital Heroes Training Task
