import json
import time

import httpx
from pydantic import BaseModel, TypeAdapter

from backend.core.env import ENV

Message = dict[str, str]
JsonObject = dict[str, object]

class LLMError(RuntimeError):
    pass

class _Model(BaseModel):
    id: str

class _Models(BaseModel):

    data: list[_Model]

class _Msg(BaseModel):
    content: str | None = None

class _Choice(BaseModel):
    message: _Msg

class _Completion(BaseModel):

    choices: list[_Choice]

_OBJECT = TypeAdapter(JsonObject)

def _headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {ENV.get('OPENAI_API_KEY', '')}"}

def _base() -> str:
    return ENV["LLM_API_BASE"].rstrip("/")

def model_name() -> str:
    return ENV["LLM_MODEL"]

def available_models(timeout: int = 10) -> list[str]:
    resp = httpx.get(_base() + "/models", headers=_headers(), timeout=timeout)
    resp.raise_for_status()
    return [m.id for m in _Models.model_validate_json(resp.content).data]

def chat_json(
    messages: list[Message], schema: JsonObject, think: bool = False, timeout: int = 120,
    max_tokens: int = 1500, temperature: float = 0,
) -> tuple[JsonObject, float]:
    body: JsonObject = {
        "model": model_name(),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_schema", "json_schema": {"name": "out", "schema": schema}},
        "chat_template_kwargs": {"enable_thinking": think},
    }
    t0 = time.perf_counter()
    try:
        resp = httpx.post(_base() + "/chat/completions", json=body, headers=_headers(), timeout=timeout)
        resp.raise_for_status()
        choices = _Completion.model_validate_json(resp.content).choices
        if not choices:
            raise ValueError("回應沒有 choices")
        out = _OBJECT.validate_python(json.loads(choices[0].message.content or ""))
        return out, round(time.perf_counter() - t0, 1)
    except (httpx.HTTPError, ValueError) as e:
        raise LLMError(f"{type(e).__name__}: {str(e)[:200]}") from e
