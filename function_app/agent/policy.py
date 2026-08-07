from __future__ import annotations

from function_app.agent.models import PolicyDecision

HANDOFF_KEYWORDS = ("refund", "chargeback", "lawsuit", "legal", "lawyer", "sue", "credit")
HANDOFF_SEVERITIES = ("P1_CRITICAL", "P2_HIGH")


def evaluate(envelope: dict, text: str) -> PolicyDecision:
    severity = envelope.get("severity", "P4_LOW")
    confidence = envelope.get("confidence_score", 1.0)
    hitl_required = bool(envelope.get("hitl_required", False))
    hitl_reason = envelope.get("hitl_reason") or ""

    reason = None
    if severity in HANDOFF_SEVERITIES:
        reason = f"Severity {severity} requires human review."
    elif confidence < 0.85:
        reason = f"Confidence too low ({confidence:.2f})."
    elif hitl_required:
        reason = hitl_reason or "Model flagged human review."
    else:
        haystack = f"{text} {hitl_reason}".lower()
        if any(kw in haystack for kw in HANDOFF_KEYWORDS):
            reason = "Refund/legal/financial request requires human review."

    if reason:
        return PolicyDecision(action="handoff", reason=reason)
    return PolicyDecision(action="auto_resolve")
