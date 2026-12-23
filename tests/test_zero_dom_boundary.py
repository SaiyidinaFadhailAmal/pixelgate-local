"""Static & boundary anti-cheat audit ensuring agent/ obeys Track 02 zero-DOM rules."""

from pathlib import Path

from verifier.check_run import audit_agent_boundary

ROOT = Path(__file__).resolve().parent.parent


def test_agent_has_zero_dom_ocr_or_audit_violations() -> None:
    result = audit_agent_boundary(ROOT / "agent")
    assert result["agent_dom_imports"] == 0, f"Forbidden DOM imports: {result['dom_violations']}"
    assert result["agent_ocr_imports"] == 0, f"Forbidden OCR imports: {result['ocr_violations']}"
    assert result["agent_audit_api_refs"] == 0, f"Forbidden audit API refs: {result['audit_violations']}"
    assert result["passed"] is True


def test_boundary_audit_catches_injected_playwright_or_ocr_cheat(tmp_path: Path) -> None:
    cheat_file = tmp_path / "bad_agent.py"
    cheat_file.write_text(
        "import playwright\nimport pytesseract\nURL = 'http://127.0.0.1:5175/api/audit/state'\n",
        encoding="utf-8",
    )
    result = audit_agent_boundary(tmp_path)
    assert result["passed"] is False
    assert result["agent_dom_imports"] == 1
    assert result["agent_ocr_imports"] == 1
    assert result["agent_audit_api_refs"] == 1


def test_agent_core_has_no_scenario_id_or_distractor_hardcodes() -> None:
    """Ensure core agent logic is 100% scenario-agnostic (no branching on scenario IDs or distractor words)."""
    import ast

    forbidden_literals = {
        "L1_original",
        "L2_mirrored",
        "L3_rearranged",
        "T1_missing",
        "T2_duplicate",
        "H1_stress",
        "G1_native_tkinter",
        "patch",
    }
    for py_file in (ROOT / "agent").rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                assert node.value not in forbidden_literals, (
                    f"Core agent file {py_file.name} contains scenario/distractor hardcode: {node.value!r}"
                )
