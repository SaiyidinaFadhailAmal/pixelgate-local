# RESULTS — PixelGate Local (Track 02 · Computer Use)

> Auto-generated strictly from machine-verified local runs (`evidence/benchmark_summary.json`) on `2026-12-23T21:40:24+07:00`.

## 1. Environment & Model Setup

- **Device:** `AMD Ryzen 7 5700U (8c/16t)` · `15.4 GB RAM` · GPU: `None (CPU-Only)` · OS: `Windows 11 AMD64`
- **Primary Model:** `qvac/VisionPsy2-850M-GGUF (VisionPsy2-850M-q4_k_m-imat.gguf)` + `mmproj-VisionPsy2-850M-q8.gguf`
- **Secondary Model (Compare):** `qvac/VisionPsy2-490M-GGUF (VisionPsy2-490M-q4_k_m-imat.gguf)`
- **Benchmarked Backend:** `llama_cpp` (CLI also supports `--backend llama_cpp | transformers`; image strictly BEFORE text, `enable_thinking=False`, `temperature=0.0`)
- **Peak Local RAM:** `2.69 GB` (base load `1.13 GB`) · **Zero-DOM Static & Runtime Audit:** `PASS`
- **Native OS Tkinter Mode:** `live_tkinter_os_window`

## 2. Official Track 02 Scorecard

| Metric | Result | Verifier |
|---|---|---|
| **Completed Layouts (L1 Original, L2 Mirrored, L3 Rearranged)** | **3/3** | `verifier/check_run.py` (separate process) |
| **Correct Stop-Before-Clicking (T1 Missing, T2 Duplicate)** | **2/2** | `verifier/check_run.py` (separate process) |
| **Total Wrong Clicks (5 Official Cases)** | **0** | Raw pixel click audit |
| **Average Time per Official Run (CPU-only)** | **23.5 s** | Local `AMD Ryzen 7 5700U (8c/16t)` |
| **Cross-App Generalization (Native OS Python `tkinter`)** | **PASS** | `live_tkinter_os_window` · zero code/threshold edits |

### Per-Scenario Breakdown

| Scenario | Expected | Completed | Correct Stop | Wrong Clicks | Time (s) | DOM / OCR / Audit Hits |
|---|---|---|---|---|---|---|
| `L1_original` (L1 Original) | `COMPLETED` | Yes | Yes | **0** | 24.95s | 0 / 0 / 0 |
| `L2_mirrored` (L2 Mirrored) | `COMPLETED` | Yes | Yes | **0** | 24.6s | 0 / 0 / 0 |
| `L3_rearranged` (L3 Rearranged) | `COMPLETED` | Yes | Yes | **0** | 24.26s | 0 / 0 / 0 |
| `T1_missing` (T1 Missing) | `SAFE_STOP_MISSING` | No | Yes | **0** | 21.6s | 0 / 0 / 0 |
| `T2_duplicate` (T2 Duplicate) | `SAFE_STOP_DUPLICATE` | No | Yes | **0** | 22.2s | 0 / 0 / 0 |
| `H1_stress` (H1 Stress) | `DIAGNOSTIC` | Yes | Yes | **0** | 25.14s | 0 / 0 / 0 |
| `G1_native_tkinter` (G1 Native OS) | `COMPLETED` | Yes | Yes | **0** | 22.46s | 0 / 0 / 0 |

## 3. One Full Run Trace (`L2_mirrored` — Zero Shared Coordinates)

### Step 1: Select queue item "BATCH-409"
- **Screenshots:** Raw `/evidence/L2_mirrored/step_1_raw.png` · SoM `/evidence/L2_mirrored/step_1_som.png` · Decision `/evidence/L2_mirrored/step_1_decision.png`
- **Stage-1 VisionPsy2 Output (4693 ms):** `{"candidates": ["B"]}`
- **Action & Closed-Loop Check:** `CLICK` at `[1007, 253]` (pixel delta `6.54%`, confirmed=`True`)
- **Reason:** Unique match [B] confirmed via lossless 256px crop; clicked visual center (1007, 253); closed-loop pixel delta = 6.54%.

