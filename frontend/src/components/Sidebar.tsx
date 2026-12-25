import React from 'react';
import {
  Activity,
  BarChart2,
  Bookmark,
  GitCompare,
  Home,
  LayoutDashboard,
  Newspaper,
  PieChart,
  Settings,
  TrendingUp,
} from 'lucide-react';

export interface NavItem {
  id: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

export const NAV_ITEMS: NavItem[] = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'analysis', label: 'Stock Analysis', icon: BarChart2 },
  { id: 'compare', label: 'Compare Stocks', icon: GitCompare },
  { id: 'watchlist', label: 'Watchlist & Screener', icon: Bookmark },
  { id: 'portfolio', label: 'Portfolio Risk', icon: PieChart },
  { id: 'backtest', label: 'Backtesting', icon: TrendingUp },
  { id: 'news', label: 'Market News', icon: Newspaper },
  { id: 'models', label: 'Model Performance', icon: Activity },
  { id: 'settings', label: 'Settings & Safety', icon: Settings },
];

interface Props {
  activeTab: string;
  onSelect: (id: string) => void;
  ticker: string;
  onGoHome: () => void;
  onOpenAuth: () => void;
  planLabel: string;
}

export function Sidebar({ activeTab, onSelect, ticker, onGoHome, onOpenAuth, planLabel }: Props) {
  return (
    <aside
      className="hidden md:flex flex-col w-56 xl:w-60 shrink-0 border-r h-screen sticky top-0"
      style={{ background: 'var(--bg-surface)', borderColor: 'var(--border-subtle)' }}
    >
      <div className="px-4 py-4 border-b flex items-center justify-between" style={{ borderColor: 'var(--border-subtle)' }}>
        <button type="button" onClick={onGoHome} className="flex items-center gap-2.5 cursor-pointer text-left">
          <div
            className="w-8 h-8 rounded-lg flex items-center justify-center font-bold text-xs shrink-0"
            style={{ background: 'var(--accent)', color: '#ffffff' }}
          >
            QP
          </div>
          <div className="leading-tight">
            <div className="font-bold tracking-tight text-[15px]">QuantPulse</div>
            <div className="text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              Market Risk Beta
            </div>
          </div>
        </button>
        <button
          type="button"
          onClick={onGoHome}
          title="Back to Landing Page"
          aria-label="Back to landing page"
          className="p-1.5 rounded-md cursor-pointer transition-colors"
          style={{ color: 'var(--ink-muted)' }}
        >
          <Home className="w-3.5 h-3.5" />
        </button>
      </div>

      <nav className="flex-1 p-2.5 flex flex-col gap-0.5 overflow-y-auto" aria-label="Main navigation">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelect(item.id)}
              aria-current={active ? 'page' : undefined}
              className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-[13px] font-medium transition-colors cursor-pointer"
              style={{
                background: active ? 'color-mix(in srgb, var(--accent) 14%, transparent)' : 'transparent',
                color: active ? 'var(--ink-primary)' : 'var(--ink-secondary)',
                boxShadow: active ? 'inset 2px 0 0 var(--accent)' : 'none',
              }}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="p-3 border-t flex flex-col gap-2" style={{ borderColor: 'var(--border-subtle)' }}>
        <div className="rounded-lg p-3 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
          <div className="flex items-center justify-between text-xs font-medium">
            <span className="flex items-center gap-1.5" style={{ color: 'var(--ink-secondary)' }}>
              <span className="w-1.5 h-1.5 rounded-full animate-pulse-soft" style={{ background: 'var(--bull)' }} />
              Active ticker
            </span>
            <span className="font-semibold tabular-nums" style={{ color: 'var(--ink-primary)' }}>
              {ticker}
            </span>
          </div>
          <p className="text-[11px] mt-1 leading-snug" style={{ color: 'var(--ink-muted)' }}>
            Research &amp; educational use only. Not financial advice.
          </p>
        </div>

        <button
          type="button"
          onClick={onOpenAuth}
          className="w-full py-2 px-3 rounded-lg text-xs font-medium border transition-colors cursor-pointer flex items-center justify-between"
          style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-elevated)', color: 'var(--ink-primary)' }}
        >
          <span>Account &amp; Keys</span>
          <span
            className="text-[10px] font-semibold px-1.5 py-0.5 rounded"
            style={{ background: 'color-mix(in srgb, var(--accent) 16%, transparent)', color: 'var(--accent)' }}
          >
            {planLabel}
          </span>
        </button>
      </div>
    </aside>
  );
}
