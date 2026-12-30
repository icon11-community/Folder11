"""One small interface over several model providers: ask for JSON that matches a schema, get a dict.

Keys come only from environment variables (or, for Anthropic, an `ant auth login` profile);
f11 never stores them. Providers:
  anthropic  official SDK  (pip install "f11[anthropic]")   ANTHROPIC_API_KEY or `ant auth login`
  openai     HTTPS/JSON                                     OPENAI_API_KEY
  gemini     HTTPS/JSON                                     GEMINI_API_KEY
  ollama     local, offline                                 OLLAMA_HOST (default http://localhost:11434)
F11_MODEL overrides the model for whichever provider is used.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from .paths import F11Error

DEFAULT_MODELS = {
    "anthropic": "claude-opus-5-5",
    "openai": "gpt-5",
    "gemini": "gemini-2.5-flash",
    "ollama": "llama3.1",
}
NAMES = ("anthropic", "openai", "gemini", "ollama")
ALIASES = {"claude": "anthropic", "chatgpt": "openai", "gpt": "openai", "google": "gemini", "local": "ollama"}


class Provider:
    name = "base"

    def __init__(self, model: str | None = None):
        self.model = model or os.environ.get("F11_MODEL") or DEFAULT_MODELS[self.name]

    def complete_json(self, system: str, user: str, schema: dict, max_tokens: int = 8000) -> dict:
        raise NotImplementedError


def _post(url: str, body: dict, headers: dict, timeout: int = 300) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise F11Error(f"{url.split('/')[2]} returned HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise F11Error(f"Cannot reach {url.split('/')[2]}: {exc.reason}") from exc


def _loads(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("{"):]
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise F11Error(f"The model did not return valid JSON: {text[:200]!r}") from exc
    if not isinstance(data, dict):
        raise F11Error("The model returned JSON that is not an object.")
    return data


class AnthropicProvider(Provider):
    name = "anthropic"

    def complete_json(self, system, user, schema, max_tokens=8000):
        try:
            import anthropic
        except ImportError:
            raise F11Error('The Anthropic provider needs the SDK: pip install "f11[anthropic]"') from None
        client = anthropic.Anthropic()
        try:
            response = client.beta.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.AuthenticationError:
            raise F11Error("Anthropic rejected the credentials. Run `ant auth login` or set ANTHROPIC_API_KEY.") from None
        except anthropic.RateLimitError:
            raise F11Error("Anthropic rate limit reached; try again later.") from None
        except anthropic.APIStatusError as exc:
            raise F11Error(f"Anthropic API error {exc.status_code}: {exc.message}") from None
        except anthropic.APIConnectionError:
            raise F11Error("Cannot reach the Anthropic API.") from None
        if response.stop_reason == "refusal":
            raise F11Error("The model declined this request.")
        if response.stop_reason == "max_tokens":
            raise F11Error("The model's answer was cut off (max_tokens).")
        text = next((b.text for b in response.content if b.type == "text"), "")
        return _loads(text)


class OpenAIProvider(Provider):
    name = "openai"

    def complete_json(self, system, user, schema, max_tokens=8000):
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise F11Error("Set OPENAI_API_KEY to use the OpenAI provider.")
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "f11", "schema": schema, "strict": True}},
            "max_completion_tokens": max_tokens,
        }
        data = _post("https://api.openai.com/v1/chat/completions", body, {"authorization": f"Bearer {key}"})
        return _loads(data["choices"][0]["message"]["content"] or "")


class GeminiProvider(Provider):
    name = "gemini"

    def complete_json(self, system, user, schema, max_tokens=8000):
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not key:
            raise F11Error("Set GEMINI_API_KEY to use the Gemini provider.")
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": schema,
                                 "maxOutputTokens": max_tokens},
        }
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        data = _post(url, body, {"x-goog-api-key": key})
        try:
            text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError):
            raise F11Error(f"Gemini returned no answer: {str(data)[:200]}") from None
        return _loads(text)


class OllamaProvider(Provider):
    name = "ollama"

    def complete_json(self, system, user, schema, max_tokens=8000):
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        if not host.startswith("http"):
            host = "http://" + host
        def chat(fmt, sys_prompt):
            body = {"model": self.model, "stream": False, "think": False, "format": fmt,
                    "options": {"num_predict": max_tokens},
                    "messages": [{"role": "system", "content": sys_prompt}, {"role": "user", "content": user}]}
            return _post(f"{host}/api/chat", body, {}).get("message", {}).get("content", "")

        text = chat(schema, system)
        if not text.strip():
            # Some local models stall under a strict schema; plain JSON mode with the schema in the prompt works.
            text = chat("json", system + "\nReply with JSON only, matching this JSON Schema:\n" + json.dumps(schema))
        return _loads(text)


_CLASSES = {c.name: c for c in (AnthropicProvider, OpenAIProvider, GeminiProvider, OllamaProvider)}


def get(name: str | None, model: str | None = None) -> Provider | None:
    """Provider by name; None/'none'/'' means rules only. F11_AI sets the default."""
    name = (name if name is not None else os.environ.get("F11_AI", "none")).strip().lower()
    name = ALIASES.get(name, name)
    if name in ("", "none", "off"):
        return None
    if name not in _CLASSES:
        raise F11Error(f"Unknown AI provider {name!r}. Choose one of: none, {', '.join(NAMES)}")
    return _CLASSES[name](model)
