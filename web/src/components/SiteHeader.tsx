import React from 'react';

export type ActiveRoute = 'lab' | 'method' | 'sandbox';

interface SiteHeaderProps {
  activeRoute: ActiveRoute;
  onNavigate: (url: string) => void;
  previewNote?: string | null;
}

export const SiteHeader: React.FC<SiteHeaderProps> = ({
  activeRoute,
  onNavigate,
  previewNote,
}) => {
  const navItems: { id: ActiveRoute; label: string; shortLabel: string; href: string }[] = [
    { id: 'lab', label: 'Replay Lab', shortLabel: 'Lab', href: '/' },
    { id: 'method', label: 'How it works', shortLabel: 'Method', href: '/method' },
    {
      id: 'sandbox',
      label: 'Live Sandbox',
      shortLabel: 'Sandbox',
      href: '/sandbox?scenario=L1_original',
    },
  ];

  return (
    <>
      {previewNote && (
        <div
          role="status"
          aria-atomic="true"
          className="bg-[#fbe7bf] border-b border-[#d8cdb9] px-4 py-1.5 text-center text-[11px] sm:text-xs font-medium text-[#6e4300]"
        >
          {previewNote}
        </div>
      )}

      <header className="sticky top-0 z-30 border-b-2 border-[#121110]/10 bg-[#f6f1e7]/95 backdrop-blur-[6px]">
        {/* Aligned strictly to max-w-6xl px-4 sm:px-6 so logo aligns vertically flush with page content */}
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-2 px-4 sm:px-6">
          <button
            type="button"
            onClick={() => onNavigate('/')}
            className="inline-flex items-center gap-2 sm:gap-2.5 cursor-pointer text-left shrink-0"
          >
            {/* 28x28 Pixel-Perfect Symmetric Emblem (1:1 integer grid, center 14,14) */}
            <svg
              width="28"
              height="28"
              viewBox="0 0 28 28"
              fill="none"
              aria-hidden="true"
              className="w-[26px] h-[26px] sm:w-[28px] sm:h-[28px] shrink-0 block"
            >
              <rect x="0" y="0" width="28" height="28" rx="6" fill="#0f0e0c" />
              <path
                d="M6 11V6H11M17 6H22V11M22 17V22H17M11 22H6V17"
                stroke="#f6f3ea"
                strokeWidth="2"
                strokeLinecap="butt"
                strokeLinejoin="miter"
              />
              <circle cx="14" cy="14" r="3" fill="#ffb020" />
            </svg>
            <span className="font-display text-[15px] sm:text-xl font-extrabold leading-none tracking-tight text-[#121110] whitespace-nowrap">
              PixelGate Local
            </span>
          </button>

          <nav aria-label="Main navigation" className="flex items-center gap-0.5 sm:gap-1 shrink-0">
            {navItems.map((item) => {
              const isActive = activeRoute === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onNavigate(item.href)}
                  aria-current={isActive ? 'page' : undefined}
                  className={`min-h-[36px] sm:min-h-[40px] rounded-[10px] sm:rounded-[12px] px-2.5 sm:px-3.5 text-xs sm:text-sm font-semibold transition-colors cursor-pointer whitespace-nowrap ${
                    isActive
                      ? 'bg-[#121110] text-[#f6f1e7]'
                      : 'text-[#4d4a43] hover:bg-[#ede4d3] hover:text-[#121110]'
                  }`}
                >
                  <span className="sm:hidden">{item.shortLabel}</span>
                  <span className="hidden sm:inline">{item.label}</span>
                </button>
              );
            })}
          </nav>
        </div>
      </header>
    </>
  );
};
