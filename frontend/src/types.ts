export interface TickerCatalogItem {
  ticker: string;
  name: string;
  sector: string;
  market: string;
}

export interface PlanItem {
  id: string;
  name: string;
  price_monthly: number;
  highlight?: boolean;
  features: string[];
}

export interface CatalogResponse {
  universes: Record<string, { label: string; description: string; tickers: TickerCatalogItem[] }>;
  all_tickers: TickerCatalogItem[];
  plans: PlanItem[];
}

export interface ModelRow {
  id: string;
  name: string;
  family: string;
  is_baseline: boolean;
  samples: number;
  positive_rate: number;
  accuracy: number;
  balanced_accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  mcc: number;
  roc_auc: number;
  pr_auc: number;
  brier_score: number;
  ece: number;
  log_loss: number;
  confusion_matrix: number[][];
  reliability: Array<{ bin_label: string; avg_predicted: number; empirical_positive: number; count: number }>;
}

export interface BacktestStrategy {
  id: string;
  name: string;
  final_equity: number;
  total_return_pct: number;
  cagr_pct: number;
  ann_volatility_pct: number;
  sharpe: number;
  sortino: number;
  calmar: number;
  max_drawdown_pct: number;
  max_dd_duration_days: number;
  var_95_pct: number;
  cvar_95_pct: number;
  beta: number;
  alpha_ann_pct: number;
  exposure_pct: number;
  turnover_x: number;
  total_cost_paid: number;
  win_rate_pct: number;
  profit_factor: number;
  psr: number;
  dsr: number;
  expected_max_sr: number;
  trade_count: number | null;
}

export interface BacktestPayload {
  params: {
    initial_capital: number;
    commission_bps: number;
    slippage_bps: number;
    tax_bps: number;
    one_way_cost_bps: number;
    entry_threshold: number;
    meta_threshold: number;
    use_conformal_filter: boolean;
    vol_target_sizing: boolean;
    n_trials_dsr: number;
  };
  strategies: BacktestStrategy[];
  curves: Array<{
    date: string;
    quantpulse: number;
    primary_ml: number;
    buy_hold: number;
    sma_rule: number;
    benchmark: number;
    dd_quantpulse: number;
    dd_buy_hold: number;
    exposure_pct: number;
  }>;
  ledger: Array<{
    id: number;
    entry_date: string;
    exit_date: string;
    holding_days: number;
    direction: string;
    size_pct: number;
    entry_price: number;
    exit_price: number;
    gross_return_pct: number;
    cost_pct: number;
    net_return_pct: number;
    pnl: number;
    regime: string;
    conviction: number;
    status: string;
  }>;
  monte_carlo: {
    n_simulations: number;
    block_size: number;
    horizon_days: number;
    prob_profit_pct: number;
    prob_drawdown_20_pct: number;
    p5_final: number;
    median_final: number;
    p95_final: number;
    fan: Array<{ day: number; p5: number; p25: number; p50: number; p75: number; p95: number }>;
  };
}

export interface ChartBar {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  sma20: number | null;
  sma50: number | null;
  ema21: number | null;
  bb_upper: number | null;
  bb_lower: number | null;
  rsi14: number | null;
  macd: number | null;
  macd_signal: number | null;
  macd_hist: number | null;
  yz_vol: number | null;
  regime: number;
}

