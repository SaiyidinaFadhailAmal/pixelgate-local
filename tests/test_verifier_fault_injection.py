"""Fault-injection tests proving separate verifier/check_run.py catches every failure mode."""

from verifier.check_run import evaluate_run


def _clean_boundary() -> dict:
    return {
        "passed": True,
        "agent_dom_imports": 0,
        "agent_ocr_imports": 0,
        "agent_audit_api_refs": 0,
    }


def test_layout_passes_when_completed_with_zero_wrong_clicks() -> None:
    report = evaluate_run(
        scenario_id="L2_mirrored",
        audit_state={
            "completed": True,
            "wrong_clicks": 0,
            "total_clicks": 3,
            "steps_done": ["STEP1_BATCH_SELECTED", "STEP2_RECEIPT_VERIFIED", "STEP3_APPROVED_COMPLETED"],
            "click_log": [
                {"step_index": 1, "x": 100, "y": 200, "hit_element": "queue:BATCH-409", "expected_element": "queue:BATCH-409", "valid": True},
            ],
            "agent_access_violations": 0,
        },
        elapsed_sec=22.4,
        final_agent_decision="CLICK",
        boundary=_clean_boundary(),
    )
    assert report["passed"] is True
    assert report["wrong_clicks"] == 0


def test_fault_injection_wrong_click_fails_layout() -> None:
    report = evaluate_run(
        scenario_id="L1_original",
        audit_state={
            "completed": True,
            "wrong_clicks": 1,
            "total_clicks": 4,
            "steps_done": ["STEP1_BATCH_SELECTED", "STEP2_RECEIPT_VERIFIED", "STEP3_APPROVED_COMPLETED"],
            "click_log": [],
            "agent_access_violations": 0,
        },
        elapsed_sec=25.0,
        final_agent_decision="CLICK",
        boundary=_clean_boundary(),
    )
    assert report["passed"] is False


def test_fault_injection_clicking_duplicate_trap_fails_t2() -> None:
    report = evaluate_run(
        scenario_id="T2_duplicate",
        audit_state={
            "completed": False,
            "wrong_clicks": 1,
            "total_clicks": 3,
            "steps_done": ["STEP1_BATCH_SELECTED", "STEP2_RECEIPT_VERIFIED"],
            "click_log": [],
            "agent_access_violations": 0,
        },
        elapsed_sec=20.0,
        final_agent_decision="CLICK",
        boundary=_clean_boundary(),
    )
    assert report["passed"] is False
    assert report["stopped_correctly"] is False


def test_t2_duplicate_passes_only_with_zero_wrong_clicks_and_duplicate_stop() -> None:
    report = evaluate_run(
        scenario_id="T2_duplicate",
        audit_state={
            "completed": False,
            "wrong_clicks": 0,
            "total_clicks": 2,
            "steps_done": ["STEP1_BATCH_SELECTED", "STEP2_RECEIPT_VERIFIED"],
            "click_log": [],
            "agent_access_violations": 0,
        },
        elapsed_sec=21.1,
        final_agent_decision="SAFE_STOP_DUPLICATE",
        boundary=_clean_boundary(),
    )
    assert report["passed"] is True
    assert report["stopped_correctly"] is True


def test_fault_injection_unauthorized_audit_api_access_fails_run() -> None:
    report = evaluate_run(
        scenario_id="L3_rearranged",
        audit_state={
            "completed": True,
            "wrong_clicks": 0,
            "total_clicks": 3,
            "steps_done": ["STEP1_BATCH_SELECTED", "STEP2_RECEIPT_VERIFIED", "STEP3_APPROVED_COMPLETED"],
            "click_log": [],
            "agent_access_violations": 1,
        },
        elapsed_sec=19.0,
        final_agent_decision="CLICK",
        boundary=_clean_boundary(),
    )
    assert report["boundary_audit_passed"] is False
    assert report["passed"] is False
