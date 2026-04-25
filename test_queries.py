"""test_queries.py — Adversarial test suite for the RAG pipeline.

Runs without Ollama (uses the StubLLM). Validates:
  - Intent classification hits the right route for known queries
  - Retrieval returns the expected products
  - Exact spec queries produce deterministic answers (no LLM hallucination)

    python tests/test_queries.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Allow running from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

# Force stub LLM for tests
os.environ["LLM_BACKEND"] = "stub"

from api.intent import Intent, classify
from api.rag import RAGEngine


# ─── Intent classification tests ─────────────────────────────────────────────
INTENT_CASES = [
    # (query, expected_intent, expected_product_mentioned)
    ("What's the pour point of YOTTA 15000?", Intent.EXACT_SPEC, True),
    ("What is the flash point of LEAD MEGA 7000?", Intent.EXACT_SPEC, True),
    ("Compare MEGA 7000 vs GIGA 10000", Intent.COMPARE, True),
    ("What's the difference between EXA 10000 and PETA 10000?", Intent.COMPARE, True),
    ("Which oil should I use for my diesel truck?", Intent.RECOMMEND, False),
    ("Recommend an oil for API CK-4 heavy duty", Intent.RECOMMEND, False),
    ("What is Lead Petroleum?", Intent.GENERAL, False),
    ("What certifications do you have?", Intent.GENERAL, False),
]


def test_intents() -> int:
    passed = failed = 0
    print("\n=== Intent classification ===\n")
    for query, expected_intent, expect_product in INTENT_CASES:
        result = classify(query)
        ok_intent = result.intent == expected_intent
        ok_product = bool(result.products_mentioned) == expect_product
        status = "✓" if ok_intent and ok_product else "✗"
        print(f"  {status} [{result.intent.value:12s}] {query}")
        if not (ok_intent and ok_product):
            print(f"      expected intent={expected_intent.value}, got {result.intent.value}")
            print(f"      products_mentioned={result.products_mentioned}")
            failed += 1
        else:
            passed += 1
    print(f"\n  Passed: {passed}/{passed + failed}")
    return failed


# ─── Retrieval tests ─────────────────────────────────────────────────────────
RETRIEVAL_CASES = [
    # (query, must_include_substring)
    ("oil for diesel engines", "YOTTA"),
    ("motorcycle oil", "ZETTA 4T"),
    ("brake fluid", "BRAKE"),
    ("coolant", "COOLANT"),
    ("grease", "YOCTO"),
    ("hydraulic", "HYPICO"),
]


def test_retrieval() -> int:
    try:
        engine = RAGEngine()
    except Exception as e:
        print(f"\n⚠️  Cannot run retrieval tests: {e}")
        print("   Run `python scripts/ingest.py` first.")
        return 1

    passed = failed = 0
    print("\n=== Retrieval ===\n")
    for query, must_include in RETRIEVAL_CASES:
        hits = engine.retriever.search(query, k=5)
        names = [h["name"] for h in hits]
        ok = any(must_include in n for n in names)
        status = "✓" if ok else "✗"
        top = names[0] if names else "(no hits)"
        print(f"  {status} query='{query}' → top: {top}")
        if not ok:
            print(f"      expected to include '{must_include}', got {names}")
            failed += 1
        else:
            passed += 1
    print(f"\n  Passed: {passed}/{passed + failed}")
    return failed


# ─── Guardrail test: exact spec queries should never hallucinate numbers ─────
def test_guardrails() -> int:
    try:
        engine = RAGEngine()
    except Exception as e:
        print(f"\n⚠️  Cannot run guardrail tests: {e}")
        return 1

    print("\n=== Guardrails ===\n")
    passed = failed = 0

    # Case: exact spec query for a product that has NO manual specs curated.
    # Should not hallucinate; should direct user to catalogue page.
    query = "What's the pour point of LEAD YOTTA 15000?"
    answer = engine.answer(query)
    has_page_ref = "page" in answer.text.lower()
    ok = has_page_ref
    status = "✓" if ok else "✗"
    print(f"  {status} unresolved spec query cites page ref")
    print(f"      answer: {answer.text[:120]}...")
    if not ok:
        failed += 1
    else:
        passed += 1

    print(f"\n  Passed: {passed}/{passed + failed}")
    return failed


# ─── Main ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    total_fail = 0
    total_fail += test_intents()
    total_fail += test_retrieval()
    total_fail += test_guardrails()

    if total_fail:
        print(f"\n❌  {total_fail} test(s) failed.\n")
        sys.exit(1)
    print("\n✅  All tests passed.\n")
    sys.exit(0)
