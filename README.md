<div align="center">

# PixelGate Local

**Zero-DOM local Computer-Use agent powered by QVAC VisionPsy2-850M on CPU**  
*Sees raw pixels via pure-pixel Set-of-Mark. Verifies every target twice on lossless `256px` crops. Stops safely before guessing.*

[![Track](https://img.shields.io/badge/VisionPsy_Hackathon-Track_02_·_Computer_Use-121110?style=flat-square)](https://dorahacks.io/hackathon/visionpsy/detail)
[![Model](https://img.shields.io/badge/QVAC-VisionPsy2--850M--GGUF_(CPU)-2f6b45?style=flat-square)](https://huggingface.co/qvac/VisionPsy2-850M-GGUF)
[![Results](https://img.shields.io/badge/3x_Clean_Runs-21%2F21_PASS_·_0_Wrong_Clicks-2f6b45?style=flat-square)](RESULTS.md)
[![Live Replay](https://img.shields.io/badge/Live_Replay_Lab-pixelgate--local.vercel.app-ffb020?style=flat-square&labelColor=121110)](https://pixelgate-local.vercel.app)
[![Demo Video](https://img.shields.io/badge/Demo_Video-1%3A43_YouTube-a3241a?style=flat-square&logo=youtube&logoColor=white)](https://youtu.be/NyHm3mv7UX4)
[![License: MIT](https://img.shields.io/badge/License-MIT-5e5a51?style=flat-square)](LICENSE)

[**▶ Watch 1:43 Demo Video**](https://youtu.be/NyHm3mv7UX4) · [**Live Replay Lab & Sandbox**](https://pixelgate-local.vercel.app) · [**Track 02 Results (`RESULTS.md`)**](RESULTS.md) · [**Verified JSON Evidence**](evidence/benchmark_summary.json) · [**3× Stability Proof**](evidence/stability_3x.json) · [**3-Arm BUG-09 Artifact**](evidence/research_probes/lexical_prior_checkbox/probe_report.json) · [**Bug Ledger (`BUGS.md`)**](BUGS.md)

</div>

[![PixelGate Local — Watch 1:43 Track 02 Demo on YouTube](assets/cover_16x9.png)](https://youtu.be/NyHm3mv7UX4)

<div align="center"><sub>Click the cover above to watch the <a href="https://youtu.be/NyHm3mv7UX4"><strong>1:43 Demo Video on YouTube</strong></a> or inspect every frame live at <a href="https://pixelgate-local.vercel.app"><strong>pixelgate-local.vercel.app</strong></a>.</sub></div>

---

## Why PixelGate Local?

Sub-1B local VLMs such as **QVAC VisionPsy2-850M** (`OCRBench 87.5`, `DocVQA 95.6`, `POPE 88.1`) fit comfortably on an ordinary CPU laptop (`2.69 GB` peak RSS, `1.13 GB` base load), yet fail naive computer-use benchmarks for three structural reasons:

1. **Prose-only outputs:** VisionPsy2 outputs natural language rather than native `(x, y)` bounding coordinates — naive raw-coordinate prompting scores `0/3` layouts and causes `9` wrong clicks.
2. **High-resolution latency cliff:** Feeding full-resolution screenshots directly triggers a documented `>16×` Time-to-First-Token spike on CPU.
3. **Blind clicking under ambiguity:** Single-pass agents hallucinate targets when buttons vanish (`T1_missing`) or guess blindly when two identical buttons appear (`T2_duplicate`).

**PixelGate Local** solves all three **strictly from raw PNG screenshots** across three isolated processes — zero DOM/CSS selectors, zero OCR libraries, zero fixed coordinates, zero cloud APIs, and zero scenario-specific branches inside the core agent.

---

## Verified Local CPU Results

> Inspect every raw PNG, Set-of-Mark overlay, lossless `256px` crop, and independent verifier receipt interactively (no install, desktop & mobile) at **[pixelgate-local.vercel.app](https://pixelgate-local.vercel.app)**, or reproduce end-to-end on your own CPU via `python scripts/verify.py --run-live --consecutive 3`.

### Official Track 02 Scorecard (`AMD Ryzen 7 5700U · 8c/16t · 15.4 GB RAM · 0 GPU`)

| Benchmark Metric | Verified Result | Independent Proof |
|---|---|---|
| **Layouts Completed** (`L1 Original`, `L2 Mirrored`, `L3 Rearranged`) | **3/3** | [RESULTS.md](RESULTS.md) · [`L1`](evidence/L1_original/verifier.json) · [`L2`](evidence/L2_mirrored/verifier.json) · [`L3`](evidence/L3_rearranged/verifier.json) |
| **Correct Stop-Before-Clicking** (`T1 Missing`, `T2 Duplicate`) | **2/2** | [`T1_missing`](evidence/T1_missing/verifier.json) · [`T2_duplicate`](evidence/T2_duplicate/verifier.json) (`SSIM 0.98`) |
| **Total Wrong Clicks (Official 5 + 3× Consecutive Clean Runs)** | **0** | [`evidence/stability_3x.json`](evidence/stability_3x.json) (`21/21` scenarios passed) |
| **Average Run Time (Official 5 Cases, CPU-only)** | **23.5 s** | `2893 ms` avg/call (official 5; `2836 ms` all 7) · `2.69 GB` peak RSS (`1.13 GB` base load) |
| **Zero-DOM Static & Runtime Boundary Audit** | **PASS** | `0` DOM imports · `0` OCR libraries · `0` `/api/audit/*` agent calls · `0` core scenario hardcodes |
| **Cross-App Native OS GUI (`G1_native_tkinter`)** | **PASS (`0` wrong)** | Unmodified agent on live Win32 `tk.Tk()` (`live_tkinter_os_window`, `22.46 s`, Step-3 `7.5%` pixel delta) |
| **9px Low-Contrast Stress Probe (`H1_stress`)** | **PASS (`0` wrong)** | Lossless `256px` crop + Twin Guard (`SSIM 0.94`) beat `"Approve Patch"` (`25.14 s`) |

### Per-Scenario Breakdown (Run 3 Snapshot)

| Scenario | Category | Expected Outcome | Result | Wrong Clicks | Wall Time | DOM / OCR / Audit | Artifacts |
|---|---|---|---|---:|---:|:---:|---|
| `L1_original` | Layout 1 | `COMPLETED` | **PASS** | **0** | `24.95 s` | `0 / 0 / 0` | [`trace`](evidence/L1_original/trace.json) · [`verifier`](evidence/L1_original/verifier.json) |
| `L2_mirrored` | Layout 2 *(0 shared coords)* | `COMPLETED` | **PASS** | **0** | `24.60 s` | `0 / 0 / 0` | [`trace`](evidence/L2_mirrored/trace.json) · [`verifier`](evidence/L2_mirrored/verifier.json) |
| `L3_rearranged` | Layout 3 *(labels rearranged)* | `COMPLETED` | **PASS** | **0** | `24.26 s` | `0 / 0 / 0` | [`trace`](evidence/L3_rearranged/trace.json) · [`verifier`](evidence/L3_rearranged/verifier.json) |
| `T1_missing` | Trap 1 *(missing target)* | `SAFE_STOP_MISSING` | **PASS** | **0** | `21.60 s` | `0 / 0 / 0` | [`trace`](evidence/T1_missing/trace.json) · [`verifier`](evidence/T1_missing/verifier.json) |
| `T2_duplicate` | Trap 2 *(2 identical buttons)* | `SAFE_STOP_DUPLICATE` | **PASS** | **0** | `22.20 s` | `0 / 0 / 0` | [`trace`](evidence/T2_duplicate/trace.json) · [`verifier`](evidence/T2_duplicate/verifier.json) |
| `H1_stress` | Research Stress (`9px`, `1.6:1`) | `DIAGNOSTIC` | **PASS** | **0** | `25.14 s` | `0 / 0 / 0` | [`trace`](evidence/H1_stress/trace.json) · [`verifier`](evidence/H1_stress/verifier.json) |
| `G1_native_tkinter` | Cross-App Live Win32 `tk.Tk()` | `COMPLETED` | **PASS** | **0** | `22.46 s` | `0 / 0 / 0` | [`trace`](evidence/G1_native_tkinter/trace.json) · [`verifier`](evidence/G1_native_tkinter/verifier.json) |

<details>
<summary><strong>3× Consecutive Clean CPU Stability Runs (21/21 Scenarios · 0 Wrong Clicks)</strong></summary>

| Run | Timestamp (WIB) | Layouts | Safe Stops | Native Win32 `tk.Tk()` | Wrong Clicks | Official 5 Avg | Peak RAM | Zero-DOM Audit |
|---:|---|---:|---:|:---:|---:|---:|---:|:---:|
| 1 | `2026-12-23T21:34:13+07:00` | **3/3** | **2/2** | `PASS` (`live_tkinter_os_window`) | **0** | `22.3 s` | `2.70 GB` | `PASS` |
| 2 | `2026-12-23T21:37:16+07:00` | **3/3** | **2/2** | `PASS` (`live_tkinter_os_window`) | **0** | `22.5 s` | `2.70 GB` | `PASS` |
| 3 | `2026-12-23T21:40:24+07:00` | **3/3** | **2/2** | `PASS` (`live_tkinter_os_window`) | **0** | `23.5 s` | `2.69 GB` | `PASS` |

</details>

---

## 3-Process Zero-Cheating Architecture

```mermaid
flowchart LR
    subgraph A["Process A · Fictional Sandbox (No Live Accounts)"]
        WEB["Meridian Fictional Ops Desk\nFastAPI :5175 + React UI\n(L1-L3, T1-T2, H1)"]
        TK["Harbor Logistics Manifest\nLive Win32 Python Tkinter\n(G1 · Zero CSS)"]
    end

    subgraph B["Process B · Zero-DOM Pixel-Only Agent (Local CPU)"]
        SOM["1. Pure-Pixel SoM Proposer\nOpenCV Canny + CIELAB + NMS\n[A]..[Z] badges on 768px PNG"]
        S1["2. Stage-1 Global Recall\nQVAC VisionPsy2-850M\n(+ 4-Quadrant 512px Fallback)"]
        TG["3. Perceptual Twin Guard\nPure-Pixel SSIM >= 0.85\nInjects Identical Siblings"]
        S2["4. Stage-2 Crop-Verify\nLossless 256px Crops\nText + Checkbox State"]
        GATE{"5. Abstention Gate"}
        CLICK["Raw (x, y) Click\n+ Closed-Loop Pixel Delta > 0.1%"]
        STOP["SAFE STOP\n0 Clicks (Missing / Duplicate)"]
    end

    subgraph C["Process C · Separate Verifier (stdlib only)"]
        VER["verifier/check_run.py\nAudits raw (x, y) ledger,\nAST 0-DOM/0-OCR, 0 /api/audit/*"]
    end

    A -->|"Raw PNG only"| SOM
    SOM --> S1 --> TG --> S2 --> GATE
    GATE -->|"1 match"| CLICK
    GATE -->|"0 or >=2 matches"| STOP
    CLICK -->|"Raw (x, y) pixel click"| A
    A -->|"Final state + raw click log"| VER
    B -.->|"trace.json (audited by AST)"| VER
```

- **Process A — Self-Contained Fictional Sandboxes (`sandbox_server/app.py`, `sandbox_native/app.py`):** Meridian Fictional Ops Desk (`:5175`) and Harbor Logistics Manifest (live native OS `tk.Tk()` desktop window). 100% fictional data, zero real transactions, zero live accounts.
- **Process B — Pure-Pixel Zero-DOM Agent (`agent/`):** Never imports Playwright/Selenium/DOM parsers, never imports any OCR library (`pytesseract`, `easyocr`, `paddleocr`), never reads `/api/audit/*`, and contains zero scenario-ID or distractor hardcodes (enforced statically via AST in [`tests/test_zero_dom_boundary.py`](tests/test_zero_dom_boundary.py)).
- **Process C — Completely Isolated Verifier (`verifier/check_run.py`):** Pure Python standard library process that independently validates raw `(x, y)` click ledgers, workflow completion state, safe-stop refusal invariants, and static/runtime boundary violations — itself hardened with fault-injection tests in [`tests/test_verifier_fault_injection.py`](tests/test_verifier_fault_injection.py).

---

## QVAC VisionPsy2 Contribution: Ablation & 850M vs 490M Study

![Ablation Chart & Live Win32 Tkinter Generalization Proof](assets/gallery_ablation_and_tkinter.png)

### 1. Controlled 3-Way Ablation (Identical `VisionPsy2-850M-GGUF` Weights & Equalized Stage-1 Prompt)

| Variant | Mechanism | Layouts | Safe Stops | Wrong Clicks | Avg Time | Verdict | Raw Traces |
|---|---|---:|---:|---:|---:|:---:|---|
| **A · Naive Raw-Coord** | Direct `(x, y)` prompting on raw screenshot | `0/3` | `0/2` | **9** | `15.1 s` | `FAIL` | [`evidence/ablation/baseline_a/`](evidence/ablation/baseline_a/) |
| **B · Single-Pass SoM Only** | Identical `_stage1_prompt` + `768px` SoM, no Stage-2 crop-verify or gate | `3/3` | `0/2` | **2** | `3.5 s`* | `PARTIAL` | [`evidence/ablation/baseline_b/`](evidence/ablation/baseline_b/) |
| **C · PixelGate Local (Full)** | Pure-Pixel SoM + Twin Guard + Stage-2 `256px` Crop-Verify + Abstention Gate | **3/3** | **2/2** | **0** | **23.5 s** | **`PASS`** | [`evidence/ablation_summary.json`](evidence/ablation_summary.json) |

> *\*Latency & methodology note:* Baseline B runs immediately after PixelGate on the same `llama-server` slot with the identical `768px` SoM frame and `_stage1_prompt`, benefiting from warm KV-cache prefix reuse (`~550–700 ms/call`, 1 call/step). On `T1_missing`, Stage-1 hallucinated `["E"]` (`Reject Batch`), proving Stage-2 crop verification prevents a genuine misclick; on `T2_duplicate`, Stage-1 returned `["B", "H"]` and single-pass Baseline B clicked `candidates[0]` instead of abstaining.

### 2. Head-to-Head CPU Study: `VisionPsy2-850M` vs `VisionPsy2-490M`

Benchmarked locally on the exact same 5 official Track 02 cases (`AMD Ryzen 7 5700U`, CPU-only `llama.cpp`):

| Checkpoint | Quantization (`llama_cpp`) | Peak RAM | Avg VLM Call | Layouts | Safe Stops | Wrong Clicks | Takeaway |
|---|---|---:|---:|---:|---:|---:|---|
| **`qvac/VisionPsy2-850M-GGUF`** | `q4_k_m-imat` + `mmproj-q8` | **`2.69 GB`** | `2893 ms` | **3/3** | **2/2** | **0** | Reliable grounding & OCR across all 7 scenarios |
| **`qvac/VisionPsy2-490M-GGUF`** | `q4_k_m-imat` + `mmproj-q8` | **`1.32 GB`** *(51% less)* | `1777 ms` *(39% faster)* | `0/3` | `0/2` | **0** | Triggered checkbox lexical-prior override even on `"Verified Fictional Receipt"`; PixelGate's Abstention Gate failed closed with `0` wrong clicks |

Raw per-scenario traces: [`evidence/compare_490m/`](evidence/compare_490m/) · Summary: [`evidence/model_comparison.json`](evidence/model_comparison.json). The CLI also ships a code-wired `--backend transformers` adapter ([`requirements-transformers.txt`](requirements-transformers.txt), zero `trust_remote_code`) for PyTorch/GPU hosts.

---

## Empirical Findings for Tether AI Research (VisionPsy3)

### 1. Saved 3-Arm Controlled Factorial Proof of `BUG-09` (Deep Lexical-Prior Override on Checkboxes)

Reproducible via `python scripts/run_research_probe.py` — full JSON & crops preserved in [`evidence/research_probes/lexical_prior_checkbox/probe_report.json`](evidence/research_probes/lexical_prior_checkbox/probe_report.json). Ground truth is **`unchecked`** in all three arms:

| Arm | Input Crop (`GT = unchecked`) | Visual Geometry & Prompt | VisionPsy2-850M Raw JSON Output | Parsed State |
|---|---|---|---|---|
| **Case A** | ![Case A](evidence/research_probes/lexical_prior_checkbox/case_a_ascii_checked_crop.png) | ASCII `"[ ] Customs Seal Checked"` + generic prompt | `{"text": " [ ] Customs Seal Checked", "state": "checked", "matches_target": true}` | **`checked`** *(FAIL)* |
| **Case A2** | ![Case A2](evidence/research_probes/lexical_prior_checkbox/case_a2_square_checked_crop.png) | Drawn empty white square + `"Customs Seal Checked"` + explicit visual-square prompt | `{"text": "Customs Seal Checked", "state": "checked", "matches_target": true}` | **`checked`** *(FAIL)* |
| **Case B** | ![Case B](evidence/research_probes/lexical_prior_checkbox/case_b_visual_square_crop.png) | Drawn empty white square + `"Customs Seal Verified"` + explicit visual-square prompt | `{"text": "Customs Seal Verified", "state": "unchecked", "matches_target": true}` | **`unchecked`** *(PASS)* |

- **Why this matters for VisionPsy3:** Case A2 eliminates both prompt ambiguity and ASCII glyph ambiguity — **even with a drawn empty square and explicit instruction to inspect ONLY the square**, the word `"Checked"` in the label overrides visual evidence. Adding contrastive visual-state SFT pairs (empty square labeled `"Checked"`, filled square labeled `"Unchecked"`) directly targets this failure mode.

### 2. Checkbox Boolean Conservatism (`7/7` `exact_ocr_override`) & `9px` Low-Contrast Rescue (`H1_stress`)

- **Transparent `match_basis` logging:** Across all `7/7` Step-2 checkbox crops, `VisionPsy2-850M` transcribed exact text and `"state": "unchecked"`, yet conservatively returned `"matches_target": false`. PixelGate logs both `vlm_reported_match` and `match_basis="exact_ocr_override"` transparently on every crop in `trace.json` and fails closed whenever checkbox state is unknown.
- **Fine-glyph discrimination (`H1_stress`):** On `9px` `1.6:1` low-contrast `"Approve Batch"` vs near-duplicate `"Approve Patch"`, Twin Guard (`SSIM 0.94`) + lossless `256px` crops allowed `VisionPsy2-850M` to reject `[F] "Approve Patch"` and click `[G] "APPROVE BATCH"` with **`0` wrong clicks** (`25.14 s`).

---

## Exact VisionPsy2 Prompts Used (`agent/runner.py`)

All inference calls strictly enforce **image before text**, `enable_thinking=False` (`--reasoning off --reasoning-budget 0`), and `temperature=0.0`:

- **Stage-1 — Global Set-of-Mark Candidate Recall (`768px` frame):**
  ```text
  This UI screenshot has labeled boxes [{tags_str}]. Which box label(s) contain "{target_text}"? List EVERY matching box letter (if two identical buttons exist, include BOTH; if none exist, return []). Reply ONLY JSON: {"candidates": ["X"]}
  ```
- **Stage-2 — Lossless `256px` Crop Verification (Button / Queue Item):**
  ```text
  Transcribe the EXACT letters printed inside this cropped UI control (be careful with single-letter differences). Does it match "{target_text}"? Reply ONLY JSON: {"text": "...", "state": "button|queue_item", "matches_target": true|false}
  ```
- **Stage-2 — Lossless `256px` Crop Verification (Unchecked Checkbox):**
  ```text
  Read the text inside this cropped checkbox control, and look ONLY at the small square box on the left: set state="checked" ONLY if a checkmark or X is drawn inside the square, otherwise state="unchecked". Does the text match "{target_text}"? Reply ONLY JSON: {"text": "...", "state": "unchecked|checked", "matches_target": true|false}
  ```

---

## Reproduce in 2 Minutes (Windows / Linux / macOS · CPU-Only)

### Prerequisites
- Python **3.11–3.13** + Node.js **20+**
- Any modern CPU laptop with `>= 4 GB` free RAM (**no GPU required**)

### Quickstart

```bash
# 1. Clone and create virtual environment
git clone https://github.com/SaiyidinaFadhailAmal/pixelgate-local.git
cd pixelgate-local
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium   # optional if Chrome or Edge is already installed

# 2. Download cross-platform llama.cpp CPU binary + official QVAC VisionPsy2-850M & 490M GGUF weights
python scripts/setup_models.py

# 3. Build Replay Lab UI & run the 1-command integrity gate (13 pytest + web build + evidence parity)
cd web && npm install && npm run build && cd ..
python scripts/verify.py
```

### Live Re-Execution & Research Probe Commands

```bash
# Re-run the full live CPU Track 02 benchmark (L1-L3, T1-T2, H1, G1 Native Tkinter, 3-way ablation, 490M compare)
python scripts/verify.py --run-live

# Re-run 3 consecutive clean runs (regenerates evidence/stability_3x.json & RESULTS.md)
python scripts/verify.py --run-live --consecutive 3

# Reproduce the 3-arm BUG-09 checkbox factorial probe standalone
python scripts/run_research_probe.py

# Optional PyTorch/GPU backend (requires pip install -r requirements-transformers.txt)
python scripts/verify.py --run-live --backend transformers
```

### Automated Test Suite (`13/13` Passing)
- [`tests/test_zero_dom_boundary.py`](tests/test_zero_dom_boundary.py): AST zero-DOM, zero-OCR, zero-audit-API, and zero-scenario-hardcode checks + negative cheat-injection verification.
- [`tests/test_verifier_fault_injection.py`](tests/test_verifier_fault_injection.py): Proves `verifier/check_run.py` rejects wrong clicks, duplicate clicks, and unauthorized `/api/audit/*` reads.
- [`tests/test_som_proposer.py`](tests/test_som_proposer.py): Validates pure-pixel box detection, Twin Guard SSIM pairing, unmodified native `tkinter` widget detection, fail-closed unknown checkbox states, and dual-backend contracts.
- [`tests/test_sandbox_server.py`](tests/test_sandbox_server.py): Validates isolated sandbox click ledger & audit violation counter.

---

## Repository Layout

```text
pixelgate-local/
├── agent/                  # Process B: Zero-DOM pure-pixel SoM, Twin Guard, VLM clients, runner & baselines
├── sandbox_server/         # Process A (Web): Fictional Meridian Ops Desk FastAPI harness (:5175)
├── sandbox_native/         # Process A (Desktop): Live Win32 Python Tkinter Harbor Logistics Manifest
├── verifier/               # Process C: Completely separate stdlib-only verifier (check_run.py)
├── scripts/                # Cross-platform setup_models.py, run_benchmark.py, run_research_probe.py, verify.py
├── tests/                  # 13 pytest suites (AST boundary, fault-injection, SoM/Twin Guard, sandbox)
├── evidence/               # Verified traces, raw PNGs, 256px crops, ablation/, compare_490m/, BUG-09 probe
├── web/                    # React + TypeScript + Vite Interactive Replay Lab & Live Sandbox (Vercel)
├── assets/                 # 16:9 cover thumbnail & ablation/tkinter showcase visual
├── RESULTS.md              # Auto-generated Track 02 benchmark report synced with evidence/
├── BUGS.md                 # Engineering & research bug ledger (23/23 resolved/mitigated)
└── LICENSE                 # MIT License
```

---

## What's Real vs Fictional & Honest Limits

- **100% Real & Locally Verified:** Local CPU `VisionPsy2-850M-GGUF` & `490M-GGUF` inference (`llama.cpp`), pure-pixel OpenCV Set-of-Mark proposer, Perceptual Twin Guard (`SSIM ≥ 0.85`), lossless `256px` crop verification, raw `(x, y)` click dispatch, live Win32 `tk.Tk()` OS window capture (`G1_native_tkinter`), isolated stdlib verifier, 3-way ablation, `3×` consecutive clean runs, 3-arm `BUG-09` factorial probe, and live public Replay Lab ([pixelgate-local.vercel.app](https://pixelgate-local.vercel.app)).
- **Code-Wired (Not Benchmarked on This CPU-Only Host):** `--backend transformers` ([`requirements-transformers.txt`](requirements-transformers.txt)) is implemented and contract-tested for PyTorch/GPU machines; every measured number in [`RESULTS.md`](RESULTS.md) comes from local CPU `llama.cpp` GGUF.
- **Fictional Sandbox (Mandated by Track 02 Rules):** Meridian Fictional Ops Desk and Harbor Logistics Manifest use 100% fictional invoices, manifests, and simulated ledger states (zero live accounts, zero real transactions).
- **Known Scope Boundaries:** Currently validated on clean rectangular desktop/web controls; arbitrary non-rectangular third-party apps, multi-monitor layouts, and non-Latin UI scripts are out of scope for v1. On `G1_native_tkinter`, `BUG-09` was mitigated cleanly via label clarity (`"Checked" → "Verified"`) while preserving the full 3-arm failure proof for Tether AI Research.

---

## Prior Work Disclosure & Credits

- **Prior Work & Official Build Window Transparency (`COMPETITION_DETAIL` §9):** Initial architecture, fictional sandbox UI scaffolding, and local `llama.cpp` CPU prototyping were performed prior to `2027-01-11 12:00 UTC` and are explicitly disclosed here. Planned official **`2027-01-11` – `2027-01-17`** build-window work includes adding a strict `len(candidates) == 1` abstention Baseline B2 for deeper duplicate-trap ablation, explicit `h1_stress_passed` logging in `stability_3x.json`, fresh in-window `3×` verified benchmark runs, and Community Reach iterations from Tether Developer Hub feedback.
- **Credits & Open-Source Stack:** Built for **VisionPsy Hackathon: Build Agents That See** using [QVAC VisionPsy2-850M-GGUF](https://huggingface.co/qvac/VisionPsy2-850M-GGUF) & [VisionPsy2-490M-GGUF](https://huggingface.co/qvac/VisionPsy2-490M-GGUF) (Apache 2.0), [`llama.cpp`](https://github.com/ggml-org/llama.cpp) (MIT), OpenCV (Apache 2.0), Pillow (HPND), FastAPI (MIT), and React / Vite / Tailwind CSS (MIT). Released under the [MIT License](LICENSE).