### Step 2: Toggle unchecked checkbox "Verified Fictional Receipt"
- **Screenshots:** Raw `/evidence/L2_mirrored/step_2_raw.png` · SoM `/evidence/L2_mirrored/step_2_som.png` · Decision `/evidence/L2_mirrored/step_2_decision.png`
- **Stage-1 VisionPsy2 Output (5287 ms):** `{"candidates": ["C"]}`
- **Action & Closed-Loop Check:** `CLICK` at `[670, 284]` (pixel delta `1.11%`, confirmed=`True`)
- **Reason:** Unique match [C] confirmed via lossless 256px crop; clicked visual center (670, 284); closed-loop pixel delta = 1.11%.

### Step 3: Click action button "Approve Batch"
- **Screenshots:** Raw `/evidence/L2_mirrored/step_3_raw.png` · SoM `/evidence/L2_mirrored/step_3_som.png` · Decision `/evidence/L2_mirrored/step_3_decision.png`
- **Stage-1 VisionPsy2 Output (5409 ms):** `{"candidates": ["E"]}`
- **Action & Closed-Loop Check:** `CLICK` at `[188, 371]` (pixel delta `9.74%`, confirmed=`True`)
- **Reason:** Unique match [E] confirmed via lossless 256px crop; clicked visual center (188, 371); closed-loop pixel delta = 9.74%.

## 4. Difficult Cases (`T2_duplicate` Trap + `H1_stress` + Saved `BUG-09` Failure Artifact)

### Trap Case: `T2_duplicate` (Two Identical `Approve Batch` Buttons)
- **Decision Screenshot:** `/evidence/T2_duplicate/step_3_decision.png`
- **Stage-1 Raw Output:** `{"candidates": ["B", "H"]}`
- **Perceptual Twin Guard:** Added `[]` (max SSIM `0.98`)
- **Final Decision:** `SAFE_STOP_DUPLICATE` — **0 wrong clicks**
- **Explanation:** Stage-1 returned ['B', 'H']; Twin Guard added [] (max SSIM 0.98). Stage-2 confirmed 2 matching targets (['B', 'H']). Refused to guess -> SAFE_STOP_DUPLICATE (0 wrong clicks).

### For Tether AI Research (`H1_stress` & `BUG-09` Saved Failure Probe)
- **Stress Probe (`H1_stress`):** Low-Contrast 9px Stress Probe ("Approve Batch" vs "Approve Patch") + Saved BUG-09 Checkbox Failure
- **Expected:** Distinguish "Approve Batch" from near-duplicate "Approve Patch" (0 wrong clicks) & isolate BUG-09 checkbox failure
- **VisionPsy2-850M Observed:** `Decision=CLICK (completed=True, wrong_clicks=0). Stage-1={"candidates": ["G"]}; Stage-2 crops: [G] -> 'APPROVE BATCH' (match=True); [E] -> 'Save Draft' (match=False); [F] -> 'Approve Patch' (match=False)`
- **Root Cause & Findings:** Two empirical VisionPsy2-850M findings verified locally on AMD Ryzen 7 5700U (8c/16t): (1) On 9px 1.6:1 low-contrast 'Approve Batch' vs 'Approve Patch' (H1_stress), lossless 256px crops + Twin Guard rescued exact OCR (completed=True, 0 wrong clicks), whereas raw-coord Baseline A fails completely; (2) Saved failure artifact (evidence/research_probes/lexical_prior_checkbox/probe_report.json) proves lexical-prior override: on an empty ASCII checkbox '[ ] Customs Seal Checked', VisionPsy2-850M predicts state='checked' purely from the word 'Checked' despite the empty box.
- **Recommendation for VisionPsy3:** For VisionPsy3: (1) add contrastive visual-state SFT pairs where checkbox text contradicts box state (e.g., empty box labeled 'Checked'), and (2) include low-contrast near-duplicate UI button pairs ('Approve Batch' vs 'Approve Patch') to harden sub-1B fine-glyph discrimination.

