from function_app.agent.policy import evaluate


def test_p1_handoff():
    d = evaluate({"severity": "P1_CRITICAL", "confidence_score": 0.98, "hitl_required": False, "category": "API_Outage"}, "outage")
    assert d.action == "handoff"
    assert d.reason


def test_low_confidence_handoff():
    d = evaluate({"severity": "P4_LOW", "confidence_score": 0.5, "hitl_required": False}, "hi")
    assert d.action == "handoff"


def test_hitl_flag_handoff():
    d = evaluate({"severity": "P4_LOW", "confidence_score": 0.99, "hitl_required": True, "hitl_reason": "anger"}, "hi")
    assert d.action == "handoff"


def test_refund_keyword_handoff():
    d = evaluate({"severity": "P4_LOW", "confidence_score": 0.99, "hitl_required": False}, "i want a refund please")
    assert d.action == "handoff"


def test_safe_case_auto_resolve():
    d = evaluate({"severity": "P4_LOW", "confidence_score": 0.99, "hitl_required": False, "category": "General_Bug"}, "where are the docs")
    assert d.action == "auto_resolve"


def test_missing_fields_default_safe():
    d = evaluate({}, "hi")
    assert d.action == "auto_resolve"
