"""Local HTTP inference server for CRR generative intelligence.

Wraps a local transformers model with a /v1/chat/completions endpoint
compatible with CRR's HTTPGenerativeProvider.

Usage:
    CRR_INFERENCE_MODEL=Qwen/Qwen2.5-0.5B-Instruct \
    python scripts/inference_server.py
"""

from __future__ import annotations

import json
import os
import sys
import time
from contextlib import asynccontextmanager
from typing import Any

import torch
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = os.getenv("CRR_INFERENCE_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")
MAX_TOKENS = int(os.getenv("CRR_INFERENCE_MAX_TOKENS", "512"))
TEMPERATURE = float(os.getenv("CRR_INFERENCE_TEMPERATURE", "0"))

model: Any = None
tokenizer: Any = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model, tokenizer
    print(f"Loading {MODEL_ID}...", flush=True)
    t0 = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.float16,
        device_map="cpu",
        trust_remote_code=True,
        low_cpu_mem_usage=True,
    )
    print(f"Loaded in {time.perf_counter() - t0:.1f}s", flush=True)
    yield
    model = None
    tokenizer = None


app = FastAPI(lifespan=lifespan, title="CRR Local Inference Server")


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
    if model is None or tokenizer is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    # Build chat prompt
    messages = [{"role": m.role, "content": m.content} for m in req.messages]
    text = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )

    # Add JSON constraint if requested
    if req.response_format and req.response_format.get("type") == "json_object":
        text += "\nReply with valid JSON only."

    inputs = tokenizer([text], return_tensors="pt")

    gen_kwargs = dict(
        max_new_tokens=req.max_tokens,
        do_sample=req.temperature > 0,
    )
    if req.temperature > 0:
        gen_kwargs["temperature"] = req.temperature

    t0 = time.perf_counter()
    with torch.no_grad():
        outputs = model.generate(**inputs, **gen_kwargs)
    elapsed = time.perf_counter() - t0

    response_text = tokenizer.decode(
        outputs[0][inputs.input_ids.shape[1] :], skip_special_tokens=True
    )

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
    return {"status": "ok", "model": MODEL_ID if model else "not loaded"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("CRR_INFERENCE_PORT", "8765")))
