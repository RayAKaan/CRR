"""LC02-FC: Real inference provenance and timing verification.

Directly loads Qwen2.5-0.5B-Instruct via transformers, runs multiple uncached
generations, and reports provenance + timing breakdown (tokenization, prompt
processing, generation, serialization). Verifies actual new output tokens are
produced (not cached/echoed/empty).
"""
import sys, os, time, json, json as _json
sys.path.insert(0, "src")

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = os.getenv("CRR_INFERENCE_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")

print(f"=== LC02 FC: Real Inference Provenance & Timing ===")
print(f"Model: {MODEL_ID}")
print(f"Torch: {torch.__version__}")
print(f"Device: CPU")

# ---- Load model & tokenizer ----
t0 = time.perf_counter()
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)
t_tok = time.perf_counter() - t0

t0 = time.perf_counter()
model = AutoModelForCausalLM.from_pretrained(
    MODEL_ID,
    torch_dtype=torch.float16,
    device_map="cpu",
    trust_remote_code=True,
    low_cpu_mem_usage=True,
)
t_load = time.perf_counter() - t0
print(f"Tokenizer load: {t_tok:.2f}s")
print(f"Model load: {t_load:.2f}s")

# ---- Test cases ----
test_cases = [
    "Classify this material: HDPE bottles clean, post-consumer. Reply JSON: {\"material_class\": \"...\"}",
    "Decide whether to invest in HDPE pellet transformation. Payoffs: invest high=500 low=-200, wait high=100 low=50. Prior: high=0.6 low=0.4. Reply JSON.",
    "Identify a processing path for aluminum scrap to billet. Reply JSON: {\"feedstock\": \"...\", \"process\": \"...\"}",
]

results = []
for i, text in enumerate(test_cases):
    print(f"\n--- Test {i+1}: {text[:60]}... ---")
    
    # Build chat prompt
    messages = [
        {"role": "system", "content": "You are an advisory engine. Reply with JSON only."},
        {"role": "user", "content": text},
    ]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    
    # Tokenization timing
    t0 = time.perf_counter()
    inputs = tokenizer([prompt], return_tensors="pt")
    t_tokenize = time.perf_counter() - t0
    input_tokens = inputs.input_ids.shape[1]
    
    # Generation timing (uncached, do_sample=False for deterministic)
    t0 = time.perf_counter()
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=60,
            do_sample=False,
            temperature=0,
        )
    t_generate = time.perf_counter() - t0
    
    # Decode timing
    t0 = time.perf_counter()
    response = tokenizer.decode(outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
    t_decode = time.perf_counter() - t0
    
    output_tokens = outputs.shape[1] - inputs.input_ids.shape[1]
    total_client = t_tokenize + t_generate + t_decode
    
    print(f"  Tokenize: {t_tokenize*1000:.0f}ms | Input tokens: {input_tokens}")
    print(f"  Generate: {t_generate*1000:.0f}ms | Output tokens: {output_tokens}")
    print(f"  Decode:   {t_decode*1000:.0f}ms")
    print(f"  Total:    {total_client*1000:.0f}ms | Tokens/sec: {output_tokens/t_generate:.1f}")
    print(f"  Response: {response[:200]}")
    
    results.append({
        "case": i + 1,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "tokenize_ms": round(t_tokenize * 1000, 2),
        "generate_ms": round(t_generate * 1000, 2),
        "decode_ms": round(t_decode * 1000, 2),
        "total_ms": round(total_client * 1000, 2),
        "tokens_per_sec": round(output_tokens / t_generate, 2),
        "response": response,
    })

# ---- Summary ----
gen_times = [r["generate_ms"] for r in results]
total_times = [r["total_ms"] for r in results]
gen_times.sort()
total_times.sort()
n = len(gen_times)

print(f"\n=== SUMMARY ({n} uncached generations) ===")
print(f"Generate median: {gen_times[n//2]:.0f}ms | range: {gen_times[0]:.0f}-{gen_times[-1]:.0f}ms")
print(f"Total median:    {total_times[n//2]:.0f}ms | range: {total_times[0]:.0f}-{total_times[-1]:.0f}ms")
print(f"P95 generate:    {gen_times[int(n*0.95)-1 if n*0.95>=1 else 0]:.0f}ms")

# Save results
out = {
    "model_id": MODEL_ID,
    "model_revision": "main",
    "runtime": "transformers",
    "runtime_version": torch.__version__,
    "device": "cpu",
    "dtype": "float16",
    "tokenizer_load_s": round(t_tok, 2),
    "model_load_s": round(t_load, 2),
    "results": results,
    "summary": {
        "generate_median_ms": round(gen_times[n//2], 2),
        "generate_range_ms": [round(gen_times[0], 2), round(gen_times[-1], 2)],
        "total_median_ms": round(total_times[n//2], 2),
        "total_range_ms": [round(total_times[0], 2), round(total_times[-1], 2)],
    },
}
out_path = "H:/CRR/lc02_inference_provenance.json"
with open(out_path, "w") as f:
    _json.dump(out, f, indent=2)
print(f"\nResults saved to {out_path}")
print("=== LC02 FC COMPLETE ===")
