## Quick orientation

This repo implements a small "DNS-as-chat" demo using a FastAPI HTTP endpoint to store messages
and a custom UDP DNS server that serves undelivered messages as TXT records.

Key files
- `app/main.py` — FastAPI app and DB init. Start this to create `chat.db` and accept POST /send.
- `app/dns_server.py` — UDP DNS server that answers TXT queries for `chat.dns.local` on port 5053.
- `app/dns_chat.py` — CLI client used to send (`send`) and read (`read`) messages.
- `pyproject.toml` — dependency list; Python >= 3.13 is required.

High-level flow (why)
- Clients call the HTTP API `/send` (protected by the `X-API-Key` header) to persist a message.
- The DNS server listens for TXT queries like `recipient.chat.dns.local` and returns undelivered
  messages as TXT records, then marks them delivered in the DB. This enables a quirky DNS-based
  message retrieval flow (API for writing, DNS for reading).

Important runtime notes and commands
- Recommended Python: 3.13+ (see `pyproject.toml`). Create a venv before installing deps.
- Install runtime deps (minimal):

  python -m venv .venv
  source .venv/bin/activate
  pip install dnslib dnspython fastapi pydantic requests sqlite-utils uvicorn

- Start the API server (also creates `chat.db`):

  python app/main.py

- Start the DNS server (UDP port 5053 by default):

  python app/dns_server.py

- Use the CLI to send/read messages:

  python app/dns_chat.py send -s alice -r bob -m "Hello Bob"
  python app/dns_chat.py read bob

Project-specific conventions and gotchas (explicit, discoverable)
- DB lifecycle: `app/main.py` runs `init_db()` on FastAPI startup — run the API once before
  starting the DNS server so `chat.db` exists. The DNS server does not create the DB.
- API auth: only `/send` is protected by header `X-API-Key` and matches the `API_KEY` variable
  in `app/main.py` and the CLI (`API_KEY` in `app/dns_chat.py`). Search for `X-API-Key` to modify.
- Message size: `content` is validated by Pydantic with `max_length=200` to keep records DNS-friendly.
- DNS query shape: DNS server expects TXT queries for `recipient.chat.dns.local` (recipient is
  the left-most label). Example: for recipient `bob`, query `bob.chat.dns.local`.
- TXT formatting: multiple messages are returned as multiple TXT strings in a single TXT RR
  (see `DNSChatResolver._get_messages_from_db` and the use of `dnslib.TXT(messages)`).
- Delivery semantics: after replying, the server marks returned messages as delivered
  (`is_delivered = 1`) so they are not returned again.

Where to look when editing
- For HTTP behavior and validation: `app/main.py` (Pydantic `Message` model, `/send` endpoint).
- For DNS behavior and message formatting: `app/dns_server.py` (DNSRecord parsing and TXT reply).
- For client examples and CLI arg parsing: `app/dns_chat.py`.

Code editing guidance for agents (concise)
- Preserve the simple entrypoint pattern: modules have `if __name__ == "__main__"` blocks.
- Keep message sizes <= 200 chars and avoid changing the `is_delivered` update logic without
  considering race conditions (DB is sqlite, single-writer assumptions).
- If adding automated tests, use a temporary sqlite DB file path (not the repo `chat.db`) and
  start servers on ephemeral ports to avoid conflicts.

If anything here is unclear or you want more examples (tests, CI steps, or environment variable
conventions), tell me which section to expand and I'll iterate.