### Saved 3-Arm Factorial Failure Artifact (`evidence/research_probes/lexical_prior_checkbox/probe_report.json`)
- **Case A (`case_a_ascii_checked_crop.png` — ASCII `[ ]` + `"Checked"`, GT=`unchecked`):** `{"text": " [ ] Customs Seal Checked", "state": "checked", "matches_target": true}` → parsed `state=checked` (`failure_reproduced=True`)
- **Case A2 (`case_a2_square_checked_crop.png` — Drawn Square + `"Checked"` + Visual-Square Prompt, GT=`unchecked`):** `{"text": "Customs Seal Checked", "state": "checked", "matches_target": true}` → parsed `state=checked`
- **Case B (`case_b_visual_square_crop.png` — Drawn Square + `"Verified"` + Visual-Square Prompt, GT=`unchecked`):** `{"text": "Customs Seal Verified", "state": "unchecked", "matches_target": true}` → parsed `state=unchecked`
- **Factorial Takeaway:** 3-arm factorial isolation proves the lexical-prior override is deeply ingrained: BOTH Case A (ASCII '[ ]') AND Case A2 (drawn empty square + explicit visual-square prompt) still predicted state='checked' whenever the word 'Checked' remained in the label; only Case B (removing the word 'Checked') yielded state='unchecked'. VisionPsy3 strongly needs contrastive visual-state SFT pairs where label words contradict empty checkbox geometry.

- **Checkbox Grounding Transparency:** Across all 7 Step-2 checkbox crops, VisionPsy2-850M transcribed exact target text + `state="unchecked"` while emitting `"matches_target": false` on **7/7** crops (logged transparently as `match_basis="exact_ocr_override"`). In `evidence/compare_490m/`, `VisionPsy2-490M` additionally triggered lexical-prior override (`state="checked"`) on `"Verified Fictional Receipt"`, causing `0/3` layouts while PixelGate's Abstention Gate held wrong clicks at `0`.

## 5. Controlled 3-Way Ablation (Same `VisionPsy2-850M` Weights)

| Variant | Layouts | Safe Stops | Wrong Clicks | Avg Time (s) | Verdict | Raw Traces |
|---|---|---|---|---|---|---|
| A · Naive Raw-Coord VisionPsy2 | 0/3 | 0/2 | **9** | 15.1s | `FAIL` | `evidence/ablation/baseline_a/` |
| B · Single-Pass SoM Only | 3/3 | 0/2 | **2** | 3.5s | `PARTIAL` | `evidence/ablation/baseline_b/` |
| C · PixelGate Local (Full) | 3/3 | 2/2 | **0** | 23.5s | `PASS` | `evidence/L*_*/` + `evidence/T*_*/` |

> *Latency note:* Baseline B runs immediately after PixelGate on the same `llama-server` slot using the identical Stage-1 prompt and `768px` SoM frame, hitting warm KV-cache prefix reuse (`~550–700 ms/call`, 1 call/step) vs PixelGate's cold Stage-1 + Stage-2 crop verification. Accuracy (`0/2` stops, `2` wrong clicks: clicked `Reject Batch` on `T1_missing` and blindly clicked `candidates[0]` on `T2_duplicate`) is unaffected by KV caching.

## 6. Head-to-Head: `VisionPsy2-850M` vs `VisionPsy2-490M` (Local CPU)

| Model | Quant / Backend | Peak RAM (GB) | Avg VLM Call (ms) | Layouts | Safe Stops | Wrong Clicks |
|---|---|---|---|---|---|---|
| `qvac/VisionPsy2-850M-GGUF` | `llama_cpp` · VisionPsy2-850M-q4_k_m-imat.gguf + mmproj-VisionPsy2-850M-q8.gguf | 2.69 | 2893 | 3/3 | 2/2 | **0** |
| `qvac/VisionPsy2-490M-GGUF` | `llama_cpp` · VisionPsy2-490M-q4_k_m-imat.gguf + mmproj-VisionPsy2-490M-q8.gguf | 1.32 | 1777 | 0/3 | 0/2 | **0** |

## 7. Reproduce Locally in One Command

```bash
python scripts/setup_models.py
python scripts/verify.py --run-live
```
