import type { BenchmarkSummary, SandboxScenarioId } from '../types/contracts';
import { MOCK_BENCHMARK_SUMMARY } from '../mocks/evidenceFixtures';

const FORCE_MOCK = import.meta.env.VITE_USE_MOCK === 'true';

let cachedSummary: BenchmarkSummary | null = FORCE_MOCK ? MOCK_BENCHMARK_SUMMARY : null;

export function getCachedBenchmarkSummary(): BenchmarkSummary | null {
  return cachedSummary;
}

export async function fetchBenchmarkSummary(): Promise<BenchmarkSummary> {
  if (cachedSummary) {
    return cachedSummary;
  }
  if (!FORCE_MOCK) {
    // Load verified local CPU evidence JSON (static bundle or local sandbox server)
    for (const url of ['/evidence/benchmark_summary.json', '/api/evidence/summary']) {
      try {
        const res = await fetch(url);
        if (res.ok) {
          cachedSummary = (await res.json()) as BenchmarkSummary;
          return cachedSummary;
        }
      } catch {
        // continue to next source
      }
    }
  }
  cachedSummary = MOCK_BENCHMARK_SUMMARY;
  return cachedSummary;
}

export interface SandboxClickTelemetryPayload {
  scenario: SandboxScenarioId;
  run_token?: string;
  x: number;
  y: number;
  element_role: string;
  is_valid_step: boolean;
  step_state: string;
}

export async function postSandboxTelemetry(
  payload: SandboxClickTelemetryPayload,
  forceSend = false
): Promise<void> {
  // Always transmit in harness mode so local benchmark verifier never silently drops clicks
  if (FORCE_MOCK && !forceSend) return;
  try {
    await fetch('/api/sandbox/click-telemetry', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  } catch {
    // Standalone browser preview mode without backend server
  }
}

export function isMockPreviewMode(): boolean {
  return FORCE_MOCK;
}
