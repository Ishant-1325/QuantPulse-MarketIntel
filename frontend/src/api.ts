import type {
  AlertItem,
  AnalysisResponse,
  BacktestPayload,
  BenchmarkResponse,
  CatalogResponse,
  CompareStockItem,
  MarketOverviewItem,
  PaperTradeItem,
  PortfolioResponse,
  PredictionAccuracyResponse,
  RunHistoryItem,
  ScreenerRow,
  SystemStatusResponse,
  TickerCatalogItem,
  UserSession,
} from './types';

const BASE = '/api/v1';

function getAuthHeaders(): Record<string, string> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  try {
    const raw = localStorage.getItem('qp_session');
    if (raw) {
      const s = JSON.parse(raw) as UserSession;
      if (s?.token) headers['Authorization'] = `Bearer ${s.token}`;
    }
  } catch {
    // ignore storage failures
  }
  return headers;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { ...getAuthHeaders(), ...(init?.headers ?? {}) },
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      detail = body?.detail ?? detail;
    } catch {
      // ignore parse errors
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const api = {
  getCatalog: () => request<CatalogResponse>('/catalog'),
  analyze: (params: Record<string, unknown>) =>
    request<AnalysisResponse>('/analyze', { method: 'POST', body: JSON.stringify(params) }),
  replayBacktest: (params: Record<string, unknown>) =>
    request<BacktestPayload>('/backtest/replay', { method: 'POST', body: JSON.stringify(params) }),
  runScreener: (params: { universe?: string; tickers?: string[]; period?: string; horizon?: number }) =>
    request<{ count: number; rows: ScreenerRow[]; skipped: Array<{ ticker: string; error: string }> }>('/screener', {
      method: 'POST',
      body: JSON.stringify(params),
    }),
  runPortfolio: (params: { tickers: string[]; period: string; risk_free_rate: number }) =>
    request<PortfolioResponse>('/portfolio', { method: 'POST', body: JSON.stringify(params) }),
  getBenchmarks: () => request<BenchmarkResponse>('/research/benchmarks'),
  getRuns: () => request<{ runs: RunHistoryItem[] }>('/runs'),
  getRunById: (id: number) => request<AnalysisResponse>(`/runs/${id}`),
  getWatchlist: () => request<{ items: Array<{ id: number; ticker: string; label: string; added_at: string }> }>('/watchlist'),
  addWatchlist: (ticker: string, label = '') =>
    request<{ items: Array<{ id: number; ticker: string; label: string; added_at: string }> }>('/watchlist', {
      method: 'POST',
      body: JSON.stringify({ ticker, label }),
    }),
  removeWatchlist: (ticker: string) =>
    request<{ items: Array<{ id: number; ticker: string; label: string; added_at: string }> }>(
      `/watchlist/${encodeURIComponent(ticker)}`,
      { method: 'DELETE' }
    ),
  getPaperTrades: () => request<{ trades: PaperTradeItem[] }>('/paper-trades'),
  createPaperTrade: (payload: Record<string, unknown>) =>
    request<PaperTradeItem>('/paper-trades', { method: 'POST', body: JSON.stringify(payload) }),
  closePaperTrade: (id: number, exit_price: number) =>
    request<PaperTradeItem>(`/paper-trades/${id}/close`, { method: 'POST', body: JSON.stringify({ exit_price }) }),
  getAlerts: () => request<{ alerts: AlertItem[] }>('/alerts'),
  createAlert: (ticker: string, condition_type: string, threshold: number) =>
    request<AlertItem>('/alerts', {
      method: 'POST',
      body: JSON.stringify({ ticker, condition_type, threshold }),
    }),
  deleteAlert: (id: number) => request<{ deleted: boolean }>(`/alerts/${id}`, { method: 'DELETE' }),
  login: (email: string, password: string) =>
    request<UserSession>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (email: string, full_name: string, password: string) =>
    request<UserSession>('/auth/register', { method: 'POST', body: JSON.stringify({ email, full_name, password }) }),
  getApiKeys: () =>
    request<{ plan: string; keys: Array<{ id: number; name: string; key_prefix: string; created_at: string }> }>(
      '/account/keys'
    ),
  createApiKey: (name: string) =>
    request<{ id: number; name: string; key_prefix: string; api_key: string }>('/account/keys', {
      method: 'POST',
      body: JSON.stringify({ name }),
    }),
  searchTickers: (q: string) => request<{ results: TickerCatalogItem[] }>(`/search?q=${encodeURIComponent(q)}`),
  getMarketOverview: () =>
    request<{ items: MarketOverviewItem[]; data_source: string; updated_at: string }>('/market-overview'),
  compareStocks: (tickers: string[], period = '3y', horizon = 5) =>
    request<{ items: CompareStockItem[]; normalized_chart: Array<Record<string, string | number>>; period: string; horizon: number }>(
      '/compare',
      { method: 'POST', body: JSON.stringify({ tickers, period, horizon }) }
    ),
  getNews: (ticker?: string) =>
    request<{
      ticker: string;
      aggregate_score: number;
      sentiment_label: string;
      article_count: number;
      bullish_count: number;
      bearish_count: number;
      neutral_count: number;
      articles: Array<{ title: string; publisher: string; link: string; published: string; score: number; label: string; ticker?: string }>;
      live_only_note: string;
    }>(ticker ? `/news?ticker=${encodeURIComponent(ticker)}` : '/news'),
  getPredictionAccuracy: () => request<PredictionAccuracyResponse>('/predictions/accuracy'),
  getSystemStatus: () => request<SystemStatusResponse>('/system/status'),
};
