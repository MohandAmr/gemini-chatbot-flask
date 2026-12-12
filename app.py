"""Flask web chatbot backed by the Gemini API.

Run:  python app.py   then open http://127.0.0.1:5000
"""

from __future__ import annotations

import os
import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

from chatbot import ChatService, GeminiClient

MAX_MESSAGE_CHARS = 4000


def create_app(chat_service: ChatService | None = None) -> Flask:
    load_dotenv()
    app = Flask(__name__)
    app.secret_key = os.getenv("FLASK_SECRET_KEY", os.urandom(24))
    service = chat_service or ChatService(GeminiClient())

    def conversation_id() -> str:
        if "cid" not in session:
            session["cid"] = uuid.uuid4().hex
        return session["cid"]

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/api/chat")
    def chat():
        data = request.get_json(silent=True) or {}
        message = str(data.get("message", "")).strip()
        if not message:
            return jsonify(error="Message is empty."), 400
        if len(message) > MAX_MESSAGE_CHARS:
            return jsonify(error=f"Message is longer than {MAX_MESSAGE_CHARS} characters."), 400
        try:
            reply = service.send(conversation_id(), message)
        except Exception as e:  # surface API failures to the UI instead of a blank 500 page
            app.logger.exception("Model call failed")
            return jsonify(error=f"The model request failed: {e.__class__.__name__}"), 502
        return jsonify(reply=reply)

    @app.post("/api/reset")
    def reset():
        service.reset(conversation_id())
        return jsonify(ok=True)

    @app.get("/api/history")
    def history():
        return jsonify(messages=service.history(conversation_id()))

    return app


if __name__ == "__main__":
    create_app().run(debug=os.getenv("FLASK_DEBUG") == "1")
