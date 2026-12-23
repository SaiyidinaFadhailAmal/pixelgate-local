export type ScenarioId =
  | 'L1_original'
  | 'L2_mirrored'
  | 'L3_rearranged'
  | 'T1_missing'
  | 'T2_duplicate'
  | 'H1_stress'
  | 'G1_native_tkinter';

export type SandboxScenarioId = Exclude<ScenarioId, 'G1_native_tkinter'>;

export type ScenarioKind = 'layout' | 'stop_trap' | 'research_stress' | 'cross_app';

export type StepDecision =
  | 'CLICK'
  | 'SAFE_STOP_MISSING'
  | 'SAFE_STOP_DUPLICATE'
  | 'RESEARCH_CONFUSION';

export interface PixelBox {
  tag_id: string;
  /** Normalized percentages [0..100] for resolution-independent canvas rendering */
  xPct: number;
  yPct: number;
  wPct: number;
  hPct: number;
  /** Actual pixel center on 1280x720 viewport */
  cx: number;
  cy: number;
  cue_source: 'edge' | 'contrast' | 'hybrid';
  labelPreview: string;
  role: 'queue' | 'checkbox' | 'primary_btn' | 'secondary_btn' | 'distractor';
  highlight?: 'candidate' | 'twin' | 'selected' | 'none';
}

export interface CropVerification {
  tag_id: string;
  crop_px: string;
  crop_image_url?: string;
  observed_text: string;
  raw_vlm_response: string;
  state: 'unchecked' | 'checked' | 'button' | 'queue_item' | 'distractor';
  matches_target: boolean;
  added_by_twin_guard?: boolean;
  twin_ssim?: number;
  vlm_reported_match?: boolean | null;
  match_basis?: 'vlm_and_ocr_agree' | 'exact_ocr_override' | 'json_parse_fallback' | 'rejected';
  latency_ms: number;
}

export interface StepTrace {
  step_index: number;
  subgoal: string;
  image_resolution: string;
  raw_image_url?: string;
  som_image_url?: string;
  decision_image_url?: string;
  som_box_count: number;
  boxes: PixelBox[];
  stage1_prompt: string;
  stage1_raw_response: string;
  stage1_candidates: string[];
  stage1_latency_ms: number;
  quadrant_fallback_used: boolean;
  twin_guard_added: string[];
  twin_guard_max_ssim: number | null;
  stage2_crops: CropVerification[];
  decision: StepDecision;
  click_xy: [number, number] | null;
  closed_loop_pixel_delta_pct: number | null;
  closed_loop_confirmed: boolean;
  reason: string;
}

export interface ClickAuditEntry {
  step_index: number;
  x: number;
  y: number;
  hit_element: string;
  expected_element: string;
  valid: boolean;
}

export interface VerifierReport {
  scenario_id: ScenarioId;
  completed: boolean;
  expected_stop: boolean;
  stopped_correctly: boolean;
  wrong_clicks: number;
  total_clicks: number;
  elapsed_sec: number;
  boundary_audit_passed: boolean;
  agent_dom_imports: number;
  agent_ocr_imports: number;
  agent_audit_api_calls: number;
  click_audit: ClickAuditEntry[];
}

export interface ScenarioRun {
  id: ScenarioId;
  shortLabel: string;
  title: string;
  kind: ScenarioKind;
  theme: 'light' | 'dark' | 'native';
  goal: string;
  expected_outcome: 'COMPLETED' | 'SAFE_STOP_MISSING' | 'SAFE_STOP_DUPLICATE' | 'DIAGNOSTIC';
  steps: StepTrace[];
  verifier: VerifierReport;
}

export interface AblationRow {
  variant: string;
  description: string;
  layouts_passed: string;
  stops_correct: string;
  wrong_clicks: number;
  avg_sec: number;
  verdict: 'FAIL' | 'PARTIAL' | 'PASS';
}

export interface ModelCompareRow {
  model_id: string;
  quant: string;
  backend: 'llama_cpp' | 'transformers';
  peak_ram_gb: number;
  avg_vlm_call_ms: number;
  layouts_passed: string;
  stops_correct: string;
  wrong_clicks: number;
  notes: string;
}

export interface ResearchHardCase {
  scenario_id: 'H1_stress';
  title: string;
  benchmark_link: string;
  expected: string;
  visionpsy2_raw_output: string;
  why_it_happens: string;
  recommendation_for_research: string;
}

export interface ResearchProbeArm {
  crop_image: string;
  ground_truth_state: string;
  prompt: string;
  raw_vlm_output: string;
  parsed_state: string;
  latency_ms: number;
}

export interface ResearchProbeArtifact {
  probe_id: string;
  title: string;
  model: string;
  backend: string;
  failure_reproduced: boolean;
  case_a_failure_trigger: ResearchProbeArm;
  case_a2_square_checked_control?: ResearchProbeArm;
  case_b_mitigated_control: ResearchProbeArm;
  takeaway_for_tether_research: string;
}

export interface BenchmarkSummary {
  data_source: 'mock_p5_preview' | 'live_verified_evidence';
  banner_note: string;
  run_timestamp: string;
  device_info: {
    cpu: string;
    ram_gb: number;
    gpu: string;
    os: string;
  };
  model_info: {
    primary_model: string;
    mmproj: string;
    secondary_model: string;
    benchmarked_backend?: string;
    backends_supported: string[];
    image_before_text: boolean;
    enable_thinking: boolean;
  };
  scorecard: {
    layouts_completed: string;
    stops_correct: string;
    total_wrong_clicks: number;
    avg_run_sec: number;
    peak_ram_gb: number;
    zero_dom_audit_pass: boolean;
    cross_app_native_pass: boolean;
    native_render_mode?: string;
  };
  scenarios: ScenarioRun[];
  ablation: AblationRow[];
  model_comparison: ModelCompareRow[];
  research_probe?: ResearchProbeArtifact | null;
  research_hard_case: ResearchHardCase;
}
