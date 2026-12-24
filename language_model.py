"""Sends messages to a large language model and returns its reply.

Two services are supported. Both accept the same message format:
  ollama  runs a model on your own computer. Free, private, no key needed.
  gemini  runs a model at Google. Faster, needs a free key.
"""

import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

SUGGESTED_OLLAMA_MODEL = "qwen2.5:3b"


class LanguageModelError(Exception):
    """A problem that can be explained to the user in plain words."""


class LanguageModel:
    def __init__(self):
        self.provider = os.getenv("PROVIDER", "ollama").strip().lower()
        self.headers = {}
        if self.provider == "gemini":
            key = os.getenv("GEMINI_API_KEY", "").strip()
            if not key:
                raise LanguageModelError("PROVIDER is gemini, but GEMINI_API_KEY is empty in the .env file.")
            self.url = "https://generativelanguage.googleapis.com/v1beta/openai"
            self.headers = {"Authorization": f"Bearer {key}"}
            self.model = os.getenv("MODEL", "").strip() or "gemini-3.5-flash-lite"
        elif self.provider == "ollama":
            self.ollama = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
            self.url = self.ollama + "/v1"
            self.model = os.getenv("MODEL", "").strip() or self._choose_ollama_model()
        else:
            raise LanguageModelError("PROVIDER in the .env file must be ollama or gemini.")

    def _choose_ollama_model(self):
        """Pick the smallest installed model that is able to use tools."""
        try:
            installed = requests.get(self.ollama + "/api/tags", timeout=10).json().get("models", [])
        except (requests.RequestException, ValueError):
            raise LanguageModelError("Ollama is not running. Open the Ollama app, then try again.")

        for model in sorted(installed, key=lambda item: item.get("size", 0)):
            if model.get("size", 0) < 1_000_000_000:  # tiny, embedding or online-only models
                continue
            details = requests.post(self.ollama + "/api/show", json={"model": model["name"]}, timeout=30)
            if details.ok and "tools" in details.json().get("capabilities", []):
                return model["name"]
        raise LanguageModelError(
            "No suitable model is installed in Ollama. "
            f"Open Command Prompt and run: ollama pull {SUGGESTED_OLLAMA_MODEL}"
        )

    def reply(self, messages, tools=None):
        """Send the conversation and return the model's message as a dictionary."""
        body = {"model": self.model, "messages": messages, "temperature": 0}
        if tools:
            body["tools"] = tools

        for attempt in range(5):
            try:
                response = requests.post(
                    self.url + "/chat/completions", json=body, headers=self.headers, timeout=600
                )
            except requests.RequestException as problem:
                raise LanguageModelError(f"Could not reach {self.provider}: {type(problem).__name__}")
            # 429 means "too many requests" and 503 means "busy", so wait and try again.
            if response.status_code in (429, 503) and attempt < 4:
                time.sleep(15 * (attempt + 1))
                continue
            break

        if not response.ok:
            raise LanguageModelError(f"{self.provider} returned error {response.status_code}: {response.text[:300]}")
        return response.json()["choices"][0]["message"]
