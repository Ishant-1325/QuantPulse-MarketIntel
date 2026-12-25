import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  AlertCircle,
  Loader2,
  Menu,
  Moon,
  Play,
  Search,
  Sun,
  User,
  X,
} from 'lucide-react';
import { api } from './api';
import { AuthModal } from './components/AuthModal';
import { CommandPalette } from './components/CommandPalette';
import { NAV_ITEMS, Sidebar } from './components/Sidebar';
import type { AnalysisResponse, CatalogResponse, TickerCatalogItem, UserSession } from './types';
import { BacktestView } from './views/BacktestView';
import { CompareView } from './views/CompareView';
import { DiagnosticsView } from './views/DiagnosticsView';
import { JournalView } from './views/JournalView';
import { LandingView } from './views/LandingView';
import { MarketOverviewView } from './views/MarketOverviewView';
import { NewsView } from './views/NewsView';
import { OverviewView } from './views/OverviewView';
import { PortfolioView } from './views/PortfolioView';
import { ResearchPlansView } from './views/ResearchPlansView';
import { ScreenerView } from './views/ScreenerView';
import { SettingsSafetyView } from './views/SettingsSafetyView';
import { SignalsXaiView } from './views/SignalsXaiView';

const QUICK_TICKERS = ['RELIANCE.NS', 'TCS.NS', 'INFY.NS', 'HDFCBANK.NS', 'TATAMOTORS.NS', 'NVDA', 'AAPL', 'MSFT', 'SPY'];

function getResolvedDark(): boolean {
  const meta = document.querySelector('meta[name="color-scheme"]')?.getAttribute('content');
  if (meta === 'dark') return true;
  if (meta === 'light') return false;
  return window.matchMedia('(prefers-color-scheme: dark)').matches;
}