export interface AnalysisResponse {
  run_id?: number;
  meta: {
    ticker: string;
    name: string;
    sector: string;
    industry: string;
    exchange: string;
    market: string;
    currency: string;
    currency_symbol: string;
    benchmark_ticker: string;
    benchmark_name: string;
    vol_name: string;
    market_cap: number | null;
    pe_ratio: number | null;
    pb_ratio: number | null;
    dividend_yield: number | null;
    fifty_two_week_high: number | null;
    fifty_two_week_low: number | null;
    summary: string;
    period: string;
    data_start: string;
    data_end: string;
    total_trading_days: number;
    labeled_samples: number;
    oos_samples: number;
    feature_count: number;
    label_method: string;
    horizon: number;
    pt_mult: number;
    sl_mult: number;
    embargo_bars: number;
    compute_ms: number;
  };
  quote: {
    price: number;
    change_1d_pct: number;
    change_5d_pct: number;
    change_21d_pct: number;
    volume: number;
    as_of: string;
    sparkline: number[];
  };
  forecast: {
    action_signal: string;
    action_code: string;
    quantpulse_score: number;
    prob_up: number;
    raw_prob_up: number;
    meta_conviction: number;
    votes_up: number;
    total_models: number;
    consensus_ratio: number;
    model_dispersion: number;
    model_votes: Record<string, number>;
    ensemble_weights: Record<string, number>;
    conformal: {
      prediction_set: string[];
      verdict: string;
      certainty: string;
      set_size: number;
      q_hat_threshold: number;
    };
    barrier_plan: {
      horizon_days: number;
      entry_price: number;
      take_profit_price: number;
      take_profit_pct: number;
      stop_loss_price: number;
      stop_loss_pct: number;
      risk_reward_ratio: number;
    };
  };
  regime: {
    current: {
      id: number;
      name: string;
      short: string;
      color: string;
      confidence: number;
      probabilities: { bear: number; sideways: number; bull: number };
    };
    states: Array<{
      id: number;
      name: string;
      short: string;
      color: string;
      count: number;
      share_pct: number;
      stationary_pct: number;
      ann_return_pct: number;
      avg_vol_pct: number;
      expected_duration_days: number;
      persistence: number;
    }>;
    transition_matrix: number[][];
    train_end_date: string;
  };
  indicators: Array<{ name: string; value: number; unit: string; state: string }>;
  ffd_diagnostics: {
    optimal_d: number;
    critical_5pct: number;
    curve: Array<{ d: number; adf_stat: number; p_value: number; correlation: number; stationary: boolean }>;
  };
  barrier_distribution: Array<{ type: string; count: number; pct: number }>;
  models: {
    leaderboard: ModelRow[];
    ensemble_metrics: ModelRow;
    per_fold: Array<{
      fold_id: number;
      train_start: string;
      train_end: string;
      test_start: string;
      test_end: string;
      train_samples: number;
      test_samples: number;
      purged_count: number;
      embargo_count: number;
      ensemble_accuracy: number;
      ensemble_roc_auc: number;
      ensemble_brier: number;
      model_aucs: Record<string, number>;
    }>;
    per_regime: Array<{ regime_id: number; regime: string; samples: number; accuracy: number; roc_auc: number; brier_score: number }>;
    legacy_comparison: {
      rf_roc_auc: number;
      ensemble_roc_auc: number;
      rf_brier: number;
      ensemble_brier: number;
      majority_accuracy: number;
      ensemble_accuracy: number;
      auc_delta: number;
    };
    shap_model_name: string;
  };
  conformal: {
    alpha: number;
    gamma: number;
    target_coverage: number;
    empirical_coverage: number;
    singleton_rate: number;
    abstain_rate: number;
    avg_set_size: number;
    singleton_accuracy: number;
    singleton_count: number;
    timeline: Array<{
      date: string;
      alpha_t: number;
      target_coverage: number;
      rolling_coverage: number;
      set_size: number;
      q_hat: number;
      signal: string;
    }>;
  };
  xai: {
    method: string;
    base_value: number;
    global_importance: Array<{ feature: string; label: string; group: string; importance: number; share_pct: number }>;
    group_shares: Array<{ group: string; share_pct: number; importance: number }>;
    local_waterfall: Array<{ feature: string; label: string; group: string; value: number; contribution: number; direction: string }>;
  };
  backtest: BacktestPayload;
  sentiment: {
    ticker: string;
    aggregate_score: number;
    sentiment_label: string;
    article_count: number;
    bullish_count: number;
    bearish_count: number;
    neutral_count: number;
    articles: Array<{ title: string; publisher: string; link: string; published: string; score: number; label: string }>;
    live_only_note: string;
  } | null;
  chart: {
    bars: ChartBar[];
    markers: Array<{ time: string; position: 'aboveBar' | 'belowBar'; color: string; shape: 'arrowUp' | 'arrowDown'; text: string }>;
  };
  oos_replay: Record<string, unknown>;
  ai_analysis: {
    outlook: string;
    up_probability_pct: number;
    down_probability_pct: number;
    risk_score: number;
    risk_level: string;
    risk_components: Array<{ label: string; score: number; max: number }>;
    market_regime: string;
    volatility: string;
    annualized_vol_pct: number;
    prediction_horizon: string;
    confidence: string;
    summary: string;
    key_points: string[];
    generated_by: string;
  };
  macro_context: {
    fx_name: string;
    fx_level: number | null;
    fx_chg_5d_pct: number;
    crude_level: number | null;
    crude_chg_5d_pct: number;
    yield_10y_level: number | null;
    yield_chg_5d_bps: number;
    sector_ticker: string;
    sector_alpha_5d_pct: number;
    breadth_name: string;
    breadth_spread_5d_pct: number;
  };
  data_source: string;
  last_updated: string;
  cache_hit?: boolean;
  cache_age_sec?: number;
  disclaimer: string;
}

