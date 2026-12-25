import React, { useEffect, useMemo, useRef, useState } from 'react';
import { ArrowRight, BarChart3, Search, X } from 'lucide-react';
import type { TickerCatalogItem } from '../types';

interface Props {
  open: boolean;
  onClose: () => void;
  tickers: TickerCatalogItem[];
  onSelectTicker: (ticker: string) => void;
  onNavigate: (tab: string) => void;
}

const PAGES = [
  { id: 'overview', label: 'Overview & Market Pulse', hint: 'Indices, macro pulse & live accuracy tracker' },
  { id: 'analysis', label: 'Stock Analysis', hint: 'Candlesticks, AI summary & 0-100 Risk Score' },
  { id: 'compare', label: 'Compare Stocks', hint: 'Side-by-side 2-4 stock comparison' },
  { id: 'watchlist', label: 'Watchlist & Screener', hint: 'Scan NSE / US universes & personal list' },
  { id: 'portfolio', label: 'Portfolio Risk', hint: 'Markowitz, Risk Parity & correlation matrix' },
  { id: 'backtest', label: 'Backtesting Lab', hint: 'Friction sliders, Monte Carlo & DSR' },
  { id: 'news', label: 'Market News', hint: 'Aggregated headline sentiment feed' },
  { id: 'models', label: 'Model Performance', hint: 'Leaderboard, SHAP, Purged CV & benchmark' },
  { id: 'settings', label: 'Settings & Safety', hint: 'Theme, security status & disclosures' },
];

