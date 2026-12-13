"""Versioned candidate vocabularies for choice questions (CP13-CP18, CP24-CP29).

Vocabularies are derived from the pinned CRR knowledge revision; they are versioned
with it and never extended silently. Ambiguous labels keep both entries with
disambiguating glosses — the model (or human) sees the ambiguity, not a repaired
classification.
"""

from __future__ import annotations

from crr.knowledge import knowledge_revision

VOCABULARY_VERSION = knowledge_revision

_MATERIAL_CLASS: dict[str, str] = {
    "polymer": "plastics/polymers (e.g. HDPE, LDPE, PET, PP)",
    "metal": "metals (e.g. aluminium, steel, copper)",
    "paper_cardboard": "paper and cardboard",
    "unknown": "cannot be determined from the declared text (abstain)",
}

_ORIGIN: dict[str, str] = {
    "industrial": "industrial/process origin",
    "post_consumer": "post-consumer origin",
    "mixed": "mixed origin",
    "unknown": "cannot be determined from the declared text (abstain)",
}

_CONDITION: dict[str, str] = {
    "clean_sorted": "clean and sorted",
    "contaminated": "contaminated",
    "mixed_condition": "mixed condition",
    "unknown": "cannot be determined from the declared text (abstain)",
}

_EVIDENCE_TRIAGE: dict[str, str] = {
    "supports": "evidence supports the claim",
    "contradicts": "evidence contradicts the claim",
    "insufficient": "insufficient evidence",
    "needs_review": "route to human review (ambiguity or conflict)",
}

_EXCEPTION_PRIORITY: dict[str, str] = {
    "low": "low priority",
    "medium": "medium priority",
    "high": "high priority",
    "escalate": "escalate to human review (never auto-resolve)",
}

_COMPATIBILITY: dict[str, str] = {
    "possibly_compatible": "possibly compatible (advisory only)",
    "not_compatible": "not compatible (advisory only)",
    "insufficient_information": "insufficient information (unknown blocks)",
}

_DEMAND_INTENT: dict[str, str] = {
    "buy": "wants to buy",
    "sell": "wants to sell",
    "transform": "wants a transformation service",
    "unclear": "unclear (exact quantities/prices are parsed deterministically only)",
}

_CAPABILITY_INTENT: dict[str, str] = {
    "stated": "capability explicitly stated (no machinery/permits inferred)",
    "partial": "partially stated",
    "unclear": "unclear (no capacity/permits/readiness inferred)",
}

_DISCOVERY_FOCUS: dict[str, str] = {
    "materials": "focus discovery on candidate materials",
    "applications": "focus discovery on candidate applications",
    "transformations": "focus discovery on transformation routes",
    "blockers": "focus discovery on unresolved blockers",
    "economics": "focus discovery on economic scenarios",
    "all": "balanced focus (advisory only)",
    "unknown": "cannot be determined (abstain)",
}

_INVERSE_MATERIAL: dict[str, str] = {
    "polymer": "polymer feedstock could produce the target (advisory)",
    "metal": "metal feedstock could produce the target (advisory)",
    "paper_cardboard": "paper/cardboard feedstock could produce the target (advisory)",
    "agri_byproduct": "agricultural by-product feedstock could produce the target (advisory)",
    "unknown": "cannot be determined from declared text (abstain)",
}

_BLOCKER_TYPE: dict[str, str] = {
    "qualification": "qualification/scope gap",
    "evidence": "missing or inapplicable evidence",
    "economics": "economic bound or missing scenario input",
    "capacity": "capacity/allocation constraint",
    "scope": "out-of-scope or cross-tenant request",
    "unknown": "unclassified (route to human review)",
}

_REGISTRY: dict[str, dict[str, dict[str, str]]] = {
    "discovery_focus": _DISCOVERY_FOCUS,
    "inverse_material": _INVERSE_MATERIAL,
    "blocker_type": _BLOCKER_TYPE,
    "material_classification": _MATERIAL_CLASS,
    "origin_classification": _ORIGIN,
    "condition_classification": _CONDITION,
    "evidence_triage": _EVIDENCE_TRIAGE,
    "exception_priority": _EXCEPTION_PRIORITY,
    "compatibility_advisory": _COMPATIBILITY,
    "demand_intent": _DEMAND_INTENT,
    "capability_intent": _CAPABILITY_INTENT,
}


def vocabulary_for(source: str, question: str) -> dict[str, str]:
    """Return the versioned candidate vocabulary for a question.

    `source` names the vocabulary family (matching `TaskSpec.candidate_vocabulary`);
    unknown families fail closed rather than returning free text.
    """
    family = _REGISTRY.get(source)
    if family is None:
        raise KeyError(
            f"Unknown versioned candidate vocabulary {source!r} (rev {VOCABULARY_VERSION})."
        )
    return dict(family)
