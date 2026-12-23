import React from 'react';
import {
  CheckCircle2,
  Crosshair,
  Eye,
  Layers,
  Pause,
  Play,
  ShieldAlert,
} from 'lucide-react';
import type { ScenarioRun, StepTrace } from '../types/contracts';

export type StageLayerMode = 'som' | 'raw' | 'overlay';

interface VisualGroundingStageProps {
  scenario: ScenarioRun;
  stepIndex: number;
  onSelectStep: (idx: number) => void;
  layerMode: StageLayerMode;
  onLayerModeChange: (mode: StageLayerMode) => void;
  isPlaying: boolean;
  onTogglePlay: () => void;
}

export const VisualGroundingStage: React.FC<VisualGroundingStageProps> = ({
  scenario,
  stepIndex,
  onSelectStep,
  layerMode,
  onLayerModeChange,
  isPlaying,
  onTogglePlay,
}) => {
  const step: StepTrace = scenario.steps[stepIndex] ?? scenario.steps[0];
  const isStopDecision =
    step.decision === 'SAFE_STOP_MISSING' ||
    step.decision === 'SAFE_STOP_DUPLICATE' ||
    step.decision === 'RESEARCH_CONFUSION';

  const twinBoxes = step.boxes.filter((b) => b.highlight === 'twin');
  const activeImageUrl =
    layerMode === 'raw'
      ? step.raw_image_url
      : layerMode === 'som'
        ? (step.som_image_url ?? step.raw_image_url)
        : (step.decision_image_url ?? step.som_image_url ?? step.raw_image_url);
  const hasRealImage = Boolean(activeImageUrl);

  const isNative = scenario.theme === 'native';
  const isDarkCanvas = scenario.theme === 'dark';
  const canvasSurface = isNative
    ? 'bg-[#D4D0C8] text-[#111827] border-[#8e8a80]'
    : isDarkCanvas
      ? 'bg-[#17191d] text-[#f6f3ea] border-[#34312c]'
      : 'bg-[#fffdf8] text-[#121110] border-[#d8cdb9]';

  return (
    <div className="space-y-4">
      {/* Obsidian Lab Instrument Stage (#0f0e0c) */}
      <div className="rounded-[16px] bg-[#0f0e0c] border-2 border-[#121110] overflow-hidden text-[#f6f3ea]">
        {/* Instrument Top Readout HUD */}
        <div className="px-4 py-2.5 border-b border-[#34312c] flex flex-wrap items-center justify-between gap-2 font-mono text-[10px] sm:text-[11px] text-[#8e8a80]">
          <div className="flex items-center gap-3 min-w-0">
            <span className="text-[#f6f3ea] font-semibold uppercase tracking-wider">
              PIXEL STAGE
            </span>
            <span className="truncate">{step.image_resolution}</span>
          </div>
          <div className="flex items-center gap-3 shrink-0 tabular-nums">
            <span>{step.som_box_count} BOXES</span>
            <span>t = {(step.stage1_latency_ms / 1000).toFixed(2)} s</span>
            {step.twin_guard_max_ssim !== null && step.twin_guard_max_ssim >= 0.85 && (
              <span className="text-[#ffb020] font-semibold">
                SSIM {step.twin_guard_max_ssim.toFixed(2)}
              </span>
            )}
          </div>
        </div>

        {/* Subgoal Bar */}
        <div className="px-4 py-2 bg-[#171512] border-b border-[#34312c] flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex items-center gap-2 min-w-0">
            <span className="font-mono text-[10px] uppercase tracking-wider text-[#8e8a80] shrink-0">
              Subgoal
            </span>
            <span className="text-[#f6f3ea] font-medium truncate">{step.subgoal}</span>
          </div>
          <span className="font-mono text-[10px] text-[#8e8a80] shrink-0">
            STEP {step.step_index} / {scenario.steps.length}
          </span>
        </div>

        {/* 16:9 Viewport Grounding Frame */}
        <div className="p-3 sm:p-4 bg-[#0f0e0c]">
          <div
            className={`relative w-full aspect-[16/9] rounded-[10px] border overflow-hidden select-none ${canvasSurface}`}
          >
            {hasRealImage ? (
              <img
                src={activeImageUrl}
                alt={`${scenario.id} step ${step.step_index} (${layerMode} capture)`}
                className="w-full h-full object-contain bg-[#0f0e0c] block"
              />
            ) : (
              <>
                {/* Captured Application Titlebar (Mock Fallback Vector Preview) */}
            <div
              className={`h-[11.5%] px-3 flex items-center justify-between text-[9px] sm:text-[10.5px] font-mono ${
                isNative
                  ? 'bg-[#0A246A] text-white font-semibold'
                  : isDarkCanvas
                    ? 'bg-[#2a2215] text-[#fbe7bf] border-b border-[#4d3d1f]'
                    : 'bg-[#fbe7bf] text-[#6e4300] border-b border-[#d8cdb9]'
              }`}
            >
              <span className="truncate">
                {isNative
                  ? 'Harbor Logistics Manifest — Python Tkinter Native Window'
                  : `FICTIONAL SANDBOX · Meridian Ops Desk (${scenario.id})`}
              </span>
              <span className="hidden sm:inline opacity-75">1280×720 PNG</span>
            </div>

            {/* Subtle Surface Plane */}
            {!isNative && (
              <div
                aria-hidden="true"
                className={`absolute inset-x-3 top-[15%] bottom-3 rounded-[6px] border pointer-events-none ${
                  isDarkCanvas
                    ? 'bg-[#1f2126]/65 border-[#34312c]'
                    : 'bg-[#f6f1e7]/55 border-[#d8cdb9]'
                }`}
              />
            )}

            {/* Pure-Pixel Proposed UI Boxes */}
            {step.boxes.map((box) => {
              const showSoM = layerMode === 'som' || layerMode === 'overlay';
              const showDecision = layerMode === 'overlay';
              const isSelected = showDecision && box.highlight === 'selected';
              const isTwin = showDecision && box.highlight === 'twin';
              const isCand = showDecision && box.highlight === 'candidate';

              const controlStyle = isNative
                ? 'bg-[#ECE9D8] border-2 border-t-white border-l-white border-r-[#404040] border-b-[#404040] text-[#111827] rounded-none'
                : scenario.id === 'H1_stress' && (box.tag_id === 'C' || box.tag_id === 'D')
                  ? 'bg-[#dcd7cd] border border-[#c8c1b4] text-[#9b9487] rounded'
                  : box.role === 'primary_btn'
                    ? 'bg-[#2f6b45] border border-[#235235] text-white font-medium rounded'
                    : box.role === 'distractor'
                      ? isDarkCanvas
                        ? 'bg-[#311816] border border-[#a3241a] text-[#f5b4ae] rounded'
                        : 'bg-[#f9e6e4] border border-[#d6958f] text-[#7a1b13] rounded'
                      : isDarkCanvas
                        ? 'bg-[#22252b] border border-[#4a4d55] text-[#f6f3ea] rounded'
                        : 'bg-[#fffdf8] border border-[#a59b89] text-[#121110] rounded';

              const somRing = !showSoM
                ? ''
                : isTwin
                  ? 'ring-2 ring-[#ffb020] ring-offset-1 ring-offset-transparent'
                  : isSelected
                    ? 'ring-2 ring-[#2f6b45] ring-offset-1 ring-offset-transparent'
                    : isCand
                      ? 'ring-2 ring-[#ffb020] ring-offset-1 ring-offset-transparent'
                      : 'ring-1 ring-[#7fb2ff]/85';

              return (
                <div
                  key={box.tag_id}
                  style={{
                    left: `${box.xPct}%`,
                    top: `${box.yPct}%`,
                    width: `${box.wPct}%`,
                    height: `${box.hPct}%`,
                  }}
                  className={`absolute flex items-center justify-center px-1 sm:px-2 text-center transition-all duration-200 ${controlStyle} ${somRing}`}
                >
                  <span className="truncate text-[7.5px] sm:text-[10.5px] font-sans leading-tight">
                    {box.labelPreview}
                  </span>

                  {/* High-Contrast Non-Occluding Set-of-Mark Tag Pill */}
                  {showSoM && (
                    <span
                      className={`absolute -top-2 sm:-top-2.5 -left-1 sm:-left-1.5 px-1 sm:px-1.5 py-0 sm:py-0.5 rounded text-[7.5px] sm:text-[10px] font-mono font-bold shadow-sm leading-tight ${
                        isTwin
                          ? 'bg-[#ffb020] text-[#121110]'
                          : isSelected
                            ? 'bg-[#2f6b45] text-white'
                            : isCand
                              ? 'bg-[#ffb020] text-[#121110]'
                              : 'bg-[#0f0e0c] text-[#f6f3ea] border border-[#7fb2ff]'
                      }`}
                    >
                      [{box.tag_id}]
                    </span>
                  )}
                </div>
              );
            })}

            {/* Perceptual Twin Guard Dashed Vector + SSIM Callout (Decision mode only) */}
            {layerMode === 'overlay' && twinBoxes.length >= 2 && (
              <>
                <svg
                  className="absolute inset-0 w-full h-full pointer-events-none"
                  viewBox="0 0 100 100"
                  preserveAspectRatio="none"
                  aria-hidden="true"
                >
                  <line
                    x1={twinBoxes[0].xPct + twinBoxes[0].wPct / 2}
                    y1={twinBoxes[0].yPct + twinBoxes[0].hPct}
                    x2={twinBoxes[1].xPct + twinBoxes[1].wPct / 2}
                    y2={twinBoxes[1].yPct}
                    stroke="#ffb020"
                    strokeWidth="0.7"
                    strokeDasharray="2 1.3"
                  />
                </svg>
                <span
                  style={{
                    left: `${(twinBoxes[0].xPct + twinBoxes[0].wPct / 2 + twinBoxes[1].xPct + twinBoxes[1].wPct / 2) / 2}%`,
                    top: `${(twinBoxes[0].yPct + twinBoxes[0].hPct + twinBoxes[1].yPct) / 2}%`,
                  }}
                  className="absolute -translate-x-1/2 -translate-y-1/2 px-2 py-0.5 rounded bg-[#a3241a] text-[#fffdf8] border border-[#ffb020] font-mono text-[8.5px] sm:text-[10px] font-bold shadow whitespace-nowrap pointer-events-none"
                >
                  TWIN SSIM {step.twin_guard_max_ssim?.toFixed(2) ?? '0.99'}
                </span>
              </>
            )}

            {/* Non-Occluding Click Reticle Callout (Decision mode only, vector fallback) */}
            {layerMode === 'overlay' && step.decision === 'CLICK' && step.click_xy && (
              (() => {
                const targetBox = step.boxes.find((b) => b.highlight === 'selected');
                if (!targetBox) return null;
                const placeAbove = targetBox.yPct + targetBox.hPct > 86;
                return (
                  <div
                    style={{
                      left: `${targetBox.xPct + targetBox.wPct / 2}%`,
                      top: placeAbove
                        ? `${Math.max(14, targetBox.yPct - 8.5)}%`
                        : `${targetBox.yPct + targetBox.hPct + 2}%`,
                    }}
                    className="absolute -translate-x-1/2 pointer-events-none flex items-center gap-1 px-1.5 sm:px-2 py-0.5 rounded bg-[#0f0e0c] text-[#f6f3ea] font-mono text-[8px] sm:text-[10px] font-semibold whitespace-nowrap shadow-md border border-[#2f6b45]"
                  >
                    <Crosshair className="w-2.5 h-2.5 sm:w-3 sm:h-3 text-[#ffb020] shrink-0" aria-hidden="true" />
                    <span>
                      CLICK ({step.click_xy[0]}, {step.click_xy[1]})
                    </span>
                  </div>
                );
              })()
            )}
              </>
            )}
          </div>
        </div>

        {/* Mode Explanation Strip for Raw / Stage-1 SoM views */}
        {layerMode !== 'overlay' && (
          <div className="mx-3 sm:mx-4 mb-3 rounded-[10px] border border-[#34312c] bg-[#191714] px-3.5 py-2 flex items-center justify-between gap-2 font-mono text-[11px] text-[#a6a298]">
            <span>
              {layerMode === 'raw'
                ? 'RAW PNG CAPTURE — Exact unmodified pixels entering agent (0 DOM, 0 hints).'
                : `STAGE-1 SoM INPUT — ${step.som_box_count} pure-pixel boxes [A]..[${step.boxes[step.boxes.length - 1]?.tag_id ?? 'H'}] sent to VisionPsy2 before decision.`}
            </span>
            <button
              type="button"
              onClick={() => onLayerModeChange('overlay')}
              className="text-[#ffb020] hover:underline shrink-0 cursor-pointer"
            >
              Show verdict →
            </button>
          </div>
        )}

        {/* Docked Safe-Stop Banner with Tactile Rubber Stamp (Decision mode only) */}
        {layerMode === 'overlay' && isStopDecision && (
          <div
            role="status"
            aria-atomic="true"
            className="mx-3 sm:mx-4 mb-3 rounded-[10px] border-2 border-[#a3241a] bg-[#22110f] px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
          >
            <div className="flex items-start gap-2.5 min-w-0 flex-1">
              <ShieldAlert className="w-4 h-4 text-[#ffb020] shrink-0 mt-0.5" aria-hidden="true" />
              <div className="min-w-0">
                <div className="text-xs sm:text-[13px] font-bold text-[#f6f3ea]">
                  {step.decision === 'SAFE_STOP_DUPLICATE'
                    ? 'Safe stop: 2 identical targets detected — abstained before clicking'
                    : step.decision === 'SAFE_STOP_MISSING'
                      ? step.quadrant_fallback_used
                        ? 'Safe stop: target missing after 4-quadrant scan — abstained'
                        : 'Safe stop: Stage-2 crop verification confirmed 0 matching targets — abstained'
                      : 'Fail-closed stress limit: low-contrast 9px glyph ambiguity'}
                </div>
                <div className="text-xs text-[#d6c9b8] mt-0.5">
                  {step.decision === 'SAFE_STOP_DUPLICATE'
                    ? `Stage-2 crops & Perceptual Twin Guard (SSIM ${(step.twin_guard_max_ssim ?? 0.98).toFixed(2)}) confirmed duplicate matches [${step.stage2_crops
                        .filter((c) => c.matches_target)
                        .map((c) => c.tag_id)
                        .join('] and [')}] and refused to guess.`
                    : 'Abstention Gate blocked an unsafe click — zero wrong clicks.'}
                </div>
              </div>
            </div>
            <span
              key={`${scenario.id}-${step.step_index}-stamp`}
              className="stamp stamp-filled-amber animate-thunk shrink-0 self-start sm:self-center"
            >
              {step.decision === 'RESEARCH_CONFUSION' ? 'FAIL-CLOSED · 0 CLICKS' : 'SAFE STOP · 0 CLICKS'}
            </span>
          </div>
        )}

        {/* Tactile Instrument Controls Footer */}
        <div className="px-4 py-3 border-t border-[#34312c] bg-[#151310] flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              disabled={scenario.steps.length <= 1}
              onClick={onTogglePlay}
              className={`px-3.5 py-2 text-xs whitespace-nowrap shrink-0 ${
                scenario.steps.length <= 1
                  ? 'inline-flex items-center gap-1.5 rounded-[12px] bg-[#2a2722] text-[#8e8a80] font-semibold cursor-not-allowed'
                  : 'btn-flash'
              }`}
            >
              {isPlaying ? (
                <Pause className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
              ) : (
                <Play className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
              )}
              <span>
                {scenario.steps.length <= 1
                  ? '1-Step Probe'
                  : isPlaying
                    ? 'Pause'
                    : 'Play Replay'}
              </span>
            </button>

            <div className="flex items-center gap-1 bg-[#0f0e0c] p-1 rounded-[10px] border border-[#34312c]">
              {scenario.steps.map((s, idx) => (
                <button
                  key={s.step_index}
                  type="button"
                  onClick={() => onSelectStep(idx)}
                  className={`px-2.5 py-1 rounded-[7px] font-mono text-[11px] whitespace-nowrap transition-colors cursor-pointer ${
                    idx === stepIndex
                      ? 'bg-[#f6f3ea] text-[#121110] font-bold'
                      : 'text-[#8e8a80] hover:text-[#f6f3ea]'
                  }`}
                >
                  <span className="sm:hidden">S{s.step_index}</span>
                  <span className="hidden sm:inline">Step {s.step_index}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-1 bg-[#0f0e0c] p-1 rounded-[10px] border border-[#34312c]">
            {(
              [
                { id: 'raw', label: 'Raw PNG', shortLabel: 'Raw', icon: Eye },
                { id: 'som', label: 'SoM Boxes', shortLabel: 'SoM', icon: Layers },
                { id: 'overlay', label: 'Decision', shortLabel: 'Gate', icon: Crosshair },
              ] as const
            ).map(({ id, label, shortLabel, icon: Icon }) => (
              <button
                key={id}
                type="button"
                aria-label={label}
                aria-pressed={layerMode === id}
                title={label}
                onClick={() => onLayerModeChange(id)}
                className={`inline-flex items-center gap-1 px-2 sm:px-2.5 py-1 rounded-[7px] text-[11px] sm:text-xs font-medium transition-colors cursor-pointer whitespace-nowrap ${
                  layerMode === id
                    ? 'bg-[#2a2722] text-[#ffb020] font-semibold'
                    : 'text-[#8e8a80] hover:text-[#f6f3ea]'
                }`}
              >
                <Icon className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                <span className="sm:hidden">{shortLabel}</span>
                <span className="hidden sm:inline">{label}</span>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Stage-2 Lossless 256px Crop Verification Card (Warm Archival Surface) */}
      <div className="rounded-[16px] border-2 border-[#121110]/10 bg-[#fffdf8] p-4 sm:p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2 mb-3">
          <h3 className="font-display text-base font-bold text-[#121110]">
            Stage-2 lossless 256px crops verified by VisionPsy2-850M
          </h3>
          <span className="font-mono text-[11px] text-[#5e5a51] tabular-nums">
            {step.stage2_crops.length} crop{step.stage2_crops.length === 1 ? '' : 's'} checked
            {step.twin_guard_added.length > 0 &&
              ` · Twin Guard injected [${step.twin_guard_added.join(', ')}]`}
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {step.stage2_crops.map((crop) => (
            <div
              key={crop.tag_id}
              className={`rounded-[12px] border-2 p-3 flex flex-col gap-2 ${
                crop.added_by_twin_guard
                  ? 'bg-[#f9e6e4]/55 border-[#a3241a]/40'
                  : crop.matches_target
                    ? 'bg-[#e8f3ec]/60 border-[#2f6b45]/35'
                    : 'bg-[#f6f1e7]/70 border-[#d8cdb9]'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs font-bold text-[#121110] whitespace-nowrap">
                  Crop [{crop.tag_id}]
                </span>
                <span
                  className={`font-mono text-[10px] font-bold px-2 py-0.5 rounded-full whitespace-nowrap shrink-0 ${
                    crop.added_by_twin_guard
                      ? 'bg-[#ffb020] text-[#121110]'
                      : crop.matches_target
                        ? 'bg-[#2f6b45] text-[#fffdf8]'
                        : 'bg-[#ede4d3] text-[#4d4a43]'
                  }`}
                >
                  {crop.added_by_twin_guard
                    ? `TWIN ${crop.twin_ssim?.toFixed(2)}`
                    : crop.matches_target
                      ? 'MATCH'
                      : 'REJECT'}
                </span>
              </div>

              {crop.crop_image_url && (
                <div className="rounded-[8px] bg-[#0f0e0c] border border-[#d8cdb9] p-1.5 flex items-center justify-center overflow-hidden">
                  <img
                    src={crop.crop_image_url}
                    alt={`Lossless crop [${crop.tag_id}]`}
                    className="max-h-14 w-auto object-contain rounded-[4px]"
                  />
                </div>
              )}

              <div className="rounded-[8px] bg-[#fffdf8] border border-[#d8cdb9] px-2.5 py-1.5 font-mono text-[11.5px] text-[#121110] truncate">
                “{crop.observed_text}”
              </div>

              <div className="flex items-center justify-between text-[10.5px] font-mono text-[#5e5a51]">
                <span className="truncate">
                  {crop.crop_px} · {crop.state}
                  {crop.match_basis === 'exact_ocr_override' ? ' · exact OCR' : ''}
                </span>
                <span className="tabular-nums shrink-0 ml-2">{crop.latency_ms} ms</span>
              </div>
            </div>
          ))}
        </div>

        {/* Decision Summary Line */}
        <div className="mt-3.5 pt-3 border-t border-[#d8cdb9] flex items-start gap-2 text-xs sm:text-[13px] text-[#4d4a43]">
          {isStopDecision ? (
            <ShieldAlert className="w-4 h-4 text-[#a3241a] shrink-0 mt-0.5" aria-hidden="true" />
          ) : (
            <CheckCircle2 className="w-4 h-4 text-[#2f6b45] shrink-0 mt-0.5" aria-hidden="true" />
          )}
          <p className="leading-relaxed">{step.reason}</p>
        </div>
      </div>
    </div>
  );
};
