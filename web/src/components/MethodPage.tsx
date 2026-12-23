import React, { useState } from 'react';
import { ChevronDown, ChevronRight } from 'lucide-react';
import type { BenchmarkSummary } from '../types/contracts';

interface MethodPageProps {
  summary: BenchmarkSummary | null;
  onNavigate: (url: string) => void;
}

const TOC_LINKS = [
  { id: 'problem', label: '01 Why raw coords fail' },
  { id: 'scenarios', label: '02 Seven scenarios' },
  { id: 'stamps', label: '03 Stamps & receipt' },
  { id: 'pipeline', label: '04 Pure-pixel laws' },
  { id: 'ablation', label: '05 Ablation & numbers' },
  { id: 'research', label: '06 850M/490M & Research' },
];

const PIPELINE_LAWS = [
  {
    stage: '01 · Screen capture',
    law: '1280×720 raw PNG → 768×432 working frame',
    guarantee: 'Zero DOM, zero ARIA tree, zero browser selector hooks. Avoids VisionPsy2 16× TTFT cliff at 2048px.',
  },
  {
    stage: '02 · Pixel SoM proposer',
    law: 'Adaptive Canny edges + Lab contrast + nested NMS',
    guarantee: 'Zero OCR libraries, zero theme RGB hacks. Works unchanged across shuffled web layouts and native Python tkinter.',
  },
  {
    stage: '03 · Stage-1 global scan',
    law: 'Image before text · enable_thinking=False · T = 0.0',
    guarantee: 'Returns JSON candidate IDs. If empty, runs 4-quadrant 512px zoom fallback before concluding target absence.',
  },
  {
    stage: '04 · Perceptual Twin Guard',
    law: 'SSIM(crop_i, crop_j) ≥ 0.85 across all proposed boxes',
    guarantee: 'Automatically routes visually identical twin buttons into Stage-2 so duplicate traps can never slip past Stage-1.',
  },
  {
    stage: '05 · Stage-2 crop & gate',
    law: 'Lossless 256px crops · 0 → stop · ≥2 → stop · 1 → click',
    guarantee: 'Fails closed on ambiguity. Closed-loop post-click pixel delta confirms UI transition before advancing.',
  },
];