export function CommandPalette({ open, onClose, tickers, onSelectTicker, onNavigate }: Props) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const [query, setQuery] = useState('');

  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg) return;
    if (open && !dlg.open) {
      setQuery('');
      dlg.showModal();
    } else if (!open && dlg.open) {
      dlg.close();
    }
  }, [open]);

  // Fallback click-outside dismissal for browsers without closedby="any"
  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg) return;
    const isOutside = (e: PointerEvent) => {
      const r = dlg.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    let pressedOutside = false;
    const onDown = (e: PointerEvent) => {
      pressedOutside = isOutside(e);
    };
    const onUp = (e: PointerEvent) => {
      if (pressedOutside && isOutside(e)) onClose();
    };
    dlg.addEventListener('pointerdown', onDown);
    dlg.addEventListener('pointerup', onUp);
    return () => {
      dlg.removeEventListener('pointerdown', onDown);
      dlg.removeEventListener('pointerup', onUp);
    };
  }, [onClose]);

  const q = query.trim().toLowerCase();
  const filteredTickers = useMemo(() => {
    if (!q) return tickers.slice(0, 8);
    return tickers
      .filter((t) => t.ticker.toLowerCase().includes(q) || t.name.toLowerCase().includes(q) || t.sector.toLowerCase().includes(q))
      .slice(0, 10);
  }, [q, tickers]);

  const filteredPages = useMemo(() => {
    if (!q) return PAGES;
    return PAGES.filter((p) => p.label.toLowerCase().includes(q) || p.hint.toLowerCase().includes(q));
  }, [q]);

  const customTicker = q && !filteredTickers.some((t) => t.ticker.toLowerCase() === q) ? query.trim().toUpperCase() : null;

  return (
    <dialog
      ref={dialogRef}
      className="qp-dialog"
      aria-labelledby="cmd-palette-title"
      onClose={onClose}
      {...({ closedby: 'any' } as Record<string, string>)}
    >
      <div className="flex items-center gap-3 px-4 py-3 border-b" style={{ borderColor: 'var(--border-subtle)' }}>
        <h1 id="cmd-palette-title" className="sr-only">
          Command Palette — Jump to Ticker or Module
        </h1>
        <Search className="w-4 h-4 shrink-0" style={{ color: 'var(--accent)' }} />
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search NSE/US ticker (e.g., RELIANCE.NS, NVDA) or module..."
          autoFocus
          className="flex-1 bg-transparent border-0 outline-none text-sm"
          style={{ color: 'var(--ink-primary)' }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && query.trim()) {
              const target = filteredTickers[0]?.ticker ?? query.trim().toUpperCase();
              onSelectTicker(target);
              onClose();
            }
          }}
        />
        <button
          type="button"
          onClick={onClose}
          aria-label="Close command palette"
          className="p-1 rounded-lg cursor-pointer"
          style={{ color: 'var(--ink-muted)' }}
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="max-h-[60vh] overflow-y-auto p-2 flex flex-col gap-3">
        {customTicker && (
          <button
            type="button"
            onClick={() => {
              onSelectTicker(customTicker);
              onClose();
            }}
            className="w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-left text-sm cursor-pointer transition-colors"
            style={{ background: 'color-mix(in srgb, var(--accent) 12%, transparent)', color: 'var(--accent)' }}
          >
            <span className="font-medium">
              Analyze custom ticker: <span className="font-mono-num font-bold">{customTicker}</span>
            </span>
            <ArrowRight className="w-4 h-4" />
          </button>
        )}

        <div>
          <div className="px-3 py-1 text-[10px] font-semibold uppercase tracking-wider" style={{ color: 'var(--ink-muted)' }}>
            Equities & Benchmarks
          </div>
          <div className="flex flex-col gap-0.5">
            {filteredTickers.map((item) => (
              <button
                key={item.ticker}
                type="button"
                onClick={() => {
                  onSelectTicker(item.ticker);
                  onClose();
                }}
                className="w-full flex items-center justify-between px-3 py-2 rounded-lg text-left transition-colors cursor-pointer hover:opacity-100"
                style={{ background: 'transparent' }}
                onMouseEnter={(e) => (e.currentTarget.style.background = 'var(--bg-hover)')}
                onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
              >
                <div className="flex items-center gap-3 min-w-0">
                  <BarChart3 className="w-4 h-4 shrink-0" style={{ color: 'var(--accent)' }} />
                  <div className="truncate">
                    <span className="font-mono-num font-semibold text-sm mr-2">{item.ticker}</span>
                    <span className="text-xs" style={{ color: 'var(--ink-secondary)' }}>
                      {item.name}
                    </span>
                  </div>
                </div>
                <span className="qp-pill text-[10px]" style={{ background: 'var(--bg-elevated)', color: 'var(--ink-muted)' }}>
                  {item.market} · {item.sector}
                </span>
              </button>
            ))}
          </div>
        </div>

        <div>
          <div className="px-3 py-1 text-[10px] font-semibold uppercase tracking-wider" style={{ color: 'var(--ink-muted)' }}>
            Platform Modules
          </div>
          <div className="flex flex-col gap-0.5">
            {filteredPages.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => {
                  onNavigate(p.id);
                  onClose();
                }}
                className="w-full flex items-center justify-between px-3 py-2 rounded-lg text-left cursor-pointer"
                style={{ background: 'transparent' }}
                onMouseEnter={(e) => (e.currentTarget.style.background = 'var(--bg-hover)')}
                onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
              >
                <div>
                  <div className="text-sm font-medium">{p.label}</div>
                  <div className="text-xs" style={{ color: 'var(--ink-muted)' }}>
                    {p.hint}
                  </div>
                </div>
                <ArrowRight className="w-3.5 h-3.5" style={{ color: 'var(--ink-muted)' }} />
              </button>
            ))}
          </div>
        </div>
      </div>

      <div
        className="px-4 py-2 border-t flex items-center justify-between text-[11px]"
        style={{ borderColor: 'var(--border-subtle)', color: 'var(--ink-muted)' }}
      >
        <span>Tip: Type any Yahoo Finance ticker (.NS, .BO, US, ETFs)</span>
        <span className="font-mono-num">ESC to close</span>
      </div>
    </dialog>
  );
}
