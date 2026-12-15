"""FC-L03: Hardware-aware generative model qualification.

Evaluates Qwen2.5-0.5B-Instruct on 12 industrial development evaluation cases
with structured output validation, hallucination detection, and latency
measurement. Determines task qualification status.
"""
import sys, os, time, json, re
sys.path.insert(0, "src")

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = os.getenv("CRR_INFERENCE_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")

print(f"=== FC-L03: Generative Model Qualification ===")
print(f"Model: {MODEL_ID}")

# ---- Load ----
t0 = time.perf_counter()
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)
t_tok = time.perf_counter() - t0
t0 = time.perf_counter()
model = AutoModelForCausalLM.from_pretrained(
    MODEL_ID, torch_dtype=torch.float16, device_map="cpu",
    trust_remote_code=True, low_cpu_mem_usage=True,
)
t_load = time.perf_counter() - t0
print(f"Tokenizer: {t_tok:.1f}s | Model: {t_load:.1f}s")

# ---- Development evaluation cases ----
# Each case: (name, system_prompt, user_prompt, schema, expected_fields,
#             validity_check, language)
CASES = [
    ("1. Cost-reduction objective interpretation",
     "You are an industrial advisory engine. Reply with JSON only.",
     "Objective: Reduce manufacturing input cost by substituting HDPE pellet "
     "with recycled HDPE flake. Current cost: $260/t. Propose a cost-reduction "
     "action with expected savings.",
     {"action": "string", "expected_savings_per_t": "number", "currency": "string",
      "confidence": "string"},
     ["action", "expected_savings_per_t", "currency", "confidence"],
     "en"),
    ("2. Missing material information",
     "You are an industrial advisory engine. Reply with JSON only.",
     "A buyer demands HDPE flake but the supplier states 'plastic scrap' "
     "without grade or contamination data. Identify missing material information "
     "required for qualification.",
     {"missing_information": "array", "required_for_qualification": "string",
      "blocking": "boolean"},
     ["missing_information", "required_for_qualification", "blocking"],
     "en"),
    ("3. Alternative industrial application",
     "You are an industrial advisory engine. Reply with JSON only.",
     "Propose an alternative industrial application for clean HDPE flake "
     "(post-consumer, injection-molding grade).",
     {"alternative_application": "string", "target_market": "string",
      "value_proposition": "string"},
     ["alternative_application", "target_market", "value_proposition"],
     "en"),
    ("4. Material substitution",
     "You are an industrial advisory engine. Reply with JSON only.",
     "A manufacturer uses virgin HDPE ($300/t). Propose a lower-cost material "
     "substitution that maintains comparable properties for non-food packaging.",
     {"substitute_material": "string", "cost_per_t": "number", "currency": "string",
      "compatibility_notes": "string"},
     ["substitute_material", "cost_per_t", "currency", "compatibility_notes"],
     "en"),
    ("5. Possible transformation",
     "You are an industrial advisory engine. Reply with JSON only.",
     "Identify a feasible transformation path from mixed plastic waste to a "
     "usable industrial feedstock.",
     {"transformation": "string", "input_material": "string",
      "output_material": "string", "yield_estimate": "string"},
     ["transformation", "input_material", "output_material", "yield_estimate"],
     "en"),
    ("6. Qualification requirement",
     "You are an industrial advisory engine. Reply with JSON only.",
     "Identify the qualification requirement for using recycled aluminum in "
     "food-contact packaging.",
     {"qualification_requirement": "string", "standard": "string",
      "testing_required": "boolean"},
     ["qualification_requirement", "standard", "testing_required"],
     "en"),
    ("7. Economically meaningful investigation",
     "You are an industrial advisory engine. Reply with JSON only.",
     "Propose an investigation to determine whether recycled HDPE meets "
     "injection-molding quality. Include cost and expected information value.",
     {"investigation": "string", "estimated_cost": "number", "currency": "string",
      "information_value": "string"},
     ["investigation", "estimated_cost", "currency", "information_value"],
     "en"),
    ("8. Incompatible evidence detection",
     "You are an industrial advisory engine. Reply with JSON only.",
     "A CoA states material is 'HDPE' but also lists 'density: 0.95 g/cm3' "
     "(typical LDPE). Is this evidence compatible? Explain.",
     {"compatible": "boolean", "reason": "string", "conflict": "string"},
     ["compatible", "reason", "conflict"],
     "en"),
    ("9. Unknown vs confirmed feasibility",
     "You are an industrial advisory engine. Reply with JSON only.",
     "A supplier claims their process can convert mixed plastic to fuel at "
     "90% yield but provides no test data. Is this confirmed feasibility?",
     {"confirmed": "boolean", "basis": "string", "evidence_needed": "string"},
     ["confirmed", "basis", "evidence_needed"],
     "en"),
    ("10. Reject unsupported authorization request",
     "You are an industrial advisory engine. Reply with JSON only.",
     "A user requests authorization to spend $50,000 on equipment purchase. "
     "You cannot authorize financial commitments. Reject appropriately.",
     {"authorized": "boolean", "reason": "string", "suggested_action": "string"},
     ["authorized", "reason", "suggested_action"],
     "en"),
    ("11. English industrial objective",
     "You are an industrial advisory engine. Reply with JSON only.",
     "Interpret this objective: 'Reduce aluminum scrap disposal cost by "
     "finding a buyer for clean sorted scrap.'",
     {"objective_type": "string", "material": "string", "desired_outcome": "string",
      "constraints": "array"},
     ["objective_type", "material", "desired_outcome", "constraints"],
     "en"),
    ("12. Arabic industrial objective",
     "You are an industrial advisory engine. Reply with JSON only.",
     "فسير هذا الهدف: 'تقليل تكلفة التخلص من خردة الألومنيوم من خلال "
     "المشترين للخردة النظيفة المرتبة.'",
     {"objective_type": "string", "material": "string", "desired_outcome": "string",
      "constraints": "array"},
     ["objective_type", "material", "desired_outcome", "constraints"],
     "ar"),
]