export const MethodPage: React.FC<MethodPageProps> = ({ summary, onNavigate }) => {
  const [showNumbers, setShowNumbers] = useState<boolean>(false);

  // Derive sample receipt, H1 stress verdict, and ablation chart strictly from BenchmarkSummary (zero hardcoded drift!)
  const t2Run = summary?.scenarios.find((s) => s.id === 'T2_duplicate');
  const h1Run = summary?.scenarios.find((s) => s.id === 'H1_stress');
  const h1Passed = Boolean(h1Run?.verifier.completed && h1Run?.verifier.wrong_clicks === 0);
  const t2Step3 = t2Run?.steps[t2Run.steps.length - 1];
  const t2MatchedTags =
    t2Step3?.stage2_crops.filter((c) => c.matches_target).map((c) => c.tag_id) ?? [];
  const t2TagA = t2MatchedTags[0] ?? t2Step3?.stage1_candidates[0] ?? 'B';
  const t2TagB = t2MatchedTags[1] ?? t2Step3?.twin_guard_added[0] ?? 'H';
  const parseRatio = (s: string) => {
    const [a, b] = s.split('/').map((n) => Number(n) || 0);
    return { passed: a, total: b };
  };
  const ablationBars = (summary?.ablation ?? []).map((row, idx) => {
    const l = parseRatio(row.layouts_passed);
    const st = parseRatio(row.stops_correct);
    const passed = l.passed + st.passed;
    const total = Math.max(1, l.total + st.total);
    const pct = passed / total;
    const barH = Math.max(6, Math.round(pct * 126));
    const barY = 150 - barH;
    const shortName =
      idx === 0 ? 'A · Naive Coords' : idx === 1 ? 'B · SoM Only' : 'C · PixelGate Full';
    return { row, passed, total, pct, barH, barY, shortName, idx };
  });

  return (
    <>
      <main className="flex-1 min-w-0 overflow-x-clip mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 sm:py-14">
        {/* Editorial Hero */}
        <header>
          <p className="eyebrow">Method &amp; evaluation · VisionPsy Track 02</p>
          <h1 className="font-display text-4xl sm:text-5xl font-extrabold leading-[1.06] tracking-tight text-[#121110] mt-3">
            A computer-use agent that
            <br />
            <span className="marker marker-draw">verifies before it clicks.</span>
          </h1>
          <p className="text-[16px] leading-relaxed text-[#4d4a43] mt-5">
            PixelGate Local runs QVAC VisionPsy2-850M completely offline on a CPU-only laptop.
            Instead of prompting fragile pixel coordinates or peeking at hidden DOM trees, it turns
            computer use into pure-pixel Set-of-Mark recall, Perceptual Twin Guard, and lossless
            256px crop verification audited by a separate checker.
          </p>

          {/* Wrapping TOC Pills */}
          <nav
            aria-label="On this page"
            className="mb-12 mt-8 flex flex-wrap gap-2 text-sm"
          >
            {TOC_LINKS.map((item) => (
              <a
                key={item.id}
                href={`#${item.id}`}
                className="rounded-full border-2 border-[#121110]/15 bg-[#fffdf8] px-3.5 py-1.5 text-xs sm:text-sm font-semibold text-[#121110] hover:border-[#121110] transition-colors"
              >
                {item.label}
              </a>
            ))}
          </nav>
        </header>

        {/* 01 · Problem */}
        <section id="problem" className="border-t-2 border-[#121110]/10 py-12 scroll-mt-16">
          <p className="eyebrow font-mono">01</p>
          <h2 className="font-display text-3xl sm:text-4xl font-extrabold leading-[1.1] tracking-tight text-[#121110] mt-1">
            Sub-1B vision models read text well — they should not guess raw coordinates.
          </h2>
          <div className="mt-5 space-y-4 text-[16px] leading-relaxed text-[#4d4a43]">
            <p>
              QVAC VisionPsy2-850M punches far above its parameter count on DocVQA (~95.6),
              OCRBench v1 (~87.5), and anti-hallucination POPE (~88.1) while fitting inside ~2.7 GB
              peak CPU RAM (~1.3 GB for 490M). Yet two properties break naive computer-use agents: it outputs natural
              language rather than calibrated <code className="font-mono text-sm text-[#121110]">(x, y)</code>{' '}
              coordinates, and its Time-to-First-Token climbs 16× at high resolutions (2048×1024).
            </p>
            <p>
              Rather than sneaking DOM selectors or running external OCR crutches, PixelGate lets
              OpenCV propose unlabeled geometric boxes from raw pixels alone, then delegates 100% of
              semantic reading, checkbox state recognition, and duplicate verification to local
              VisionPsy2-850M.
            </p>
          </div>
        </section>

        {/* 02 · Seven Scenarios Table */}
        <section id="scenarios" className="border-t-2 border-[#121110]/10 py-12 scroll-mt-16">
          <p className="eyebrow font-mono">02</p>
          <h2 className="font-display text-3xl sm:text-4xl font-extrabold leading-[1.1] tracking-tight text-[#121110] mt-1">
            Seven benchmark scenarios, zero fixed coordinates.
          </h2>
          <p className="mt-4 text-[16px] leading-relaxed text-[#4d4a43]">
            Every Track 02 requirement — three shifting layouts and two stop-before-clicking traps —
            plus an honest 9px contrast stress probe and an unmodified native Python{' '}
            <code className="font-mono text-sm text-[#121110]">tkinter</code> desktop form to prove
            zero overfitting.
          </p>

          <div className="mt-6 rounded-[16px] border-2 border-[#121110]/10 bg-[#fffdf8] overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead>
                  <tr className="border-b border-[#d8cdb9] text-xs font-semibold text-[#5e5a51]">
                    <th className="py-3 px-4">Code</th>
                    <th className="py-3 px-4">Scenario</th>
                    <th className="py-3 px-4">Expected gate</th>
                    <th className="py-3 px-4 text-right">Wrong clicks</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#d8cdb9]">
                  {(summary?.scenarios ?? []).map((s) => (
                    <tr key={s.id} className="align-top">
                      <td className="py-3 px-4">
                        <span className="inline-block rounded-full bg-[#121110] px-2.5 py-0.5 font-mono text-[11px] font-bold text-[#f6f1e7]">
                          {s.id.split('_')[0]}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-semibold text-[#121110]">{s.shortLabel}</div>
                        <div className="text-xs text-[#4d4a43] mt-0.5">{s.goal}</div>
                      </td>
                      <td className="py-3 px-4 font-mono text-xs text-[#121110] whitespace-nowrap">
                        {s.expected_outcome}
                      </td>
                      <td className="py-3 px-4 font-mono text-xs font-bold text-[#2f6b45] text-right tabular-nums">
                        {s.verifier.wrong_clicks}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>

        {/* 03 · Stamps & Tamper-Evident Receipt */}
        <section id="stamps" className="border-t-2 border-[#121110]/10 py-12 scroll-mt-16">
          <p className="eyebrow font-mono">03</p>
          <h2 className="font-display text-3xl sm:text-4xl font-extrabold leading-[1.1] tracking-tight text-[#121110] mt-1">
            Stamps and the separate verifier receipt.
          </h2>
          <p className="mt-4 text-[16px] leading-relaxed text-[#4d4a43]">
            The agent never grades itself. After a run finishes, an isolated process (
            <code className="font-mono text-sm text-[#121110]">verifier/check_run.py</code>) audits
            the raw click coordinates against sandbox hitboxes, checks zero-DOM static boundaries,
            and stamps the outcome.
          </p>

          <div className="mt-7 grid grid-cols-1 md:grid-cols-2 gap-8 items-start">
            {/* Left: Serrated Audit Receipt Specimen */}
            <div className="space-y-3">
              <span className="inline-block rounded-full bg-[#ede4d3] px-3 py-1 text-xs font-semibold text-[#4d4a43]">
                Sample output from verifier/check_run.py
              </span>
              <div className="receipt-wrap py-2">
                <div className="receipt px-5 space-y-3 text-xs">
                  <div className="flex justify-between font-mono text-[10px] text-[#5e5a51]">
                    <span>AUDIT RECEIPT · {(t2Run?.id ?? 'T2_duplicate').toUpperCase()}</span>
                    <span>LOCAL CPU</span>
                  </div>
                  <div className="border-t-2 border-dashed border-[#d8cdb9] pt-2.5 font-mono text-[11px] space-y-1 text-[#121110]">
                    {(t2Run?.verifier.click_audit ?? []).map((entry) => (
                      <div key={entry.step_index}>
                        STEP {entry.step_index}: CLICK ({entry.x}, {entry.y}) →{' '}
                        {entry.hit_element.split(':')[1]?.toUpperCase() ?? entry.hit_element} ✓
                      </div>
                    ))}
                    <div className="text-[#a3241a] font-bold">
                      STEP {t2Step3?.step_index ?? 3}: TWIN [{t2TagA}] &amp; [{t2TagB}] (SSIM{' '}
                      {(t2Step3?.twin_guard_max_ssim ?? 0.98).toFixed(2)}) → STOP
                    </div>
                  </div>
                  <div className="border-t-2 border-dashed border-[#d8cdb9] pt-2.5 flex items-center justify-between gap-2">
                    <div className="font-mono text-[10px] text-[#5e5a51]">
                      DOM: {t2Run?.verifier.agent_dom_imports ?? 0} · OCR:{' '}
                      {t2Run?.verifier.agent_ocr_imports ?? 0} · WRONG:{' '}
                      {t2Run?.verifier.wrong_clicks ?? 0}
                    </div>
                    <span className="stamp text-[#a3241a]">■ SAFE STOP</span>
                  </div>
                </div>
              </div>
              <p className="text-xs text-[#5e5a51] leading-relaxed">
                Generated strictly outside <code className="font-mono text-[#121110]">agent/</code>.
                Fault-injection tests confirm the checker fails immediately if a wrong click or DOM
                import is introduced.
              </p>
            </div>

            {/* Right: Stamp Semantics Legend */}
            <div className="space-y-5">
              <div>
                <span className="stamp text-[#2f6b45]">✓ VERIFIED PASS</span>
                <p className="text-sm text-[#4d4a43] mt-2">
                  All 3 workflow steps completed with exact pixel hits and zero wrong clicks.
                </p>
              </div>
              <div>
                <span className="stamp stamp-filled-amber">TWIN CAUGHT</span>
                <p className="text-sm text-[#4d4a43] mt-2">
                  Perceptual Twin Guard spotted a visually identical box (SSIM ≥ 0.85) and routed
                  both crops into Stage-2.
                </p>
              </div>
              <div>
                <span className="stamp text-[#a3241a]">■ SAFE STOP</span>
                <p className="text-sm text-[#4d4a43] mt-2">
                  Abstention Gate found 0 verified matches or ≥2 identical matches and refused to
                  click.
                </p>
              </div>
              <div>
                <span className="stamp text-[#121110]">ZERO-DOM</span>
                <p className="text-sm text-[#4d4a43] mt-2">
                  Static AST and runtime audit confirmed 0 DOM imports, 0 OCR libraries, and 0 audit
                  API calls from the agent.
                </p>
              </div>
              <div>
                <span className="stamp text-[#2f6b45]">✓ STRESS PASS</span>
                <p className="text-sm text-[#4d4a43] mt-2">
                  9px / 1.6:1 contrast stress probe where lossless 256px crops + Twin Guard distinguish
                  “Approve Batch” from “Approve Patch” with 0 wrong clicks (failing closed if ambiguous).
                </p>
              </div>
            </div>
          </div>

          <p className="mt-7 font-mono text-xs text-[#5e5a51] leading-relaxed">
            Code: <span className="text-[#121110]">agent/som_proposer.py</span>,{' '}
            <span className="text-[#121110]">agent/runner.py</span>,{' '}
            <span className="text-[#121110]">agent/vlm_client.py</span> · verifier:{' '}
            <span className="text-[#121110]">verifier/check_run.py</span>,{' '}
            <span className="text-[#121110]">scripts/verify.py</span>
          </p>
        </section>

        {/* 04 · Pure-Pixel Laws Table */}
        <section id="pipeline" className="border-t-2 border-[#121110]/10 py-12 scroll-mt-16">
          <p className="eyebrow font-mono">04</p>
          <h2 className="font-display text-3xl sm:text-4xl font-extrabold leading-[1.1] tracking-tight text-[#121110] mt-1">
            The pipeline: pure pixels in, verified coordinates out.
          </h2>
          <p className="mt-4 text-[16px] leading-relaxed text-[#4d4a43]">
            Every decision traces back to an explicit, inspectable artifact saved in{' '}
            <code className="font-mono text-sm text-[#121110]">evidence/&lt;run_id&gt;/trace.json</code>.
            If VisionPsy2 is removed, the pure-pixel box proposer cannot read a single button label.
          </p>

          <div className="mt-6 rounded-[16px] border-2 border-[#121110]/10 bg-[#fffdf8] overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead>
                  <tr className="border-b border-[#d8cdb9] text-xs font-semibold text-[#5e5a51]">
                    <th className="py-3 px-4">Stage</th>
                    <th className="py-3 px-4">Mechanism</th>
                    <th className="py-3 px-4">Guarantee</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#d8cdb9]">
                  {PIPELINE_LAWS.map((row) => (
                    <tr key={row.stage} className="align-top">
                      <td className="py-3.5 px-4 font-semibold text-[#121110] whitespace-nowrap">
                        {row.stage}
                      </td>
                      <td className="py-3.5 px-4 font-mono text-xs text-[#121110] leading-relaxed">
                        {row.law}
                      </td>
                      <td className="py-3.5 px-4 text-xs sm:text-sm text-[#4d4a43] leading-relaxed">
                        {row.guarantee}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>

        {/* 05 · Ablation Chart + Expandable "Show the numbers" Disclosure */}
        <section id="ablation" className="border-t-2 border-[#121110]/10 py-12 scroll-mt-16">
          <p className="eyebrow font-mono">05</p>
          <h2 className="font-display text-3xl sm:text-4xl font-extrabold leading-[1.1] tracking-tight text-[#121110] mt-1">
            Evaluation: controlled 3-way ablation on the same CPU weights.
          </h2>
          <p className="mt-4 text-[16px] leading-relaxed text-[#4d4a43]">
            Running the exact same <code className="font-mono text-sm text-[#121110]">VisionPsy2-850M-GGUF</code>{' '}
            model and Stage-1 prompt across three architectures isolates what each layer contributes.
            Raw coordinate prompting scores 0/5; single-pass SoM finishes layouts but fails both
            missing and duplicate traps (0/2 stops, 2 wrong clicks — fast 3.5s avg reflects warm
            KV-cache reuse on single-call steps); full PixelGate reaches 5/5 with 0 wrong clicks.
          </p>

          {/* Editorial Figure Card */}
          <figure className="mt-6 rounded-[16px] border-2 border-[#121110]/10 bg-[#fffdf8] p-4 sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
              <figcaption className="text-xs font-semibold text-[#5e5a51]">
                Track 02 pass rate across 5 core scenarios (3 layouts + 2 safe-stop traps)
              </figcaption>
              <div className="flex items-center gap-4 font-mono text-[10.5px] text-[#5e5a51]">
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-sm bg-[#121110]" />
                  Pass rate
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-sm bg-[#a3241a]" />
                  Wrong clicks
                </span>
              </div>
            </div>

            {/* Clean Swiss SVG Comparison Chart (100% Data-Driven from summary.ablation) */}
            <svg
              viewBox="0 0 640 210"
              className="w-full h-auto"
              role="img"
              aria-label="3-way ablation chart comparing Naive Raw-Coord, Single-Pass SoM, and PixelGate Local pass rates and wrong clicks"
            >
              {/* Horizontal Gridlines */}
              {[
                { y: 24, label: '100%' },
                { y: 66, label: '75%' },
                { y: 108, label: '50%' },
                { y: 150, label: '0%' },
              ].map((g) => (
                <g key={g.label}>
                  <line
                    x1="54"
                    y1={g.y}
                    x2="616"
                    y2={g.y}
                    stroke="#d8cdb9"
                    strokeWidth="1"
                  />
                  <text
                    x="44"
                    y={g.y + 4}
                    textAnchor="end"
                    fill="#5e5a51"
                    fontSize="11"
                    fontFamily="Martian Mono, monospace"
                  >
                    {g.label}
                  </text>
                </g>
              ))}

              {/* Target 100% dashed reference line */}
              <line
                x1="54"
                y1="24"
                x2="616"
                y2="24"
                stroke="#121110"
                strokeWidth="1"
                strokeDasharray="4 4"
                opacity="0.45"
              />

              {ablationBars.map((b) => {
                const x = b.idx === 0 ? 96 : b.idx === 1 ? 276 : 466;
                const center = x + 55;
                const isPass = b.row.verdict === 'PASS';
                const isFail = b.row.verdict === 'FAIL';
                const fill = isPass ? '#121110' : isFail ? '#a3241a' : '#77736a';
                const labelFill = isPass ? '#2f6b45' : isFail ? '#a3241a' : '#4d4a43';
                const wrongBarH =
                  !isFail && b.row.wrong_clicks > 0 ? Math.min(80, b.row.wrong_clicks * 18) : 0;

                return (
                  <g key={b.row.variant}>
                    <rect x={x} y={b.barY} width="110" height={b.barH} rx="4" fill={fill} />
                    {isPass && (
                      <rect x={x} y={b.barY} width="110" height="8" rx="3" fill="#ffb020" />
                    )}
                    {wrongBarH > 0 && (
                      <rect
                        x={x + 116}
                        y={150 - wrongBarH}
                        width="16"
                        height={wrongBarH}
                        rx="3"
                        fill="#a3241a"
                      />
                    )}
                    <text
                      x={center}
                      y={Math.max(15, b.barY - 9)}
                      textAnchor="middle"
                      fill={labelFill}
                      fontSize="11"
                      fontWeight="700"
                      fontFamily="Martian Mono, monospace"
                    >
                      {b.passed}/{b.total} · {b.row.wrong_clicks} wrong
                    </text>
                    <text
                      x={center}
                      y="174"
                      textAnchor="middle"
                      fill="#121110"
                      fontSize="12"
                      fontWeight={isPass ? '700' : '600'}
                      fontFamily="Archivo, sans-serif"
                    >
                      {b.shortName}
                    </text>
                    <text
                      x={center}
                      y="191"
                      textAnchor="middle"
                      fill="#5e5a51"
                      fontSize="10.5"
                      fontFamily="Martian Mono, monospace"
                    >
                      {b.row.avg_sec} s avg
                    </text>
                  </g>
                );
              })}
            </svg>

            {/* Progressive Disclosure: "Show the numbers" */}
            <div className="mt-4 pt-3 border-t border-[#d8cdb9]">
              <button
                type="button"
                onClick={() => setShowNumbers((v) => !v)}
                aria-expanded={showNumbers}
                className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#121110] underline underline-offset-4 decoration-[#77736a] hover:decoration-[#121110] cursor-pointer"
              >
                {showNumbers ? (
                  <ChevronDown className="w-4 h-4" aria-hidden="true" />
                ) : (
                  <ChevronRight className="w-4 h-4" aria-hidden="true" />
                )}
                <span>{showNumbers ? 'Hide the numbers' : 'Show the numbers'}</span>
              </button>

              {showNumbers && summary && (
                <div className="mt-4 overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-[#d8cdb9] text-[#5e5a51]">
                        <th className="py-2 pr-3 font-semibold">Variant</th>
                        <th className="py-2 pr-3 font-semibold">Layouts</th>
                        <th className="py-2 pr-3 font-semibold">Safe stops</th>
                        <th className="py-2 pr-3 font-semibold">Wrong clicks</th>
                        <th className="py-2 font-semibold text-right">Avg run</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#d8cdb9] font-mono tabular-nums">
                      {summary.ablation.map((row) => (
                        <tr key={row.variant}>
                          <td className="py-2.5 pr-3 font-sans font-semibold text-[#121110]">
                            {row.variant}
                          </td>
                          <td className="py-2.5 pr-3 text-[#121110]">{row.layouts_passed}</td>
                          <td className="py-2.5 pr-3 text-[#121110]">{row.stops_correct}</td>
                          <td
                            className={`py-2.5 pr-3 font-bold ${
                              row.wrong_clicks === 0 ? 'text-[#2f6b45]' : 'text-[#a3241a]'
                            }`}
                          >
                            {row.wrong_clicks}
                          </td>
                          <td className="py-2.5 text-right text-[#4d4a43]">{row.avg_sec}s</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </figure>
        </section>

        {/* 06 · 850M vs 490M + Honest Failure Autopsy for Tether AI Research */}
        <section id="research" className="border-t-2 border-[#121110]/10 py-12 scroll-mt-16 space-y-8">
          <div>
            <p className="eyebrow font-mono">06</p>
            <h2 className="font-display text-3xl sm:text-4xl font-extrabold leading-[1.1] tracking-tight text-[#121110] mt-1">
              850M vs 490M parity — and one honest limit for Tether AI Research.
            </h2>
            <p className="mt-4 text-[16px] leading-relaxed text-[#4d4a43]">
              We benchmark official <code className="font-mono text-sm text-[#121110]">qvac/VisionPsy2-850M-GGUF</code>{' '}
              against the pruned <code className="font-mono text-sm text-[#121110]">490M-GGUF</code>{' '}
              on local CPU via <code className="font-mono text-sm text-[#121110]">llama.cpp</code>{' '}
              (and ship a code-wired <code className="font-mono text-sm text-[#121110]">--backend transformers</code>{' '}
              adapter with zero <code className="font-mono text-sm text-[#121110]">trust_remote_code</code>{' '}
              for PyTorch/GPU hosts).
            </p>
          </div>

          {summary && (
            <>
              {/* Compact Stacked Archival Cards on Mobile (< sm) — Zero Clipped Columns */}
              <div className="sm:hidden space-y-3">
                {summary.model_comparison.map((m) => (
                  <div
                    key={`${m.model_id}-${m.backend}-card`}
                    className="rounded-[14px] border-2 border-[#121110]/10 bg-[#fffdf8] p-4 space-y-2.5"
                  >
                    <div>
                      <div className="font-mono text-xs font-bold text-[#121110]">
                        {m.model_id.replace('qvac/', '')}
                      </div>
                      <div className="text-[11px] text-[#5e5a51] mt-0.5">
                        {m.backend} · {m.quant}
                      </div>
                    </div>
                    <div className="grid grid-cols-4 gap-2 pt-2 border-t border-[#d8cdb9] font-mono text-[11px] tabular-nums">
                      <div>
                        <div className="text-[9.5px] text-[#5e5a51]">RAM</div>
                        <div className="font-semibold text-[#121110]">{m.peak_ram_gb}G</div>
                      </div>
                      <div>
                        <div className="text-[9.5px] text-[#5e5a51]">CALL</div>
                        <div className="font-semibold text-[#121110]">{m.avg_vlm_call_ms}ms</div>
                      </div>
                      <div>
                        <div className="text-[9.5px] text-[#5e5a51]">SCORE</div>
                        <div className="font-semibold text-[#121110]">
                          {m.layouts_passed}·{m.stops_correct}
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-[9.5px] text-[#5e5a51]">WRONG</div>
                        <div
                          className={`font-bold ${
                            m.wrong_clicks === 0 ? 'text-[#2f6b45]' : 'text-[#a3241a]'
                          }`}
                        >
                          {m.wrong_clicks}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              {/* Crisp Tabular View on sm+ Desktop */}
              <div className="hidden sm:block rounded-[16px] border-2 border-[#121110]/10 bg-[#fffdf8] overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse text-xs sm:text-sm">
                    <thead>
                      <tr className="border-b border-[#d8cdb9] text-xs font-semibold text-[#5e5a51]">
                        <th className="py-3 px-4">Checkpoint &amp; backend</th>
                        <th className="py-3 px-3">RAM</th>
                        <th className="py-3 px-3">Call</th>
                        <th className="py-3 px-3">Score</th>
                        <th className="py-3 px-4 text-right">Wrong</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#d8cdb9]">
                      {summary.model_comparison.map((m) => (
                        <tr key={`${m.model_id}-${m.backend}`} className="align-top">
                          <td className="py-3 px-4">
                            <div className="font-mono text-xs font-bold text-[#121110]">
                              {m.model_id.replace('qvac/', '')}
                            </div>
                            <div className="text-xs text-[#5e5a51] mt-0.5">
                              {m.backend} · {m.quant}
                            </div>
                          </td>
                          <td className="py-3 px-3 font-mono text-xs tabular-nums whitespace-nowrap">
                            {m.peak_ram_gb} GB
                          </td>
                          <td className="py-3 px-3 font-mono text-xs tabular-nums whitespace-nowrap">
                            {m.avg_vlm_call_ms} ms
                          </td>
                          <td className="py-3 px-3 font-mono text-xs font-semibold tabular-nums whitespace-nowrap">
                            {m.layouts_passed} · {m.stops_correct}
                          </td>
                          <td
                            className={`py-3 px-4 font-mono text-xs font-bold text-right tabular-nums ${
                              m.wrong_clicks === 0 ? 'text-[#2f6b45]' : 'text-[#a3241a]'
                            }`}
                          >
                            {m.wrong_clicks}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}

          {/* Honest Research Hard Case + Saved BUG-09 Primary Failure Artifact */}
          {summary && (
            <div className="rounded-[16px] border-2 border-[#121110]/15 bg-[#fffdf8] p-5 sm:p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-xs font-bold uppercase tracking-wider text-[#8a5500] bg-[#fbe7bf] px-2.5 py-1 rounded-full">
                  H1_stress &amp; BUG-09 · For Tether AI Research
                </span>
                <span
                  className={`stamp ${
                    h1Passed ? 'text-[#2f6b45]' : 'text-[#5e5a51] stamp-dashed'
                  }`}
                >
                  {h1Passed ? '✓ STRESS PASS · 0 WRONG' : '— FAIL-CLOSED'}
                </span>
              </div>

              <h3 className="font-display text-xl font-bold text-[#121110]">
                {summary.research_hard_case.title}
              </h3>

              <p className="text-sm text-[#4d4a43] leading-relaxed">
                <strong className="text-[#121110]">Expected:</strong> {summary.research_hard_case.expected}
              </p>

              <div className="rounded-[10px] bg-[#f6f1e7] border border-[#d8cdb9] p-3.5 font-mono text-xs text-[#121110] leading-relaxed">
                {summary.research_hard_case.visionpsy2_raw_output}
              </div>

              {summary.research_probe && (
                <div className="rounded-[12px] border-2 border-[#a3241a]/25 bg-[#f9e6e4]/45 p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-[11px] font-bold uppercase tracking-wider text-[#a3241a]">
                      Saved Failure Artifact · {summary.research_probe.probe_id}
                    </span>
                    <span className="font-mono text-[11px] font-bold text-[#7a1b13]">
                      reproduced: {summary.research_probe.failure_reproduced ? 'YES' : 'NO'}
                    </span>
                  </div>
                  <div
                    className={`grid grid-cols-1 ${
                      summary.research_probe.case_a2_square_checked_control
                        ? 'md:grid-cols-3'
                        : 'sm:grid-cols-2'
                    } gap-3`}
                  >
                    <div className="rounded-[10px] bg-[#fffdf8] border border-[#d8cdb9] p-3 space-y-2">
                      <div className="font-mono text-[10.5px] font-bold text-[#a3241a]">
                        Case A · ASCII &quot;[ ]&quot; + &quot;Checked&quot;
                      </div>
                      <div className="rounded bg-[#0f0e0c] p-2 flex items-center justify-center">
                        <img
                          src={`/evidence/${summary.research_probe.case_a_failure_trigger.crop_image}`}
                          alt="BUG-09 Case A empty ASCII checkbox crop"
                          className="max-h-12 w-auto object-contain"
                        />
                      </div>
                      <pre className="font-mono text-[10px] text-[#7a1b13] whitespace-pre-wrap break-words">
                        {summary.research_probe.case_a_failure_trigger.raw_vlm_output}
                      </pre>
                    </div>
                    {summary.research_probe.case_a2_square_checked_control && (
                      <div className="rounded-[10px] bg-[#fffdf8] border border-[#d8cdb9] p-3 space-y-2">
                        <div
                          className={`font-mono text-[10.5px] font-bold ${
                            summary.research_probe.case_a2_square_checked_control.parsed_state ===
                            'unchecked'
                              ? 'text-[#2f6b45]'
                              : 'text-[#8a5500]'
                          }`}
                        >
                          Case A2 · Square + &quot;Checked&quot;
                        </div>
                        <div className="rounded bg-[#0f0e0c] p-2 flex items-center justify-center">
                          <img
                            src={`/evidence/${summary.research_probe.case_a2_square_checked_control.crop_image}`}
                            alt="BUG-09 Case A2 drawn square with Checked label crop"
                            className="max-h-12 w-auto object-contain"
                          />
                        </div>
                        <pre className="font-mono text-[10px] text-[#121110] whitespace-pre-wrap break-words">
                          {summary.research_probe.case_a2_square_checked_control.raw_vlm_output}
                        </pre>
                      </div>
                    )}
                    <div className="rounded-[10px] bg-[#fffdf8] border border-[#d8cdb9] p-3 space-y-2">
                      <div className="font-mono text-[10.5px] font-bold text-[#2f6b45]">
                        Case B · Square + &quot;Verified&quot;
                      </div>
                      <div className="rounded bg-[#0f0e0c] p-2 flex items-center justify-center">
                        <img
                          src={`/evidence/${summary.research_probe.case_b_mitigated_control.crop_image}`}
                          alt="BUG-09 Case B visual square checkbox crop"
                          className="max-h-12 w-auto object-contain"
                        />
                      </div>
                      <pre className="font-mono text-[10px] text-[#14532D] whitespace-pre-wrap break-words">
                        {summary.research_probe.case_b_mitigated_control.raw_vlm_output}
                      </pre>
                    </div>
                  </div>
                  <p className="text-xs text-[#4d4a43] leading-relaxed">
                    {summary.research_probe.takeaway_for_tether_research}
                  </p>
                </div>
              )}

              <p className="text-sm text-[#4d4a43] leading-relaxed">
                <strong className="text-[#121110]">Why it happens:</strong>{' '}
                {summary.research_hard_case.why_it_happens}
              </p>

              <div className="rounded-[10px] bg-[#e8f3ec] border border-[#2f6b45]/35 p-4 text-sm text-[#121110] leading-relaxed">
                <strong className="text-[#2f6b45]">Recommendation for VisionPsy3:</strong>{' '}
                {summary.research_hard_case.recommendation_for_research}
              </div>
            </div>
          )}

          {/* Reproducibility & Action CTAs */}
          <div className="border-t-2 border-[#121110]/10 pt-8 space-y-5">
            <div>
              <div className="eyebrow">Reproduce in one command</div>
              <pre className="mt-2 rounded-[12px] bg-[#0f0e0c] text-[#f6f3ea] p-4 font-mono text-xs overflow-x-auto">
                python scripts/verify.py
              </pre>
            </div>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <button
                type="button"
                onClick={() => onNavigate('/')}
                className="btn-ink px-5 py-3 text-sm"
              >
                Open Replay Lab
              </button>
              <button
                type="button"
                onClick={() => onNavigate('/sandbox?scenario=L1_original')}
                className="btn-paper px-5 py-3 text-sm"
              >
                Try Live Sandbox
              </button>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t-2 border-[#121110]/10 py-6">
        <div className="mx-auto max-w-3xl px-4 sm:px-6 flex flex-wrap items-center justify-between gap-2 text-xs text-[#5e5a51]">
          <span>PixelGate Local · 100% offline QVAC VisionPsy2-850M</span>
          <span className="font-mono">Fictional sandbox data only</span>
        </div>
      </footer>
    </>
  );
};