export function App() {
  const [showLanding, setShowLanding] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');
  const [modelSubTab, setModelSubTab] = useState<'benchmark' | 'xai' | 'cv'>('benchmark');
  const [catalog, setCatalog] = useState<CatalogResponse | null>(null);

  const [ticker, setTicker] = useState('TCS.NS');
  const [searchText, setSearchText] = useState('');
  const [suggestions, setSuggestions] = useState<TickerCatalogItem[]>([]);
  const [showSuggest, setShowSuggest] = useState(false);

  const [period, setPeriod] = useState('5y');
  const [labelMethod, setLabelMethod] = useState<'triple_barrier' | 'fixed_horizon'>('triple_barrier');
  const [horizon, setHorizon] = useState(5);
  const [alpha, setAlpha] = useState(0.25);

  const [data, setData] = useState<AnalysisResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [toast, setToast] = useState('');

  const [watchlist, setWatchlist] = useState<string[]>([]);
  const [cmdOpen, setCmdOpen] = useState(false);
  const [authOpen, setAuthOpen] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [paperOpen, setPaperOpen] = useState(false);
  const [paperQty, setPaperQty] = useState(10);
  const [paperNotes, setPaperNotes] = useState('');
  const paperDlgRef = useRef<HTMLDialogElement | null>(null);

  const [session, setSession] = useState<UserSession | null>(() => {
    try {
      const raw = localStorage.getItem('qp_session');
      return raw ? (JSON.parse(raw) as UserSession) : null;
    } catch {
      return null;
    }
  });

  const [isDark, setIsDark] = useState<boolean>(() => getResolvedDark());

  useEffect(() => {
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const onMq = () => setIsDark(getResolvedDark());
    const onStorage = (e: StorageEvent) => {
      if (e.key === 'color-scheme') {
        const meta = document.querySelector('meta[name="color-scheme"]');
        if (meta) meta.setAttribute('content', e.newValue === 'light' || e.newValue === 'dark' ? e.newValue : 'dark');
        setIsDark(getResolvedDark());
      }
    };
    mq.addEventListener('change', onMq);
    window.addEventListener('storage', onStorage);
    return () => {
      mq.removeEventListener('change', onMq);
      window.removeEventListener('storage', onStorage);
    };
  }, []);

  const toggleTheme = () => {
    const target = isDark ? 'light' : 'dark';
    const meta = document.querySelector('meta[name="color-scheme"]');
    try {
      localStorage.setItem('color-scheme', target);
    } catch {}
    meta?.setAttribute('content', target);
    setIsDark(target === 'dark');
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCmdOpen((v) => !v);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  // Debounced autocomplete suggestions across 48+ symbols
  useEffect(() => {
    const q = searchText.trim();
    if (!q) {
      setSuggestions((catalog?.all_tickers ?? []).slice(0, 8));
      return;
    }
    const local = (catalog?.all_tickers ?? [])
      .filter((t) => t.ticker.toLowerCase().includes(q.toLowerCase()) || t.name.toLowerCase().includes(q.toLowerCase()) || t.sector.toLowerCase().includes(q.toLowerCase()))
      .slice(0, 8);
    setSuggestions(local);
    const timer = setTimeout(() => {
      api.searchTickers(q).then((r) => setSuggestions(r.results.slice(0, 8))).catch(() => {});
    }, 180);
    return () => clearTimeout(timer);
  }, [searchText, catalog]);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(''), 3200);
  };

  const runAnalysis = useCallback(
    async (
      sym = ticker,
      opts?: { period?: string; labelMethod?: 'triple_barrier' | 'fixed_horizon'; horizon?: number; alpha?: number; forceRefresh?: boolean }
    ) => {
      const targetTicker = sym.trim().toUpperCase();
      if (!targetTicker) return;
      setTicker(targetTicker);
      setSearchText('');
      setShowSuggest(false);
      setLoading(true);
      setError('');
      try {
        const res = await api.analyze({
          ticker: targetTicker,
          period: opts?.period ?? period,
          label_method: opts?.labelMethod ?? labelMethod,
          horizon: opts?.horizon ?? horizon,
          alpha: opts?.alpha ?? alpha,
          n_splits: 5,
          include_news: true,
          save_run: true,
          force_refresh: opts?.forceRefresh ?? false,
        });
        setData(res);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Analysis pipeline failed.');
      } finally {
        setLoading(false);
      }
    },
    [ticker, period, labelMethod, horizon, alpha]
  );

  useEffect(() => {
    api.getCatalog().then(setCatalog).catch(() => {});
    api.getWatchlist().then((w) => setWatchlist(w.items.map((i) => i.ticker))).catch(() => {});
  }, []);

  useEffect(() => {
    const dlg = paperDlgRef.current;
    if (!dlg) return;
    if (paperOpen && !dlg.open) dlg.showModal();
    else if (!paperOpen && dlg.open) dlg.close();
  }, [paperOpen]);

  const handleOpenTicker = (sym: string, targetTab = 'analysis') => {
    setShowLanding(false);
    setActiveTab(targetTab);
    window.scrollTo({ top: 0 });
    runAnalysis(sym);
  };

  const handleEnterDashboard = (targetTab: string, targetTicker?: string) => {
    setShowLanding(false);
    setActiveTab(targetTab);
    window.scrollTo({ top: 0 });
    if (targetTicker) {
      runAnalysis(targetTicker);
    } else if ((targetTab === 'analysis' || targetTab === 'backtest') && !data) {
      runAnalysis(ticker);
    }
  };

  const handleToggleWatchlist = async () => {
    if (!data) return;
    const sym = data.meta.ticker;
    if (watchlist.includes(sym)) {
      const r = await api.removeWatchlist(sym);
      setWatchlist(r.items.map((i) => i.ticker));
      showToast(`Removed ${sym} from watchlist`);
    } else {
      const r = await api.addWatchlist(sym, data.meta.sector);
      setWatchlist(r.items.map((i) => i.ticker));
      showToast(`Added ${sym} to watchlist`);
    }
  };

  const handleSubmitPaper = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!data) return;
    await api.createPaperTrade({
      ticker: data.meta.ticker,
      direction: data.forecast.prob_up >= 0.5 ? 'LONG' : 'SHORT',
      quantity: paperQty,
      entry_price: data.quote.price,
      target_price: data.forecast.barrier_plan.take_profit_price,
      stop_price: data.forecast.barrier_plan.stop_loss_price,
      signal_prob: data.forecast.prob_up,
      notes: paperNotes || `${data.ai_analysis.outlook} · Risk ${data.ai_analysis.risk_score}/100`,
    });
    setPaperOpen(false);
    setPaperNotes('');
    showToast(`Logged paper trade for ${data.meta.ticker} (${paperQty} shares)`);
  };

  const handleLoadRun = async (runId: number) => {
    setLoading(true);
    try {
      const res = await api.getRunById(runId);
      setData(res);
      setTicker(res.meta.ticker);
      setActiveTab('analysis');
      showToast(`Loaded archived run #${runId} (${res.meta.ticker})`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load archived run');
    } finally {
      setLoading(false);
    }
  };

  if (showLanding) {
    return (
      <LandingView
        isDark={isDark}
        onToggleTheme={toggleTheme}
        onEnterDashboard={handleEnterDashboard}
      />
    );
  }

  const planLabel = session ? session.plan.toUpperCase() : 'BETA';

  return (
    <div className="min-h-screen flex" style={{ background: 'var(--bg-canvas)', color: 'var(--ink-primary)' }}>
      <Sidebar
        activeTab={activeTab}
        onSelect={(id) => {
          setActiveTab(id);
          setMobileNavOpen(false);
          window.scrollTo({ top: 0 });
          if ((id === 'analysis' || id === 'backtest') && !data && !loading) {
            runAnalysis(ticker);
          }
        }}
        ticker={data?.meta.ticker ?? ticker}
        onGoHome={() => setShowLanding(true)}
        onOpenAuth={() => setAuthOpen(true)}
        planLabel={planLabel}
      />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Clean Top Header Bar with Autocomplete Search */}
        <header
          className="sticky top-0 z-30 border-b px-4 lg:px-6 py-3 flex flex-col gap-2.5 backdrop-blur-md"
          style={{
            background: 'color-mix(in srgb, var(--bg-surface) 92%, transparent)',
            borderColor: 'var(--border-subtle)',
          }}
        >
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setMobileNavOpen((v) => !v)}
              aria-label="Toggle navigation menu"
              className="md:hidden p-2 rounded-lg border cursor-pointer"
              style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-elevated)' }}
            >
              {mobileNavOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
            </button>

            {/* Stock Search with Instant Autocomplete */}
            <div className="relative flex-1 min-w-[180px] max-w-[270px]">
              <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" style={{ color: 'var(--ink-muted)' }} />
              <input
                type="text"
                value={searchText}
                onFocus={() => setShowSuggest(true)}
                onBlur={() => setTimeout(() => setShowSuggest(false), 160)}
                onChange={(e) => {
                  setSearchText(e.target.value);
                  setShowSuggest(true);
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && searchText.trim()) {
                    const pick = suggestions[0]?.ticker ?? searchText.trim().toUpperCase();
                    handleOpenTicker(pick);
                  }
                }}
                placeholder="Search 53 stocks…"
                className="w-full h-9 pl-8 pr-14 rounded-lg border text-xs outline-none"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-strong)', color: 'var(--ink-primary)' }}
              />
              <button
                type="button"
                onClick={() => setCmdOpen(true)}
                title="Open command palette (Ctrl+K)"
                className="absolute right-1.5 top-1/2 -translate-y-1/2 px-1.5 py-0.5 rounded border text-[10px] cursor-pointer"
                style={{ borderColor: 'var(--border-subtle)', color: 'var(--ink-muted)', background: 'var(--bg-surface)' }}
              >
                ⌘K
              </button>

              {showSuggest && suggestions.length > 0 && (
                <div
                  className="absolute left-0 right-0 mt-1 rounded-xl border shadow-xl z-40 overflow-hidden"
                  style={{ background: 'var(--bg-surface)', borderColor: 'var(--border-strong)' }}
                >
                  {suggestions.map((item) => (
                    <button
                      key={item.ticker}
                      type="button"
                      onMouseDown={() => handleOpenTicker(item.ticker)}
                      className="w-full px-3 py-2 text-left flex items-center justify-between gap-2 text-xs cursor-pointer transition-colors"
                      onMouseEnter={(e) => (e.currentTarget.style.background = 'var(--bg-hover)')}
                      onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
                    >
                      <div className="min-w-0 truncate">
                        <span className="font-semibold mr-2">{item.ticker}</span>
                        <span style={{ color: 'var(--ink-muted)' }}>{item.name}</span>
                      </div>
                      <span className="text-[10px] shrink-0" style={{ color: 'var(--ink-muted)' }}>
                        {item.market}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div className="flex items-center gap-1.5 shrink-0">
              <select
                aria-label="Historical period"
                value={period}
                onChange={(e) => setPeriod(e.target.value)}
                className="h-9 rounded-lg px-2 border text-xs tabular-nums shrink-0"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              >
                <option value="2y">2Y</option>
                <option value="3y">3Y</option>
                <option value="5y">5Y</option>
                <option value="10y">10Y</option>
              </select>

              <select
                aria-label="Labeling method"
                value={labelMethod}
                onChange={(e) => setLabelMethod(e.target.value as 'triple_barrier' | 'fixed_horizon')}
                className="hidden sm:block h-9 rounded-lg px-2 border text-xs shrink-0"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              >
                <option value="triple_barrier">Triple-Barrier</option>
                <option value="fixed_horizon">Fixed-Horizon</option>
              </select>

              <select
                aria-label="Forecast horizon"
                value={horizon}
                onChange={(e) => setHorizon(Number(e.target.value))}
                className="h-9 rounded-lg px-2 border text-xs tabular-nums shrink-0"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              >
                <option value={1}>1D</option>
                <option value={5}>5D</option>
                <option value={10}>10D</option>
                <option value={21}>21D</option>
              </select>

              <select
                aria-label="Conformal target coverage"
                title="Target conformal coverage"
                value={alpha}
                onChange={(e) => setAlpha(Number(e.target.value))}
                className="hidden xl:block h-9 w-[96px] rounded-lg px-2 border text-xs tabular-nums shrink-0"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              >
                <option value={0.30}>70% Cov</option>
                <option value={0.25}>75% Cov</option>
                <option value={0.20}>80% Cov</option>
                <option value={0.15}>85% Cov</option>
              </select>

              <button
                type="button"
                disabled={loading}
                onClick={() => handleOpenTicker(ticker, activeTab === 'backtest' ? 'backtest' : 'analysis')}
                className="h-9 px-3 rounded-lg text-xs font-semibold flex items-center gap-1.5 cursor-pointer disabled:opacity-60 shrink-0"
                style={{ background: 'var(--accent)', color: '#ffffff' }}
              >
                {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                {loading ? 'Analyzing…' : 'Analyze'}
              </button>
            </div>

            <div className="ml-auto flex items-center gap-2">
              <button
                type="button"
                onClick={toggleTheme}
                aria-label={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
                className="p-2 rounded-lg border cursor-pointer"
                style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              >
                {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
              </button>
              <button
                type="button"
                onClick={() => setAuthOpen(true)}
                aria-label="Account and API keys"
                className="flex items-center gap-1.5 px-2.5 py-2 rounded-lg border text-xs font-medium cursor-pointer"
                style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              >
                <User className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">{session ? session.full_name.split(' ')[0] : 'Demo'}</span>
              </button>
            </div>
          </div>

          {/* Quick Ticker Strip */}
          <div className="qp-chip-strip flex items-center gap-1.5 overflow-x-auto pb-0.5">
            {QUICK_TICKERS.map((sym) => {
              const active = data?.meta.ticker === sym && activeTab === 'analysis';
              return (
                <button
                  key={sym}
                  type="button"
                  onClick={() => handleOpenTicker(sym)}
                  className="px-2.5 py-1 rounded-md text-[11px] font-semibold border whitespace-nowrap cursor-pointer transition-colors"
                  style={{
                    background: active ? 'color-mix(in srgb, var(--accent) 16%, transparent)' : 'transparent',
                    borderColor: active ? 'var(--accent)' : 'var(--border-subtle)',
                    color: active ? 'var(--accent)' : 'var(--ink-secondary)',
                  }}
                >
                  {sym}
                </button>
              );
            })}
          </div>

          {mobileNavOpen && (
            <nav className="md:hidden grid grid-cols-2 gap-1.5 pt-2 border-t" style={{ borderColor: 'var(--border-subtle)' }}>
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      setActiveTab(item.id);
                      setMobileNavOpen(false);
                    }}
                    className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium cursor-pointer"
                    style={{
                      background: active ? 'color-mix(in srgb, var(--accent) 16%, transparent)' : 'var(--bg-elevated)',
                      color: active ? 'var(--accent)' : 'var(--ink-secondary)',
                    }}
                  >
                    <Icon className="w-3.5 h-3.5" /> {item.label}
                  </button>
                );
              })}
            </nav>
          )}
        </header>

        {/* Main Workspace */}
        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto flex flex-col gap-5">
          {toast && (
            <div
              role="status"
              className="fixed bottom-5 right-5 z-50 px-4 py-2.5 rounded-lg border text-xs font-semibold shadow-xl"
              style={{ background: 'var(--bg-elevated)', borderColor: 'var(--bull)', color: 'var(--bull)' }}
            >
              {toast}
            </div>
          )}

          {error && (
            <div
              className="px-4 py-3 rounded-lg border flex items-center gap-2.5 text-sm"
              style={{ background: 'color-mix(in srgb, var(--bear) 12%, transparent)', borderColor: 'var(--bear)', color: 'var(--bear)' }}
            >
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {activeTab === 'overview' && (
            <MarketOverviewView
              onOpenTicker={(sym) => handleOpenTicker(sym, 'analysis')}
              onNavigate={setActiveTab}
            />
          )}

          {activeTab === 'compare' && (
            <CompareView onOpenTicker={(sym) => handleOpenTicker(sym, 'analysis')} />
          )}

          {activeTab === 'watchlist' && (
            <div className="flex flex-col gap-5">
              <ScreenerView onOpenTicker={(sym) => handleOpenTicker(sym, 'analysis')} />
              <JournalView activeData={data} onLoadRun={handleLoadRun} />
            </div>
          )}

          {activeTab === 'portfolio' && <PortfolioView />}

          {activeTab === 'news' && (
            <NewsView onOpenTicker={(sym) => handleOpenTicker(sym, 'analysis')} />
          )}

          {activeTab === 'settings' && (
            <SettingsSafetyView isDark={isDark} onToggleTheme={toggleTheme} onOpenAuth={() => setAuthOpen(true)} />
          )}

          {activeTab === 'models' && (
            <div className="flex flex-col gap-4">
              <div className="flex flex-wrap items-center gap-1.5 p-1 rounded-lg border w-fit" style={{ background: 'var(--bg-surface)', borderColor: 'var(--border-subtle)' }}>
                {[
                  { id: 'benchmark', label: '8-Stock Benchmark & Research' },
                  { id: 'xai', label: 'Model Zoo & SHAP Drivers' },
                  { id: 'cv', label: 'Purged CV, ACI & HMM' },
                ].map((sub) => (
                  <button
                    key={sub.id}
                    type="button"
                    onClick={() => {
                      setModelSubTab(sub.id as 'benchmark' | 'xai' | 'cv');
                      if (sub.id !== 'benchmark' && !data && !loading) runAnalysis(ticker);
                    }}
                    className="px-3 py-1.5 rounded-md text-xs font-semibold cursor-pointer"
                    style={{
                      background: modelSubTab === sub.id ? 'var(--accent)' : 'transparent',
                      color: modelSubTab === sub.id ? '#ffffff' : 'var(--ink-secondary)',
                    }}
                  >
                    {sub.label}
                  </button>
                ))}
              </div>

              {modelSubTab === 'benchmark' ? (
                <ResearchPlansView plans={catalog?.plans ?? []} onOpenAuth={() => setAuthOpen(true)} />
              ) : !data ? (
                <div className="qp-card-static p-14 flex flex-col items-center justify-center gap-3 text-center">
                  <Loader2 className="w-7 h-7 animate-spin" style={{ color: 'var(--accent)' }} />
                  <div className="text-sm font-semibold">Loading model diagnostics for {ticker}…</div>
                </div>
              ) : modelSubTab === 'xai' ? (
                <SignalsXaiView data={data} />
              ) : (
                <DiagnosticsView data={data} />
              )}
            </div>
          )}

          {(activeTab === 'analysis' || activeTab === 'backtest') && (
            <>
              {!data ? (
                <div className="qp-card-static p-16 flex flex-col items-center justify-center gap-3 text-center">
                  <Loader2 className="w-8 h-8 animate-spin" style={{ color: 'var(--accent)' }} />
                  <div className="text-base font-bold">Analyzing {ticker}…</div>
                  <p className="text-xs max-w-md" style={{ color: 'var(--ink-muted)' }}>
                    Fetching equity, index, VIX, FX, crude, yield &amp; sector data — first run trains 5 models across purged walk-forward folds, then caches results for instant future lookups.
                  </p>
                </div>
              ) : activeTab === 'analysis' ? (
                <OverviewView
                  data={data}
                  isDark={isDark}
                  onLogPaperTrade={() => setPaperOpen(true)}
                  onAddWatchlist={handleToggleWatchlist}
                  inWatchlist={watchlist.includes(data.meta.ticker)}
                  onNavigate={setActiveTab}
                />
              ) : (
                <BacktestView data={data} />
              )}
            </>
          )}
        </main>

        {/* Footer with Attribution & Safety Links */}
        <footer
          className="border-t px-6 py-3 text-[11px] flex flex-wrap items-center justify-between gap-2"
          style={{ borderColor: 'var(--border-subtle)', color: 'var(--ink-muted)' }}
        >
          <span>
            <strong>QuantPulse</strong> · Educational quantitative research only — not financial advice. Data via Yahoo Finance (<code>yfinance</code>).
          </span>
          <div className="flex items-center gap-4">
            <button type="button" onClick={() => setActiveTab('settings')} className="cursor-pointer hover:underline">
              Risk Disclosure &amp; Limitations
            </button>
            <button type="button" onClick={() => setActiveTab('settings')} className="cursor-pointer hover:underline">
              Privacy &amp; Terms
            </button>
          </div>
        </footer>
      </div>

      {/* Native <dialog> Modals */}
      <CommandPalette
        open={cmdOpen}
        onClose={() => setCmdOpen(false)}
        tickers={catalog?.all_tickers ?? []}
        onSelectTicker={(sym) => handleOpenTicker(sym, 'analysis')}
        onNavigate={(tab) => {
          setShowLanding(false);
          setActiveTab(tab);
        }}
      />

      <AuthModal
        open={authOpen}
        onClose={() => setAuthOpen(false)}
        session={session}
        onSessionChange={setSession}
      />

      <dialog
        ref={paperDlgRef}
        className="qp-dialog"
        aria-labelledby="paper-modal-title"
        onClose={() => setPaperOpen(false)}
        {...({ closedby: 'any' } as Record<string, string>)}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b" style={{ borderColor: 'var(--border-subtle)' }}>
          <h1 id="paper-modal-title" className="text-base font-bold">
            Log Simulated Paper Trade · {data?.meta.ticker}
          </h1>
          <button type="button" onClick={() => setPaperOpen(false)} aria-label="Close" className="cursor-pointer" style={{ color: 'var(--ink-muted)' }}>
            <X className="w-4 h-4" />
          </button>
        </div>
        {data && (
          <form onSubmit={handleSubmitPaper} className="p-5 flex flex-col gap-3 text-xs">
            <div className="grid grid-cols-3 gap-2 text-center tabular-nums">
              <div className="p-2.5 rounded-lg" style={{ background: 'var(--bg-elevated)' }}>
                <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>ENTRY</div>
                <div className="font-bold">{data.meta.currency_symbol}{data.quote.price}</div>
              </div>
              <div className="p-2.5 rounded-lg" style={{ background: 'color-mix(in srgb, var(--bull) 12%, transparent)' }}>
                <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>TARGET</div>
                <div className="font-bold" style={{ color: 'var(--bull)' }}>{data.meta.currency_symbol}{data.forecast.barrier_plan.take_profit_price}</div>
              </div>
              <div className="p-2.5 rounded-lg" style={{ background: 'color-mix(in srgb, var(--bear) 12%, transparent)' }}>
                <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>STOP</div>
                <div className="font-bold" style={{ color: 'var(--bear)' }}>{data.meta.currency_symbol}{data.forecast.barrier_plan.stop_loss_price}</div>
              </div>
            </div>

            <label className="flex flex-col gap-1">
              <span style={{ color: 'var(--ink-secondary)' }}>Quantity (Shares)</span>
              <input
                type="number"
                min={1}
                value={paperQty}
                onChange={(e) => setPaperQty(Number(e.target.value))}
                className="rounded-lg px-3 py-2 border text-sm outline-none tabular-nums"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              />
            </label>

            <label className="flex flex-col gap-1">
              <span style={{ color: 'var(--ink-secondary)' }}>Notes</span>
              <input
                value={paperNotes}
                onChange={(e) => setPaperNotes(e.target.value)}
                placeholder={`${data.ai_analysis.outlook} · Risk ${data.ai_analysis.risk_score}/100`}
                className="rounded-lg px-3 py-2 border text-sm outline-none"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              />
            </label>

            <button
              type="submit"
              className="mt-1 py-2.5 rounded-lg text-sm font-semibold cursor-pointer"
              style={{ background: 'var(--accent)', color: '#ffffff' }}
            >
              Submit Simulated {data.forecast.prob_up >= 0.5 ? 'LONG' : 'SHORT'} Position
            </button>
          </form>
        )}
      </dialog>
    </div>
  );
}

export default App;
