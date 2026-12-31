# Freelance Opportunity Finder & Client Acquisition Agent

**Phase 6 of 6 — Testing. All phases complete.** See project spec for full phase plan.

## What this system does (and doesn't do)

Finds freelance opportunities → scores AI-feasibility → drafts outreach →
(with your approval) sends it → monitors replies → detects serious
client interest → **hands the lead to you**. It does not execute
client work and never will (see spec §3, §24).

## Stack

- Backend: Python 3.11+, FastAPI, SQLAlchemy, Alembic, SQLite (dev)
- Frontend: React + Vite
- Auth: single-operator session cookie (no multi-user system)

## Setup

### 1. Environment

```bash
cp .env.example .env
```

Generate a password hash for the dashboard login:

```bash
cd backend
python3 -c "from passlib.hash import bcrypt; print(bcrypt.hash('yourpassword'))"
```

Paste the output into `ADMIN_PASSWORD_HASH` in `.env`. Also set `SECRET_KEY`
to a long random string (e.g. `python3 -c "import secrets; print(secrets.token_hex(32))"`).

### 2. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

DB tables are created automatically on startup (SQLite file `backend/app.db`).
Alembic is wired up for future schema changes:

```bash
alembic revision --autogenerate -m "description"
alembic upgrade head
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`. The dashboard should show:
- **Backend: connected**
- Four stat cards, all zero (nothing discovered yet — that's Phase 2)
- An empty opportunities table

## Testing Phase 1

```bash
cd backend
pip install pytest httpx
pytest tests/ -v
```

Tests cover: health check, dashboard summary against an empty DB,
empty opportunities list, and login correctly rejecting when no
password is configured yet (fail-closed, not fail-open).

> **Note:** This code was written and syntax-verified in a sandboxed
> environment without network/package access, so `pytest` could not be
> run end-to-end here — please run it after `pip install` on your
> machine and let me know if anything doesn't pass so I can fix it
> before Phase 2.

## What's implemented in Phase 1

- Project structure matching the approved folder layout
- Config system (`.env` → `app/config.py`, no secrets in code)
- Logging setup (`app/logging_config.py`)
- Full DB schema (`app/db/models.py`) — all tables from the approved
  design, even though only `sources`/`opportunities` are used until
  Phase 2
- Alembic migrations wired and ready
- FastAPI app with health check, dashboard summary, and opportunities
  list endpoints
- Single-operator session auth (login/logout), fail-closed if no
  password is configured
- React dashboard shell proving frontend ↔ backend ↔ DB connectivity
- Basic test suite

## Known limitations at this stage

- No real data yet — `sources`/`opportunities`/etc. are empty by design
- Login has no rate limiting yet (planned: Phase 3 area, alongside
  outreach rate limiting — flagging so it doesn't get forgotten)
- No CI — tests are run manually for now

## Phase 2 — Opportunity Engine (complete)

**What's implemented:**
- Source adapter interface (`app/sources/base.py`) + two working adapters:
  - `manual_import` — paste any opportunity in, works regardless of any
    platform's ToS since nothing is automated
  - `weworkremotely_rss` — reads WeWorkRemotely's public RSS feed
    (discover-only; no auto-outreach, since WWR exposes no send API —
    contact route is the listing URL itself)
- Pipeline: normalize → dedupe (exact hash + fuzzy title match) →
  rule-based feasibility classification → composite scoring → save
- New endpoints:
  - `GET /api/opportunities` — now includes `feasibility`, `score`, `reasoning`
  - `POST /api/opportunities/manual` — submit a pasted opportunity
  - `POST /api/opportunities/ingest/{source_name}` — trigger a pull-based source

**Testing:**
- `tests/test_pipeline.py` — unit tests for every stage, using a saved
  sample RSS fixture (`tests/fixtures/sample_feed.xml`) so nothing
  requires network access
- **I ran the core algorithms directly in this sandbox** (RSS parsing,
  feasibility classification against 5 sample listings, scoring math,
  dedupe hashing) since `pytest`/`sqlalchemy` aren't installable here —
  all passed with correct output. The full `pytest tests/ -v` suite
  (which also exercises the DB layer end-to-end) still needs to run on
  your machine to be fully confirmed — please run it and flag anything
  that fails.

**Known limitations:**
- Feasibility classification is keyword-based — a first pass, not
  perfect. Check the `reasoning` field on questionable listings.
- Only one live source (WeWorkRemotely programming category) is wired
  up; adding more RSS-based boards is just a new adapter + registry entry.
- "Competition" and true task difficulty aren't in the scoring formula —
  not knowable from a single listing without historical data. Documented
  in `app/pipeline/scoring.py`.
- RSS live fetch (`_fetch_raw_xml`) couldn't be tested against the real
  network in this sandbox — the parsing logic it feeds into was fully
  verified against a fixture, but confirm the live fetch works on your end.

## Phase 3 — Outreach Engine (complete)

**What's implemented:**
- `profile.json` (copy from `profile.example.json`) — the *only* source
  of truthful personal claims (name, skills, portfolio, pricing,
  experience). Leave a field blank and generated messages simply omit
  that claim — nothing is ever invented.
- Contact extraction — for both current sources, the honest "contact
  route" is the listing URL itself (neither exposes a real messaging API)
- Template-based message generator (not LLM — deterministic, auditable,
  free) referencing the opportunity's actual text and matched skills
- Approval queue: **Stage 1 only reachable right now** — generate → you
  review → approve → you send manually via the platform → confirm with
  `mark-sent` (which creates the first `Conversation` row for Phase 4)
- Stage 2 auto-send exists in code but is gated behind BOTH a global
  config flag (`STAGE2_AUTO_SEND_ENABLED`, off by default) AND each
  source adapter reporting `supports_auto_outreach() == True` — neither
  current source does, so it's structurally inert right now, not just
  disabled by default
- Rate limiter (per-source, 24h window, configurable cap)
- New endpoints: `POST /api/outreach/generate/{opportunity_id}`,
  `GET /api/outreach`, `POST /{id}/approve`, `POST /{id}/reject`,
  `POST /{id}/mark-sent`

**Testing:**
- `tests/test_outreach.py` covers contact extraction, message
  generation truthfulness (including a regression test for the spec's
  own "never claim 500 completed projects" example), and the full
  approval lifecycle (draft → approve → sent → conversation created;
  reject stops the flow; invalid state transitions raise).
- **Actually ran** the message generator (not just syntax-checked) with
  both an empty and a filled profile — confirmed the empty-profile
  message contains zero invented claims (no experience, no portfolio,
  no "500 projects"), and the filled-profile message correctly
  surfaces every profile field. Full DB-backed suite still needs
  `pytest` on your machine.

**Known limitations:**
- Message generation is template-based — functional but formulaic
  compared to an LLM. This was the deliberate MVP choice; swapping in
  an LLM pass later is isolated to `generator.py`.
- Contact info is genuinely thin for these two sources (no email/name
  extraction) — expected, since neither source publishes that.
- No real auto-outreach-capable source exists yet, so Stage 2 code
  is unexercised in practice (tested via rate-limiter unit tests only).

## Phase 4 — Conversation Engine (complete)

**What's implemented:**
- Reply collection via manual paste-in — `POST /api/conversations/{id}/reply`
  (no source currently has a reply-monitoring API, so you paste in what
  the client said; matches the manual-first reality from Phase 3)
- Rule-based intent classifier (`app/conversation/intent_classifier.py`)
  covering the full state list from the spec, with **HUMAN_HANDOFF
  checked first and overriding every other signal** — a reply that
  mentions both price AND readiness to proceed correctly resolves to
  HUMAN_HANDOFF, not PRICE_DISCUSSION
- Handoff brief generation (`app/conversation/handoff.py`) — structured
  (not LLM-summarized, deliberately, for reliability on something this
  important) with opportunity details, client/contact info, full
  message thread, and a suggested next action
- **Real enforcement** of "stop automated sales actions": `create_draft()`
  in the outreach engine now raises if the opportunity's conversation is
  in `HUMAN_HANDOFF` or `DO_NOT_CONTACT` — this is a code-level block,
  not just a documented policy
- New endpoints: `GET /api/conversations`, `GET /api/conversations/{id}`
  (full thread + handoff if one exists), `POST /api/conversations/{id}/reply`

**Testing:**
- `tests/test_conversation.py` — 9 classification cases (one per state
  the spec lists) plus the priority-override case, handoff field
  completeness, handoff idempotency, and both enforcement blocks
- **Actually ran** all 9 classification cases plus the priority-conflict
  edge case directly — all passed, including confirming a message with
  both price and handoff signals correctly resolves to HUMAN_HANDOFF.
  Full DB-backed suite (handoff creation, enforcement blocks) still
  needs `pytest` on your machine.

**Known limitations:**
- Classification is keyword-based — like feasibility scoring, it's a
  first pass. The `reasoning`/`matched_keywords` fields exist specifically
  so you can audit any classification, especially non-HUMAN_HANDOFF ones
  (a false negative there is the costly failure mode).
- No automated reply *polling* — you're pasting replies in by hand
  for now, consistent with what's actually possible for these two sources.
- `READY_TO_PROCEED` exists in the DB enum per the spec's state list,
  but the classifier currently routes anything meeting that bar
  straight to `HUMAN_HANDOFF` rather than stopping at `READY_TO_PROCEED`
  first — this matches spec §12's framing that reaching readiness IS the
  handoff trigger, but flagging the design choice in case you want a
  distinct intermediate state.

## Phase 5 — Dashboard & Notifications

**Email notifications:**
- `app/notifications/email.py` — sends via stdlib `smtplib` using
  `SMTP_HOST`/`SMTP_PORT`/`SMTP_USERNAME`/`SMTP_PASSWORD`/`NOTIFY_TO_EMAIL`
  from `.env`. If SMTP isn't configured, it **dry-runs**: logs the
  email instead of sending and returns normally, rather than raising —
  this is what happens by default in this sandbox (no internet), and
  is also a reasonable default for anyone who hasn't set up SMTP yet.
- `app/notifications/dispatch.py` — turns a `Handoff` into a
  notification and writes a `NotificationLog` row recording whether it
  was actually sent, dry-run, or failed. Deliberately kept separate
  from `app/conversation/handoff.py`: a broken mail server must never
  prevent the handoff brief itself from being created, so notification
  is dispatched *after* the handoff is committed, as a best-effort
  step on top of it.
- Wired into `get_or_create_handoff()` — every new `HUMAN_HANDOFF`
  triggers exactly one notification attempt. Idempotent: calling
  `get_or_create_handoff` again for the same conversation does not
  re-notify.

**Source performance analytics:**
- `GET /api/analytics/sources` — per source: total opportunities,
  average feasibility score, HIGH/MEDIUM/LOW/NOT_SUITABLE breakdown,
  outreach messages sent, conversations started, handoffs produced,
  and a handoff-per-sent-outreach conversion percentage. This is the
  number to watch when deciding whether a source adapter is worth
  keeping.

**Real dashboard UI:**
- Frontend rebuilt as a proper multi-page app using `react-router-dom`
  (already a dependency since Phase 1, unused until now):
  - **Overview** — the four top-line stats, a pipeline bar chart
    (conversation counts per status), and recent handoffs
  - **Opportunities** — full table with feasibility/score, a manual-add
    form, per-source "fetch new" buttons, and a "draft outreach" action
    per row
  - **Outreach** — the approval queue with status filters and
    approve/reject/mark-sent actions
  - **Conversations** — list + a detail/thread view with a reply box
    (submits through the same intent classifier as Phase 4) and a
    handoff banner when one exists
  - **Analytics** — the source performance table
  - **Login** — session-based, redirects unauthenticated visits
- New/extended endpoints: `GET /api/dashboard/pipeline`,
  `GET /api/dashboard/recent-handoffs`, `GET /api/opportunities/sources`,
  `GET /api/auth/me`

**Important fix — auth was never actually enforced.** `require_auth()`
has existed since Phase 1, but no router ever depended on it, so every
API endpoint was reachable by anyone who could reach the server,
password or not. Phase 5 wires `require_auth` onto every router in
`app/main.py` except `/api/auth` itself (login must stay reachable to
log in, and logout is safe to call unauthenticated). This matters more
now than it did in Phase 1-4 because a real dashboard is the point
you'd actually run this somewhere reachable beyond `localhost`.
Existing tests that called protected endpoints without logging in
(`tests/test_health.py`) were updated to reflect this; they now assert
`401` for anonymous requests and add a same-file check that `/api/health`
and `/api/auth/logout` stay open.

**Testing:**
- `tests/test_notifications.py` — dry-run email path, `NotificationLog`
  creation, idempotency (no double-notify on repeated
  `get_or_create_handoff` calls), and a direct `notify_handoff()` call
- `tests/test_analytics.py` — empty state, a full seeded funnel
  (opportunity → HIGH score → sent outreach → conversation →
  handoff → 100% conversion), a source with zero activity, and that
  the endpoint itself requires auth
- `tests/test_health.py` — updated for the auth wiring above
- Same limitation as every prior phase: this sandbox has no internet,
  so `pytest` itself hasn't been run here — only `python3 -m py_compile`
  syntax-checked. You'll need to `pip install -r requirements.txt` and
  run `pytest` on your machine to actually execute the suite, same as
  Phase 1-4.

**Known limitations / things worth deciding:**
- Email notification is one-way (fires on `HUMAN_HANDOFF` only) — no
  digest/summary emails, no notification on other status changes. Say
  if you want those.
- No "resend notification" button in the UI yet, even though the
  backend (`notify_handoff()`) supports being called again for an
  existing handoff.
- The `READY_TO_PROCEED` vs `HUMAN_HANDOFF` open decision from Phase 4
  is still open.

## What's next (Phase 6 — Testing)

End-to-end testing, security testing (now more relevant given the
auth-enforcement fix above), and a final error-handling pass.

## Phase 6 — Testing (complete)

**End-to-end test** (`tests/test_e2e.py`): walks the full flow through
the real HTTP API in the order an operator would actually use it —
login → submit a manual opportunity → it gets scored → generate an
outreach draft → approve → mark sent (creates a conversation) → client
asks a question (no handoff) → client signals readiness (handoff +
notification created) → further automated outreach for that
opportunity is blocked → dashboard, pipeline, and analytics all
reflect the final state correctly. A second test confirms
`DO_NOT_CONTACT` locks a conversation against further replies. This is
the first test that exercises every phase's code together instead of
one layer at a time.

**Security hardening + tests** (`tests/test_security.py`):
- **Login rate limiting** (`app/login_rate_limit.py`, new) — an
  in-memory lockout per (IP, username) after
  `LOGIN_MAX_FAILED_ATTEMPTS` failures, for `LOGIN_LOCKOUT_SECONDS`.
  Single-process/in-memory by design at this scale (one operator); a
  shared store would be needed if this ever ran multi-process. A
  successful login clears the counter for that key.
- **Session cookie**: `secure` flag is now configurable
  (`SESSION_COOKIE_SECURE`, defaults `false` for local HTTP dev — set
  `true` once served over HTTPS); `httponly` was already set and stays
  on.
- **Production startup guard** (`app/main.py`,
  `_check_production_safety()`) — with `ENV=production`, the app now
  refuses to boot if `SECRET_KEY` is still the placeholder,
  `ADMIN_PASSWORD_HASH` is unset, or `SESSION_COOKIE_SECURE` is false.
  `ENV=development` (the default) stays permissive so the app still
  boots out of the box before `.env` is filled in.
- **CORS origins** are now configurable (`CORS_ALLOWED_ORIGINS`)
  instead of hardcoded to `localhost:5173` — needed once the frontend
  is actually deployed somewhere.
- **Test coverage**: every protected route (enumerated explicitly, not
  spot-checked) rejects an anonymous request; `/api/health` and
  `/api/auth/logout` stay public; the lockout triggers, is scoped per
  username (not global), and clears on a successful login; an invalid/
  forged session cookie is rejected; a SQL-injection-shaped and a
  script-tag-shaped input round-trip through the manual-opportunity
  endpoint verbatim (confirms the ORM's parameterized queries — no
  string-built SQL anywhere in the write path).

**Input validation tightened**: opportunity `title` and conversation
reply `text` now reject blank/whitespace-only values (`422`) instead
of silently becoming `"Untitled opportunity"` or a no-signal `REPLIED`
classification; login `username`/`password` are bounded and required.

**Global error handling** (`app/main.py`,
`unhandled_exception_handler`): any exception a route doesn't already
turn into an `HTTPException` (a bug, an unexpected DB error, etc.) is
now caught centrally — logged with a full traceback server-side,
returned to the client as a plain `{"detail": "Internal server
error"}` with no stack trace, file path, or SQL leaked.
`tests/test_error_handling.py` covers this plus the more mundane
cases: 404s for missing opportunities/conversations/outreach messages,
400s for invalid state transitions (approving twice, marking sent
before approval) and invalid status filters, 422s for malformed
payloads.

**Known limitations after Phase 6:**
- Rate limiting (both outreach's per-source cap from Phase 3 and the
  new login lockout) is in-memory/in-process — fine for one operator
  running one process, not for a horizontally-scaled deployment.
- No automated test actually sends a real email or fetches a live RSS
  feed — both require real network access this sandbox never had (see
  the note below). You've presumably already exercised RSS fetch on
  your own machine per the Phase 2-4 notes; email is new in Phase 5,
  so that path is worth checking once you've filled in SMTP settings.
- The `READY_TO_PROCEED` vs `HUMAN_HANDOFF` open decision from Phase 4
  is still open — spec allows either interpretation, so this is a
  product decision, not something testing can resolve on its own.
- No CI configuration (GitHub Actions, etc.) — `pytest` runs locally
  only. Worth adding if this moves past single-operator local use.

**Still true in Phase 6, same as every phase before it:** no internet
in this sandbox, so `pytest` has never actually been executed here —
only `python3 -m py_compile` syntax-checked every file, which passes
clean. **Running the real suite on your machine is the one thing left
to actually confirm all of this works**, especially since this is the
phase where "does it work end-to-end" is the entire point:

```bash
cd backend
pip install -r requirements.txt
pip install pytest httpx --break-system-packages   # if not already present
pytest -v
```

All 6 phases are now code-complete. What's left is exactly that
verification step, plus whatever the two open product decisions above
turn out to be.

