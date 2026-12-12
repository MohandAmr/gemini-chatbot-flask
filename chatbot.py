"""Conversation handling, kept separate from Flask so it can be tested and reused."""

from __future__ import annotations

import os
import threading
from typing import Protocol

DEFAULT_MODEL = "gemini-2.5-flash"
SYSTEM_PROMPT = (
    "You are a helpful, concise assistant. Answer clearly, use short paragraphs or lists, "
    "and say when you are not sure instead of guessing."
)


class ChatClient(Protocol):
    def complete(self, history: list[dict]) -> str:
        """history: [{"role": "user"|"model", "text": str}, ...] ending with the user's message."""


class GeminiClient:
    def __init__(self, model: str | None = None, api_key: str | None = None):
        from google import genai
        from google.genai import types

        api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not set. Copy .env.example to .env and add your key.")
        self._types = types
        self._client = genai.Client(api_key=api_key)
        self.model = model or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
        self._config = types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT, temperature=0.7)

    def complete(self, history: list[dict]) -> str:
        contents = [
            self._types.Content(role=m["role"], parts=[self._types.Part(text=m["text"])])
            for m in history
        ]
        response = self._client.models.generate_content(
            model=self.model, contents=contents, config=self._config
        )
        return (response.text or "").strip()


class ChatService:
    """Keeps per-conversation history in memory and trims it to a fixed window,
    so long chats don't grow the prompt (and the cost) without limit."""

    def __init__(self, client: ChatClient, max_turns: int = 20):
        self.client = client
        self.max_messages = max_turns * 2
        self._conversations: dict[str, list[dict]] = {}
        self._lock = threading.Lock()

    def history(self, cid: str) -> list[dict]:
        with self._lock:
            return list(self._conversations.get(cid, []))

    def reset(self, cid: str) -> None:
        with self._lock:
            self._conversations.pop(cid, None)

    def send(self, cid: str, message: str) -> str:
        with self._lock:
            history = self._conversations.setdefault(cid, [])
            request = history[-(self.max_messages - 1):] + [{"role": "user", "text": message}]
        reply = self.client.complete(request)  # outside the lock: the API call is slow
        with self._lock:
            history = self._conversations.setdefault(cid, [])
            history += [{"role": "user", "text": message}, {"role": "model", "text": reply}]
            del history[:-self.max_messages]
        return reply
