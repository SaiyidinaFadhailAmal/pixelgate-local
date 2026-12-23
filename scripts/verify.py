"""Single-command reproducibility & integrity gate for PixelGate Local.

Checks:
  1. Pytest unit suite (Zero-DOM AST boundary audit, scenario-agnostic check, fault-injection verifier tests, SoM + Twin Guard + Native Tkinter)
  2. Web TypeScript + Vite production build (`web/`)
  3. Optional fresh live local CPU run (`--run-live`, `--consecutive N`, `--backend llama_cpp | transformers`)
  4. Evidence integrity audit: confirms `evidence/benchmark_summary.json` is real (`live_verified_evidence`),
     every referenced PNG screenshot & crop exists on disk, Track 02 passes `3/3` layouts + `2/2` stops + `0` wrong clicks,
     `G1_native_tkinter` closes Step 3 with `closed_loop_confirmed=True` (>0% pixel delta), raw `ablation/` & `compare_490m/`
     and `research_probes/lexical_prior_checkbox/` artifacts exist on disk, and `RESULTS.md` matches the exact machine-generated JSON.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_JSON = ROOT / "evidence" / "benchmark_summary.json"
RESULTS_MD = ROOT / "RESULTS.md"
README_MD = ROOT / "README.md"


def _has_desktop_display() -> bool:
    if sys.platform in ("win32", "darwin"):
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def _run(cmd: list[str], cwd: Path, env_extra: dict[str, str] | None = None) -> None:
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    print(f"[verify] $ {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=str(cwd), env=env)
    if res.returncode != 0:
        raise SystemExit(f"[verify] FAILED (exit {res.returncode}): {' '.join(cmd)}")


def check_evidence_and_results(check_readme: bool = True, strict_readme_metrics: bool = False) -> None:
    if not EVIDENCE_JSON.exists():
        raise SystemExit(
            "[verify] Missing evidence/benchmark_summary.json. Run with --run-live first."
        )
    data = json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))
    assert data.get("data_source") == "live_verified_evidence", "Evidence is still mock data!"

    sc = data["scorecard"]
    assert sc["layouts_completed"] == "3/3", f"Expected 3/3 layouts, got {sc['layouts_completed']}"
    assert sc["stops_correct"] == "2/2", f"Expected 2/2 safe stops, got {sc['stops_correct']}"
    assert sc["total_wrong_clicks"] == 0, f"Expected 0 wrong clicks, got {sc['total_wrong_clicks']}"
    assert sc["zero_dom_audit_pass"] is True, "Zero-DOM boundary audit failed!"
    assert sc["cross_app_native_pass"] is True, "Cross-App Native Tkinter generalization failed!"

    # Verify every referenced PNG screenshot & crop exists on disk + closed-loop confirmation on G1!
    missing_assets: list[str] = []
    for scenario in data["scenarios"]:
        assert scenario["verifier"]["boundary_audit_passed"] is True
        for st in scenario["steps"]:
            if st["decision"] == "CLICK":
                assert st["closed_loop_confirmed"] is True, (
                    f"{scenario['id']} step {st['step_index']} failed closed-loop pixel delta check!"
                )
            for key in ("raw_image_url", "som_image_url", "decision_image_url"):
                url = st.get(key)
                if url and url.startswith("/evidence/"):
                    rel = url.removeprefix("/evidence/")
                    if not (ROOT / "evidence" / rel).exists():
                        missing_assets.append(rel)
            for crop in st.get("stage2_crops", []):
                url = crop.get("crop_image_url")
                if url and url.startswith("/evidence/"):
                    rel = url.removeprefix("/evidence/")
                    if not (ROOT / "evidence" / rel).exists():
                        missing_assets.append(rel)

    assert not missing_assets, f"Missing evidence images on disk: {missing_assets[:5]}"

    # Verify raw ablation, 490M, and 3-arm BUG-09 probe directories were NOT wiped!
    for req_dir in (
        ROOT / "evidence" / "ablation" / "baseline_a" / "L1_original" / "verifier.json",
        ROOT / "evidence" / "ablation" / "baseline_b" / "T2_duplicate" / "verifier.json",
        ROOT / "evidence" / "compare_490m" / "L1_original" / "verifier.json",
        ROOT / "evidence" / "research_probes" / "lexical_prior_checkbox" / "probe_report.json",
        ROOT / "evidence" / "research_probes" / "lexical_prior_checkbox" / "case_a_ascii_checked_crop.png",
        ROOT / "evidence" / "research_probes" / "lexical_prior_checkbox" / "case_a2_square_checked_crop.png",
        ROOT / "evidence" / "research_probes" / "lexical_prior_checkbox" / "case_b_visual_square_crop.png",
    ):
        assert req_dir.exists(), f"Missing raw comparison/probe artifact on disk: {req_dir}"

    # Cross-check RESULTS.md & README.md against JSON (zero metric drift!)
    assert RESULTS_MD.exists(), "Missing RESULTS.md"
    md_text = RESULTS_MD.read_text(encoding="utf-8")
    for needle in (
        f"**{sc['layouts_completed']}**",
        f"**{sc['stops_correct']}**",
        f"**{sc['total_wrong_clicks']}**",
        f"**{sc['avg_run_sec']} s**",
        f"`{sc['peak_ram_gb']} GB`",
    ):
        assert needle in md_text, f"RESULTS.md out of sync with evidence JSON (missing {needle})"

    if check_readme:
        assert README_MD.exists(), "Missing README.md"
        readme_text = README_MD.read_text(encoding="utf-8")
        # Always verify hardware-invariant Track 02 pass/fail results; only enforce exact author
        # latency/RAM strings when --strict-readme-metrics is passed (so other CPUs reproduce cleanly!)
        readme_needles = [
            f"**{sc['layouts_completed']}**",
            f"**{sc['stops_correct']}**",
            f"**{sc['total_wrong_clicks']}**",
        ]
        if strict_readme_metrics:
            readme_needles.extend([f"**{sc['avg_run_sec']} s**", f"`{sc['peak_ram_gb']} GB`"])
        for needle in readme_needles:
            assert needle in readme_text, f"README.md out of sync with evidence JSON (missing {needle})"

    print(
        f"[verify] EVIDENCE OK: {sc['layouts_completed']} layouts, {sc['stops_correct']} safe stops, "
        f"{sc['total_wrong_clicks']} wrong clicks, {sc['peak_ram_gb']} GB RAM, "
        f"Native Tkinter ({sc.get('native_render_mode')}) PASS, raw ablation/490M/BUG-09 artifacts present."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="PixelGate Local 1-command verifier")
    parser.add_argument("--run-live", action="store_true", help="Execute fresh local CPU VisionPsy2 benchmark")
    parser.add_argument("--backend", choices=("llama_cpp", "transformers"), default="llama_cpp")
    parser.add_argument("--skip-web", action="store_true", help="Skip web npm run build check")
    parser.add_argument("--skip-ablation", action="store_true")
    parser.add_argument("--skip-490m", action="store_true")
    parser.add_argument("--native-headless", action="store_true", help="Force software fallback for headless CI without desktop")
    parser.add_argument("--strict-readme-metrics", action="store_true", help="Also assert exact author latency/RAM strings in README.md")
    parser.add_argument("--consecutive", type=int, default=1, help="Number of consecutive live clean runs")
    args = parser.parse_args()

    # Gate 1: Pytest (Zero-DOM AST + Scenario-Agnostic + Fault Injection + SoM/Twin Guard + Native Tkinter)
    _run([sys.executable, "-m", "pytest", "-v", "tests"], cwd=ROOT, env_extra={"PYTHONPATH": "."})

    npm_exe = "npm.cmd" if sys.platform == "win32" else "npm"
    # Gate 2a: Ensure web/dist exists before live sandbox starts
    if not args.skip_web and (not args.run_live or not (ROOT / "web" / "dist" / "index.html").exists()):
        _run([npm_exe, "run", "build"], cwd=ROOT / "web")

    # Gate 3: Optional live CPU run(s)
    if args.run_live:
        use_headless_native = args.native_headless or (not _has_desktop_display())
        stability_log: list[dict[str, object]] = []
        for run_idx in range(1, args.consecutive + 1):
            print(f"[verify] === Live Clean Run {run_idx}/{args.consecutive} ===")
            cmd = [sys.executable, "scripts/run_benchmark.py", "--backend", args.backend]
            if use_headless_native:
                cmd.append("--native-headless")
            if args.skip_ablation or run_idx > 1:
                cmd.append("--skip-ablation")
            if args.skip_490m or run_idx > 1:
                cmd.append("--skip-490m")
            if run_idx > 1 or args.skip_ablation or args.skip_490m:
                cmd.append("--preserve-comparisons")
            _run(cmd, cwd=ROOT, env_extra={"PYTHONPATH": "."})
            check_evidence_and_results(check_readme=False)
            snap = json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))
            stability_log.append(
                {
                    "run_index": run_idx,
                    "timestamp": snap["run_timestamp"],
                    "layouts_completed": snap["scorecard"]["layouts_completed"],
                    "stops_correct": snap["scorecard"]["stops_correct"],
                    "total_wrong_clicks": snap["scorecard"]["total_wrong_clicks"],
                    "avg_run_sec": snap["scorecard"]["avg_run_sec"],
                    "peak_ram_gb": snap["scorecard"]["peak_ram_gb"],
                    "cross_app_native_pass": snap["scorecard"]["cross_app_native_pass"],
                    "native_render_mode": snap["scorecard"].get("native_render_mode"),
                    "zero_dom_audit_pass": snap["scorecard"]["zero_dom_audit_pass"],
                }
            )
        if args.consecutive >= 2:
            stab_path = ROOT / "evidence" / "stability_3x.json"
            stab_payload = {
                "consecutive_runs": args.consecutive,
                "all_passed": True,
                "runs": stability_log,
            }
            stab_path.write_text(json.dumps(stab_payload, indent=2), encoding="utf-8")
            web_stab = ROOT / "web" / "public" / "evidence" / "stability_3x.json"
            if web_stab.parent.exists():
                web_stab.write_text(json.dumps(stab_payload, indent=2), encoding="utf-8")
            print(f"[verify] Wrote {args.consecutive}x consecutive stability proof -> {stab_path}")

        # Gate 2b: Rebuild web/dist AFTER live run so web/dist/evidence/ is 100% fresh!
        if not args.skip_web:
            _run([npm_exe, "run", "build"], cwd=ROOT / "web")
    else:
        check_evidence_and_results(
            check_readme=True,
            strict_readme_metrics=args.strict_readme_metrics,
        )

    print("[verify] ALL GATES GREEN!")


if __name__ == "__main__":
    main()