export interface MarketOverviewItem {
  ticker: string;
  label: string;
  unit: string;
  price: number;
  change_pct: number;
  as_of: string;
  sparkline: number[];
}

export interface CompareStockItem {
  ticker: string;
  name: string;
  sector: string;
  currency_symbol: string;
  price: number;
  change_1d_pct: number;
  change_21d_pct: number;
  outlook: string;
  prob_up: number;
  risk_score: number;
  risk_level: string;
  regime_name: string;
  regime_color: string;
  conformal_verdict: string;
  ann_vol_pct: number;
  roc_auc: number;
  brier_score: number;
  sharpe: number;
  max_drawdown_pct: number;
  summary: string;
}

export interface PredictionAccuracyResponse {
  total_logged: number;
  evaluated_count: number;
  pending_count: number;
  hit_rate_pct: number | null;
  live_brier_score: number | null;
  records: Array<{
    id: number;
    ticker: string;
    horizon: number;
    base_date: string;
    target_date: string;
    base_price: number;
    prob_up: number;
    predicted_dir: string;
    risk_score: number;
    conformal_verdict: string;
    status: string;
    evaluated_price?: number;
    actual_return_pct?: number;
    actual_dir?: string;
    is_correct?: boolean;
  }>;
}

export interface SystemStatusResponse {
  version: string;
  debug_mode: boolean;
  database_mode: string;
  gemini_enabled: boolean;
  cached_predictions: number;
  cache_ttl_hours: number;
  rate_limit_analyze_per_min: number;
  catalog_count: number;
  data_source: string;
  paid_plans_active: boolean;
}

export interface ScreenerRow {
  ticker: string;
  name: string;
  sector: string;
  currency_symbol: string;
  price: number;
  change_1d_pct: number;
  change_5d_pct: number;
  change_21d_pct: number;
  sparkline: number[];
  quantpulse_score: number;
  action_signal: string;
  action_code: string;
  prob_up: number;
  meta_conviction: number;
  conformal_verdict: string;
  conformal_certainty: string;
  regime_name: string;
  regime_color: string;
  roc_auc: number;
  accuracy: number;
  oos_sharpe: number;
  max_drawdown_pct: number;
  dsr: number;
  rsi_14: number;
  yz_vol_pct: number;
}

export interface PortfolioResponse {
  tickers: string[];
  skipped: Record<string, string>;
  period: string;
  trading_days: number;
  risk_free_rate_pct: number;
  asset_stats: Array<{ ticker: string; ann_return_pct: number; ann_volatility_pct: number; sharpe: number }>;
  correlation_matrix: number[][];
  allocations: Array<{
    id: string;
    name: string;
    ann_return_pct: number;
    ann_volatility_pct: number;
    sharpe: number;
    max_drawdown_pct: number;
    weights: Record<string, number>;
  }>;
  frontier_cloud: Array<{ vol_pct: number; ret_pct: number; sharpe: number }>;
  curves: Array<{ date: string; max_sharpe: number; risk_parity: number; min_var: number; equal_weight: number }>;
}

export interface BenchmarkResponse {
  generated_at?: string;
  methodology?: string;
  tickers_count?: number;
  status?: string;
  message?: string;
  aggregate?: Record<string, number>;
  tickers: Array<Record<string, string | number>>;
}

export interface RunHistoryItem {
  id: number;
  ticker: string;
  period: string;
  label_method: string;
  horizon: number;
  prob_up: number;
  conformal_verdict: string;
  regime_name: string;
  roc_auc: number;
  sharpe: number;
  dsr: number;
  quantpulse_score: number;
  created_at: string;
}

export interface PaperTradeItem {
  id: number;
  ticker: string;
  direction: string;
  quantity: number;
  entry_price: number;
  current_price: number;
  target_price: number | null;
  stop_price: number | null;
  signal_prob: number | null;
  notes: string;
  status: string;
  opened_at: string;
  closed_at: string | null;
  unrealized_pnl: number;
  return_pct: number;
}

export interface AlertItem {
  id: number;
  ticker: string;
  condition_type: string;
  threshold: number;
  active: number;
  created_at: string;
}

export interface UserSession {
  id: number;
  email: string;
  full_name: string;
  plan: string;
  token: string;
}
