import React, { useEffect, useState } from 'react';
import type { BenchmarkSummary, SandboxScenarioId } from './types/contracts';
import { fetchBenchmarkSummary, getCachedBenchmarkSummary } from './lib/api';
import { SiteHeader } from './components/SiteHeader';
import { MissionControlHud } from './components/MissionControlHud';
import { MeridianSandbox } from './components/MeridianSandbox';
import { MethodPage } from './components/MethodPage';

const VALID_SANDBOX_SCENARIOS: SandboxScenarioId[] = [
  'L1_original',
  'L2_mirrored',
  'L3_rearranged',
  'T1_missing',
  'T2_duplicate',
  'H1_stress',
];

function parseRoute() {
  const { pathname, search, hash } = window.location;
  const params = new URLSearchParams(search);
  const rawScenario = params.get('scenario') as SandboxScenarioId | null;
  const scenario: SandboxScenarioId =
    rawScenario && VALID_SANDBOX_SCENARIOS.includes(rawScenario) ? rawScenario : 'L1_original';
  const harness = params.get('harness') === '1';
  const runToken = params.get('run_token') ?? undefined;
  const page: 'lab' | 'method' | 'sandbox' = pathname.startsWith('/sandbox')
    ? 'sandbox'
    : pathname.startsWith('/method')
      ? 'method'
      : 'lab';
  return { page, scenario, harness, runToken, hash };
}

export const App: React.FC = () => {
  const [route, setRoute] = useState(parseRoute);
  const [summary, setSummary] = useState<BenchmarkSummary | null>(() =>
    getCachedBenchmarkSummary()
  );
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchBenchmarkSummary()
      .then((data) => {
        if (active) setSummary(data);
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : 'Failed to load benchmark evidence');
        }
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const onPop = () => {
      const next = parseRoute();
      setRoute(next);
      if (next.hash) {
        const targetId = next.hash.replace('#', '');
        window.requestAnimationFrame(() => {
          document.getElementById(targetId)?.scrollIntoView({ behavior: 'smooth' });
        });
      }
    };
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);

  const navigate = (url: string) => {
    window.history.pushState({}, '', url);
    const next = parseRoute();
    setRoute(next);
    if (next.hash) {
      const targetId = next.hash.replace('#', '');
      window.requestAnimationFrame(() => {
        document.getElementById(targetId)?.scrollIntoView({ behavior: 'smooth' });
      });
    } else {
      window.scrollTo({ top: 0, behavior: 'instant' });
    }
  };

  // Pure headless harness mode for automated pure-pixel agent capture (?harness=1)
  if (route.page === 'sandbox' && route.harness) {
    return (
      <MeridianSandbox
        initialScenario={route.scenario}
        harnessMode={true}
        runToken={route.runToken}
      />
    );
  }

  const previewNote =
    summary?.data_source === 'mock_p5_preview'
      ? 'Preview fixtures loaded — replaced automatically by real local CPU benchmark JSON during verification.'
      : null;

  return (
    <div className="min-h-screen bg-[#f6f1e7] text-[#121110] flex flex-col">
      {/* Persistent SiteHeader — never flickers, shifts, or unmounts between tabs */}
      <SiteHeader
        activeRoute={route.page}
        onNavigate={navigate}
        previewNote={previewNote}
      />

      <div key={route.page} className="flex-1 flex flex-col animate-route-enter">
        {route.page === 'sandbox' ? (
          <MeridianSandbox
            initialScenario={route.scenario}
            harnessMode={false}
            runToken={route.runToken}
          />
        ) : route.page === 'method' ? (
          <MethodPage summary={summary} onNavigate={navigate} />
        ) : (
          <MissionControlHud
            summary={summary}
            error={error}
            onNavigate={navigate}
            onOpenSandbox={(scenario) => navigate(`/sandbox?scenario=${scenario}`)}
          />
        )}
      </div>
    </div>
  );
};

export default App;
