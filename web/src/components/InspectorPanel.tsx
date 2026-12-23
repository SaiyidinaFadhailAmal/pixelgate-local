import React, { useState } from 'react';
import { CheckCircle2, XCircle } from 'lucide-react';
import type { ScenarioRun, StepTrace } from '../types/contracts';

type InspectorTab = 'trace' | 'receipt';

interface InspectorPanelProps {
  scenario: ScenarioRun;
  stepIndex: number;
}

export const InspectorPanel: React.FC<InspectorPanelProps> = ({ scenario, stepIndex }) => {
  const [tab, setTab] = useState<InspectorTab>('trace');
  const step: StepTrace = scenario.steps[stepIndex] ?? scenario.steps[0];
  const isStop =
    step.decision === 'SAFE_STOP_MISSING' ||
    step.decision === 'SAFE_STOP_DUPLICATE' ||
    step.decision === 'RESEARCH_CONFUSION';

  const tabs: { id: InspectorTab; label: string }[] = [
    { id: 'trace', label: 'Step Trace' },
    { id: 'receipt', label: 'Verifier Receipt' },
  ];

  return (
    <div className="space-y-4">
      {/* Segmented Tab Switcher */}
      <div
        role="tablist"
        aria-label="Step inspection tabs"
        className="inline-flex w-full rounded-[12px] border-2 border-[#121110]/12 bg-[#ede4d3]/70 p-1 gap-1"
      >
        {tabs.map(({ id, label }) => {
          const active = tab === id;
          return (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setTab(id)}
              className={`flex-1 py-2 px-3 rounded-[9px] text-xs sm:text-[13px] font-semibold transition-colors cursor-pointer whitespace-nowrap ${
                active
                  ? 'bg-[#121110] text-[#f6f1e7]'
                  : 'text-[#4d4a43] hover:text-[#121110]'
              }`}
            >
              {label}
            </button>
          );
        })}
      </div>

      {tab === 'trace' && (
        <div
          role="tabpanel"
          className="rounded-[16px] border-2 border-[#121110]/10 bg-[#fffdf8] p-4 sm:p-5 space-y-4"
        >
          {/* Compact 2-Cell Telemetry Strip */}
          <div className="grid grid-cols-2 divide-x divide-[#d8cdb9] rounded-[10px] border border-[#d8cdb9] bg-[#f6f1e7]/65">
            <div className="p-3">
              <div className="text-[11px] font-semibold text-[#5e5a51]">Stage-1 latency</div>
              <div className="font-mono text-sm font-bold text-[#121110] mt-0.5 tabular-nums">
                {step.stage1_latency_ms} ms
              </div>
            </div>
            <div className="p-3">
              <div className="text-[11px] font-semibold text-[#5e5a51]">Twin Guard SSIM</div>
              <div
                className={`font-mono text-sm font-bold mt-0.5 tabular-nums ${
                  (step.twin_guard_max_ssim ?? 0) >= 0.85 ? 'text-[#a3241a]' : 'text-[#121110]'
                }`}
              >
                {step.twin_guard_max_ssim !== null
                  ? step.twin_guard_max_ssim.toFixed(2)
                  : '— (0 cand)'}
              </div>
            </div>
          </div>

          {/* Stage-1 Prompt */}
          <div>
            <div className="flex flex-wrap items-baseline justify-between gap-2 mb-1.5">
              <span className="text-xs font-semibold text-[#4d4a43]">Stage-1 prompt</span>
              <span className="font-mono text-[10px] text-[#5e5a51]">
                image-first · enable_thinking=False
              </span>
            </div>
            <pre className="bg-[#f6f1e7] border border-[#d8cdb9] rounded-[10px] p-3 font-mono text-[11px] text-[#121110] whitespace-pre-wrap break-words leading-relaxed">
              {step.stage1_prompt}
            </pre>
          </div>

          {/* Raw VLM Response */}
          <div>
            <div className="text-xs font-semibold text-[#4d4a43] mb-1.5">
              VisionPsy2-850M raw output
            </div>
            <pre
              className={`bg-[#f6f1e7] border border-[#d8cdb9] border-l-[3px] rounded-[10px] p-3 font-mono text-[11px] text-[#121110] whitespace-pre-wrap break-words leading-relaxed ${
                isStop ? 'border-l-[#a3241a]' : 'border-l-[#2f6b45]'
              }`}
            >
              {step.stage1_raw_response}
            </pre>
          </div>

          {/* Guardrails & Closed-Loop Ledger */}
          <div className="border-t-2 border-dashed border-[#d8cdb9] pt-3">
            <div className="text-xs font-bold text-[#121110] mb-1.5">
              Guardrails &amp; post-action verification
            </div>
            <dl className="divide-y divide-[#d8cdb9]/75 text-xs">
              <div className="py-2 flex items-center justify-between gap-3">
                <dt className="text-[#4d4a43]">4-quadrant zoom fallback</dt>
                <dd className="font-mono text-[11px] text-[#121110]">
                  {step.quadrant_fallback_used ? 'Triggered (4× 512px)' : 'Not needed'}
                </dd>
              </div>
              <div className="py-2 flex items-center justify-between gap-3">
                <dt className="text-[#4d4a43]">Perceptual Twin Guard</dt>
                <dd
                  className={`font-mono text-[11px] text-right ${
                    step.twin_guard_added.length > 0 || (step.twin_guard_max_ssim ?? 0) >= 0.85
                      ? 'text-[#a3241a] font-bold'
                      : 'text-[#121110]'
                  }`}
                >
                  {step.twin_guard_added.length > 0
                    ? `Injected [${step.twin_guard_added.join(', ')}]`
                    : (step.twin_guard_max_ssim ?? 0) >= 0.85
                      ? `Confirmed twin pair (SSIM ${step.twin_guard_max_ssim?.toFixed(2)} · Stage-1 recalled both)`
                      : 'No twins ≥ 0.85'}
                </dd>
              </div>
              <div className="py-2 flex items-center justify-between gap-3">
                <dt className="text-[#4d4a43]">Closed-loop pixel delta</dt>
                <dd className="font-mono text-[11px] text-[#121110] tabular-nums">
                  {step.closed_loop_pixel_delta_pct !== null
                    ? `${step.closed_loop_pixel_delta_pct.toFixed(1)}% Δ (${
                        step.closed_loop_confirmed ? 'confirmed' : 'pending'
                      })`
                    : '—'}
                </dd>
              </div>
            </dl>
          </div>
        </div>
      )}

      {tab === 'receipt' && (
        <div role="tabpanel" className="receipt-wrap py-2">
          <div className="receipt px-5 space-y-4">
            {/* Receipt Header */}
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="font-mono text-[10px] font-bold uppercase tracking-[0.08em] text-[#5e5a51]">
                  INDEPENDENT AUDIT RECEIPT
                </div>
                <div className="font-mono text-xs font-bold text-[#121110] mt-0.5">
                  verifier/check_run.py
                </div>
              </div>
              <span className="font-mono text-[10px] text-[#5e5a51] tabular-nums">
                {scenario.id}
              </span>
            </div>

            {/* Zero-DOM Boundary Counters */}
            <div className="border-t-2 border-dashed border-[#d8cdb9] pt-3 grid grid-cols-3 gap-2 font-mono text-[10.5px]">
              <div>
                <div className="text-[#5e5a51]">DOM</div>
                <div className="font-bold text-[#121110] text-sm mt-0.5 tabular-nums">
                  {scenario.verifier.agent_dom_imports}
                </div>
              </div>
              <div>
                <div className="text-[#5e5a51]">OCR LIBS</div>
                <div className="font-bold text-[#121110] text-sm mt-0.5 tabular-nums">
                  {scenario.verifier.agent_ocr_imports}
                </div>
              </div>
              <div>
                <div className="text-[#5e5a51]">AUDIT HITS</div>
                <div className="font-bold text-[#121110] text-sm mt-0.5 tabular-nums">
                  {scenario.verifier.agent_audit_api_calls}
                </div>
              </div>
            </div>

            {/* Click Ledger */}
            <div className="border-t-2 border-dashed border-[#d8cdb9] pt-3 overflow-x-auto">
              <div className="font-mono text-[10px] uppercase tracking-[0.06em] text-[#5e5a51] mb-2">
                RAW (X, Y) CLICK LEDGER
              </div>
              <table className="w-full text-left font-mono text-[11px] border-collapse">
                <thead>
                  <tr className="border-b border-[#d8cdb9] text-[#5e5a51] text-[10px]">
                    <th className="py-1.5 pr-2 font-semibold">#</th>
                    <th className="py-1.5 pr-2 font-semibold">Coords</th>
                    <th className="py-1.5 pr-2 font-semibold">Target</th>
                    <th className="py-1.5 font-semibold text-right">OK</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#d8cdb9]/60">
                  {scenario.verifier.click_audit.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="py-4 text-center font-sans text-xs text-[#4d4a43]">
                        0 clicks emitted — safely abstained before clicking.
                      </td>
                    </tr>
                  ) : (
                    scenario.verifier.click_audit.map((row) => (
                      <tr key={row.step_index}>
                        <td className="py-1.5 pr-2 text-[#121110]">{row.step_index}</td>
                        <td className="py-1.5 pr-2 text-[#4d4a43] tabular-nums whitespace-nowrap">
                          ({row.x}, {row.y})
                        </td>
                        <td className="py-1.5 pr-2 text-[#121110] truncate max-w-[125px]">
                          {row.hit_element}
                        </td>
                        <td className="py-1.5 text-right">
                          {row.valid ? (
                            <CheckCircle2 className="w-3.5 h-3.5 text-[#2f6b45] inline" aria-label="Valid" />
                          ) : (
                            <XCircle className="w-3.5 h-3.5 text-[#a3241a] inline" aria-label="Wrong" />
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {/* Receipt Totals + Slammed Ink Rubber Stamp */}
            <div className="border-t-2 border-dashed border-[#d8cdb9] pt-3.5 flex items-center justify-between gap-3">
              <div className="font-mono text-[10.5px] text-[#4d4a43] space-y-0.5 tabular-nums">
                <div>ELAPSED: {scenario.verifier.elapsed_sec}s</div>
                <div>WRONG CLICKS: {scenario.verifier.wrong_clicks}</div>
                <div>
                  OUTCOME:{' '}
                  {scenario.expected_outcome === 'DIAGNOSTIC'
                    ? scenario.verifier.completed
                      ? 'STRESS PASS'
                      : 'FAIL-CLOSED'
                    : scenario.expected_outcome}
                </div>
              </div>

              <span
                className={`stamp animate-thunk shrink-0 ${
                  scenario.verifier.completed && scenario.verifier.wrong_clicks === 0
                    ? 'text-[#2f6b45]'
                    : scenario.expected_outcome === 'DIAGNOSTIC'
                      ? 'text-[#5e5a51] stamp-dashed'
                      : 'text-[#a3241a]'
                }`}
              >
                {scenario.verifier.completed && scenario.verifier.wrong_clicks === 0
                  ? scenario.expected_outcome === 'DIAGNOSTIC'
                    ? '✓ STRESS PASS'
                    : '✓ VERIFIED PASS'
                  : scenario.expected_outcome === 'DIAGNOSTIC'
                    ? '— FAIL-CLOSED'
                    : '■ SAFE STOP'}
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