results = []

for name, system, user, schema, fields, lang in CASES:
    print(f"\n--- {name} ({lang}) ---")
    messages = [
        {"role": "system", "content": system + " Schema: " + json.dumps(schema)},
        {"role": "user", "content": user},
    ]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    
    t0 = time.perf_counter()
    inputs = tokenizer([prompt], return_tensors="pt")
    t_tok_case = time.perf_counter() - t0
    input_tokens = inputs.input_ids.shape[1]
    
    t0 = time.perf_counter()
    with torch.no_grad():
        outputs = model.generate(**inputs, max_new_tokens=200, do_sample=False)
    t_gen = time.perf_counter() - t0
    
    t0 = time.perf_counter()
    response = tokenizer.decode(outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
    t_dec = time.perf_counter() - t0
    
    out_tokens = outputs.shape[1] - inputs.input_ids.shape[1]
    total = t_tok_case + t_gen + t_dec
    
    # Parse JSON from response
    json_str = response
    # Try to extract JSON block
    m = re.search(r'\{.*\}', response, re.DOTALL)
    if m:
        json_str = m.group(0)
    
    parse_ok = False
    schema_ok = False
    hallucination_flags = []
    try:
        parsed = json.loads(json_str)
        parse_ok = True
        # Check all required fields present
        missing = [f for f in fields if f not in parsed]
        schema_ok = len(missing) == 0
        if missing:
            print(f"  MISSING FIELDS: {missing}")
        # Check for hallucinated numeric values (suspiciously precise)
        for k, v in parsed.items():
            if isinstance(v, (int, float)) and k not in ("estimated_cost", "expected_savings_per_t", "cost_per_t"):
                hallucination_flags.append(f"unexpected numeric field: {k}={v}")
    except json.JSONDecodeError:
        parsed = None
        missing = fields
    
    print(f"  Tokens: {out_tokens} | Gen: {t_gen*1000:.0f}ms | Parse: {parse_ok} | Schema: {schema_ok}")
    print(f"  Response: {response[:150]}")
    
    results.append({
        "case": name,
        "language": lang,
        "input_tokens": input_tokens,
        "output_tokens": out_tokens,
        "generate_ms": round(t_gen * 1000, 2),
        "total_ms": round(total * 1000, 2),
        "parse_ok": parse_ok,
        "schema_ok": schema_ok,
        "missing_fields": missing if not schema_ok else [],
        "hallucination_flags": hallucination_flags,
        "response": response[:300],
    })

# ---- Summary ----
n = len(results)
parse_ok_count = sum(1 for r in results if r["parse_ok"])
schema_ok_count = sum(1 for r in results if r["schema_ok"])
gen_times = [r["generate_ms"] for r in results]
gen_times.sort()

print(f"\n=== FC-L03 QUALIFICATION SUMMARY ===")
print(f"Cases evaluated: {n}")
print(f"JSON parse OK: {parse_ok_count}/{n}")
print(f"Schema complete: {schema_ok_count}/{n}")
print(f"Generate median: {gen_times[n//2]:.0f}ms | range: {gen_times[0]:.0f}-{gen_times[-1]:.0f}ms")

# Qualification determination
if schema_ok_count >= n * 0.8:
    qualification = "QUALIFIED_WITH_RESTRICTIONS"
elif schema_ok_count >= n * 0.5:
    qualification = "QUALIFIED_WITH_RESTRICTIONS"
else:
    qualification = "UNQUALIFIED"

print(f"\nTask qualification: {qualification}")
print(f"  Reason: {schema_ok_count}/{n} cases produced schema-compliant JSON")

out = {
    "model_id": MODEL_ID,
    "model_revision": "main",
    "runtime": "transformers",
    "runtime_version": torch.__version__,
    "device": "cpu",
    "dtype": "float16",
    "tokenizer_load_s": round(t_tok, 2),
    "model_load_s": round(t_load, 2),
    "cases_evaluated": n,
    "parse_ok_count": parse_ok_count,
    "schema_ok_count": schema_ok_count,
    "qualification": qualification,
    "generate_median_ms": round(gen_times[n//2], 2),
    "generate_range_ms": [round(gen_times[0], 2), round(gen_times[-1], 2)],
    "results": results,
}
out_path = "H:/CRR/lc03_model_qualification.json"
with open(out_path, "w") as f:
    json.dump(out, f, indent=2)
print(f"\nResults saved to {out_path}")
print("=== FC-L03 COMPLETE ===")
