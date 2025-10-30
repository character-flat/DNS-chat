# DNSChat

DNSChat is a small demo that implements a "DNS-as-chat" flow: an HTTP API is used to write
messages to a local SQLite database and a custom UDP DNS server exposes undelivered messages
as DNS TXT records. It's intentionally quirky — write with HTTP, read with DNS.

Key components

- `app/main.py` — FastAPI application that exposes POST `/send` to persist messages and runs
	`init_db()` on startup to create `chat.db`.
- `app/dns_server.py` — Lightweight UDP DNS server (using `dnslib`) that answers TXT queries for
	`chat.dns.local` on UDP port `5053` by default. For a query like `bob.chat.dns.local` it returns
	undelivered messages for the recipient `bob` and marks them delivered.
- `app/dns_chat.py` — CLI client with two commands: `send` (calls the API) and `read` (performs a DNS
	TXT query against the custom DNS server).
- `pyproject.toml` — Project metadata and dependencies. This repo targets Python >= 3.13.

Why this structure

- Separation of concerns: HTTP API is the authoritative writer to the DB; the DNS server only reads
	undelivered messages and marks them delivered. This keeps the DNS server simple and avoids
	exposing write logic via DNS.
- Small, explicit dependencies: `dnslib`/`dnspython` for DNS work, `fastapi` + `uvicorn` for the API,
	and plain `sqlite3` built into Python for storage.

Quickstart (local development)

1. Create a virtual environment and install dependencies (Python 3.13+):

```bash
python -m venv .venv
source .venv/bin/activate
pip install dnslib dnspython fastapi pydantic requests sqlite-utils uvicorn
```

2. Start the API server (this also creates `chat.db`):

```bash
python app/main.py
```

3. In another terminal, start the DNS server (UDP port 5053 by default):

```bash
python app/dns_server.py
```

4. Send and read messages with the included CLI:

```bash
# send a message (the CLI and server both use the demo API_KEY value)
python app/dns_chat.py send -s alice -r bob -m "Hello Bob"

# read messages for bob (queries DNS server at 127.0.0.1:5053)
python app/dns_chat.py read bob
```

Configuration and conventions

- Python version: `>=3.13` (see `pyproject.toml`).
- Database: `chat.db` in the repo working directory. `app/main.py` creates the `messages` table on
	startup. The DNS server expects that DB to already exist — start the API at least once first.
- API auth: the `/send` endpoint is protected by a static demo header `X-API-Key` that must match
	`API_KEY` in `app/main.py` and `app/dns_chat.py`. This is for demo purposes only.
- Message size: the Pydantic `Message` model enforces `content` with `max_length=200` so returned
	TXT records stay DNS-friendly.
- DNS query shape: the DNS server expects TXT queries exacting the form `recipient.chat.dns.local`.
	Example: `bob.chat.dns.local` to read messages for `bob`.
- Delivery semantics: after answering, the DNS server updates `is_delivered = 1` for returned
	messages so they won't be returned again.

Development notes

- When editing code that touches the DB delivery logic (`is_delivered` updates), keep in mind the
	project uses SQLite and the DNS server marks messages delivered after replying — avoid changes
	that introduce race conditions without adding proper locking.
- If you add tests, prefer using a temporary SQLite file (e.g., in `/tmp`) and start servers on
	ephemeral ports to avoid collisions with local development services.

Where to look when changing behavior

- HTTP validation and write path: `app/main.py` (Pydantic `Message` model, `/send` endpoint).
- DNS read path and TXT formatting: `app/dns_server.py` (see `DNSChatResolver._get_messages_from_db`).
- CLI examples and client-side `API_KEY` value: `app/dns_chat.py`.

Further improvements you might consider

- Move the demo `API_KEY` to environment variables for safer local testing.
- Add a small test harness that creates a temp DB, inserts messages, starts the DNS resolver on an
	ephemeral port, and asserts the TXT reply — this would make delivery semantics explicit and
	prevent regressions.

License

This repo is a demo. Add a LICENSE file if you plan to reuse it in production or share it publicly.

If anything here is unclear or you want me to add a test harness / CI steps, tell me which part to
expand and I'll add it.
