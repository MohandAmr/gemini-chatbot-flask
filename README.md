# Gemini Chatbot (Flask)

A small web chatbot: a Flask back end that talks to Google's Gemini API, and a plain HTML/JavaScript chat page. Each browser session keeps its own conversation history, so the model remembers earlier messages.

## Features

- Multi-turn chat with per-session memory (Flask session cookie + server-side history).
- History is trimmed to the last 20 turns, so long chats don't keep growing the prompt and the cost.
- JSON REST API (`/api/chat`, `/api/history`, `/api/reset`) — the front end is just one client; anything else can call the same API.
- Input validation (empty / too long messages → `400`) and model failures returned as a clean `502` error instead of a crashed page.
- Model output is inserted with `textContent`, not `innerHTML`, so a reply can't inject HTML into the page.
- The model client sits behind a small interface, so tests run with a fake model and no API key.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate             # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env             # macOS/Linux: cp .env.example .env
# add your Gemini API key to .env (free: https://aistudio.google.com/apikey)
python app.py
```

Open http://127.0.0.1:5000.

## API

| Method | Path           | Body                     | Response                      |
|--------|----------------|--------------------------|-------------------------------|
| POST   | `/api/chat`    | `{"message": "Hi"}`      | `{"reply": "..."}`            |
| GET    | `/api/history` | –                        | `{"messages": [{role, text}]}`|
| POST   | `/api/reset`   | –                        | `{"ok": true}`                |

## Tests

```bash
python -m pytest
```

Covers the reply path, history being sent to the model, history trimming, reset, input validation, session isolation and model errors.

## Structure

```
app.py            Flask routes and validation
chatbot.py        ChatService (history, trimming) and the Gemini client
templates/        chat page
static/           JavaScript and CSS
tests/            API tests with a fake model
```

## Notes

History is stored in memory, so it resets when the server restarts. For a multi-user deployment it would move to Redis or a database.
