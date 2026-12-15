"""Local HTTP inference server for CRR generative intelligence and embeddings.

Wraps local transformers models with /v1/chat/completions and /v1/embeddings
endpoints compatible with CRR's HTTPGenerativeProvider and EmbeddingProvider.

Usage:
    CRR_INFERENCE_MODEL=Qwen/Qwen2.5-0.5B-Instruct \
    CRR_EMBEDDING_MODEL=intfloat/multilingual-e5-small \
    python scripts/inference_server.py
"""

from __future__ import annotations

import json
import os
import sys
import time
from contextlib import asynccontextmanager
from typing import Any

import numpy as np
import torch
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from transformers import AutoModel, AutoModelForCausalLM, AutoTokenizer

GEN_MODEL_ID = os.getenv("CRR_INFERENCE_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")
EMBED_MODEL_ID = os.getenv("CRR_EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
MAX_TOKENS = int(os.getenv("CRR_INFERENCE_MAX_TOKENS", "512"))
TEMPERATURE = float(os.getenv("CRR_INFERENCE_TEMPERATURE", "0"))

gen_model: Any = None
gen_tokenizer: Any = None
embed_model: Any = None
embed_tokenizer: Any = None
embed_dimensions: int = 0


@asynccontextmanager
async def lifespan(app: FastAPI):
    global gen_model, gen_tokenizer, embed_model, embed_tokenizer, embed_dimensions
    print(f"Loading generative model {GEN_MODEL_ID}...", flush=True)
    t0 = time.perf_counter()
    gen_tokenizer = AutoTokenizer.from_pretrained(GEN_MODEL_ID, trust_remote_code=True)
    gen_model = AutoModelForCausalLM.from_pretrained(
        GEN_MODEL_ID,
        torch_dtype=torch.float16,
        device_map="cpu",
        trust_remote_code=True,
        low_cpu_mem_usage=True,
    )
    print(f"Generative loaded in {time.perf_counter() - t0:.1f}s", flush=True)

    print(f"Loading embedding model {EMBED_MODEL_ID}...", flush=True)
    t0 = time.perf_counter()
    embed_tokenizer = AutoTokenizer.from_pretrained(EMBED_MODEL_ID)
    embed_model = AutoModel.from_pretrained(EMBED_MODEL_ID)
    embed_dimensions = embed_model.config.hidden_size
    print(f"Embedding loaded in {time.perf_counter() - t0:.1f}s (dim={embed_dimensions})", flush=True)
    yield
    gen_model = None
    gen_tokenizer = None
    embed_model = None
    embed_tokenizer = None


app = FastAPI(lifespan=lifespan, title="CRR Local Inference Server")


def _repair_json_text(text: str) -> str:
    """Bounded repair: keep valid JSON, else extract the first balanced object,
    else return a JSON wrapper so downstream validation (not this fixture) decides."""
    import json as _json

    stripped = text.strip()
    try:
        _json.loads(stripped)
        return stripped
    except (ValueError, TypeError):
        pass
    # strip markdown fences then scan for a balanced {...}
    body = stripped.replace("```json", "").replace("```", "")
    start = body.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(body)):
            if body[i] == "{":
                depth += 1
            elif body[i] == "}":
                depth -= 1
                if depth == 0:
                    candidate = body[start : i + 1]
                    try:
                        _json.loads(candidate)
                        return candidate
                    except (ValueError, TypeError):
                        break
        start = body.find("{", start + 1)
    return _json.dumps({"unparsed_text": stripped[:500]})


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionsRequest(BaseModel):
    model: str
    messages: list[ChatMessage]
    response_format: dict[str, str] | None = None
    max_tokens: int = MAX_TOKENS
    temperature: float = TEMPERATURE
    stream: bool = False


@app.post("/v1/chat/completions")
async def chat_completions(req: ChatCompletionsRequest):
    if gen_model is None or gen_tokenizer is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    # Build chat prompt
    messages = [{"role": m.role, "content": m.content} for m in req.messages]

    # JSON constraint must be part of the conversation (before the assistant
    # generation prompt) - appending it after the header makes the model treat
    # it as its own output and emit EOS immediately.
    if req.response_format and req.response_format.get("type") == "json_object":
        if messages and messages[-1]["role"] == "user":
            messages[-1]["content"] += "\nReply with valid JSON only."
        else:
            messages.append({"role": "user", "content": "Reply with valid JSON only."})

    text = gen_tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )

    inputs = gen_tokenizer([text], return_tensors="pt")

    gen_kwargs = dict(
        max_new_tokens=req.max_tokens,
        do_sample=req.temperature > 0,
    )
    if req.temperature > 0:
        gen_kwargs["temperature"] = req.temperature

    t0 = time.perf_counter()
    with torch.no_grad():
        outputs = gen_model.generate(**inputs, **gen_kwargs)
    elapsed = time.perf_counter() - t0

    response_text = gen_tokenizer.decode(
        outputs[0][inputs.input_ids.shape[1] :], skip_special_tokens=True
    )

    # Bounded structured-output repair (FC-L03 8.3): if JSON was requested and
    # the model emitted prose or fenced JSON, recover the first balanced object.
    if req.response_format and req.response_format.get("type") == "json_object":
        response_text = _repair_json_text(response_text)

    return JSONResponse(
        {
            "id": "chatcmpl-local",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": req.model,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": response_text},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": inputs.input_ids.shape[1],
                "completion_tokens": outputs.shape[1] - inputs.input_ids.shape[1],
                "total_tokens": outputs.shape[1],
            },
            "latency_ms": round(elapsed * 1000, 2),
        }
    )


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "generative_model": GEN_MODEL_ID if gen_model else "not loaded",
        "embedding_model": EMBED_MODEL_ID if embed_model else "not loaded",
        "embed_dimensions": embed_dimensions,
    }


class EmbeddingRequest(BaseModel):
    model: str
    input: list[str]


@app.post("/v1/embeddings")
async def embeddings(req: EmbeddingRequest):
    if embed_model is None or embed_tokenizer is None:
        raise HTTPException(status_code=503, detail="Embedding model not loaded")

    texts = req.input
    # E5 models require query/passage prefix
    prefixed = [f"query: {t}" for t in texts]

    inputs = embed_tokenizer(
        prefixed, padding=True, truncation=True, return_tensors="pt", max_length=512
    )

    t0 = time.perf_counter()
    with torch.no_grad():
        outputs = embed_model(**inputs)
    # Mean pooling
    attention_mask = inputs["attention_mask"]
    token_embeddings = outputs.last_hidden_state
    input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
    sum_embeddings = torch.sum(token_embeddings * input_mask_expanded, dim=1)
    sum_mask = torch.clamp(input_mask_expanded.sum(dim=1), min=1e-9)
    embeddings_tensor = sum_embeddings / sum_mask
    # Normalize
    embeddings_tensor = torch.nn.functional.normalize(embeddings_tensor, p=2, dim=1)
    elapsed = time.perf_counter() - t0

    vectors = embeddings_tensor.cpu().numpy().tolist()

    return JSONResponse(
        {
            "object": "list",
            "model": req.model,
            "data": [
                {"object": "embedding", "index": i, "embedding": v}
                for i, v in enumerate(vectors)
            ],
            "usage": {"total_tokens": sum(len(t.split()) for t in texts)},
            "latency_ms": round(elapsed * 1000, 2),
        }
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("CRR_INFERENCE_PORT", "8765")))
