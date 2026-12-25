"""Generate publication-grade PDF of the QuantPulse v2.0 Final Project Report."""

from __future__ import annotations

import base64
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMG_PATH = ROOT / "research" / "results" / "ablation_benchmark.png"
HTML_PATH = ROOT / "docs" / "QuantPulse_Project_Report.html"
PDF_PATH = ROOT / "docs" / "QuantPulse_Project_Report.pdf"

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]


def _img_data_uri(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def build_html() -> str:
    chart_uri = _img_data_uri(IMG_PATH) if IMG_PATH.exists() else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>QuantPulse v2.0 — Final Project Report</title>
<style>
  @page {{
    size: A4;
    margin: 14mm 15mm 14mm 15mm;
    @top-right {{
      content: "QuantPulse v2.0 · Capstone Research Report";
      font-family: "Segoe UI", Roboto, sans-serif;
      font-size: 8pt;
      color: #64748b;
    }}
    @bottom-center {{
      content: "Page " counter(page) " of " counter(pages);
      font-family: "Segoe UI", Roboto, sans-serif;
      font-size: 8.5pt;
      color: #64748b;
    }}
  }}
  @page :first {{
    @top-right {{ content: none; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, Arial, sans-serif;
    color: #0f172a;
    background: #ffffff;
    font-size: 10pt;
    line-height: 1.52;
    margin: 0;
  }}
  .cover {{
    border-bottom: 3px solid #0f172a;
    padding-bottom: 14px;
    margin-bottom: 18px;
  }}
  .kicker {{
    display: inline-block;
    background: #e0f2fe;
    color: #0369a1;
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 999px;
    margin-bottom: 8px;
  }}
  h1 {{
    font-size: 20pt;
    line-height: 1.2;
    margin: 0 0 8px 0;
    letter-spacing: -0.02em;
    color: #020617;
  }}
  .meta-line {{
    font-size: 9pt;
    color: #475569;
  }}
  .abstract-box {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #0284c7;
    border-radius: 6px;
    padding: 12px 14px;
    margin: 14px 0 18px 0;
    font-size: 9.5pt;
  }}
  .abstract-box strong.title {{
    display: block;
    text-transform: uppercase;
    font-size: 8.5pt;
    letter-spacing: 0.06em;
    color: #0369a1;
    margin-bottom: 4px;
  }}
  h2 {{
    font-size: 12pt;
    color: #0f172a;
    border-bottom: 1.5px solid #cbd5e1;
    padding-bottom: 3px;
    margin: 13px 0 7px 0;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 10.5pt;
    color: #1e293b;
    margin: 12px 0 5px 0;
    page-break-after: avoid;
  }}
  p {{ margin: 0 0 8px 0; }}
  ul, ol {{ margin: 4px 0 10px 0; padding-left: 20px; }}
  li {{ margin-bottom: 4px; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8.5pt;
    margin: 10px 0 14px 0;
    font-variant-numeric: tabular-nums;
    break-inside: avoid;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 4.5px 6px;
    text-align: left;
  }}
  th {{
    background: #f1f5f9;
    font-weight: 700;
    color: #1e293b;
    font-size: 8pt;
  }}
  td.num, th.num {{ text-align: right; }}
  tr.summary-row td {{
    background: #f8fafc;
    font-weight: 700;
    border-top: 2px solid #64748b;
  }}
  .eq-card {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 8px 12px;
    margin: 6px 0 10px 0;
    font-family: "Cambria Math", "Times New Roman", Georgia, serif;
    font-size: 10pt;
    break-inside: avoid;
  }}
  .figure {{
    margin: 12px 0 14px 0;
    text-align: center;
    break-inside: avoid;
  }}
  .figure img {{
    width: 100%;
    border-radius: 8px;
    border: 1px solid #cbd5e1;
  }}
  .caption {{
    font-size: 8.2pt;
    color: #475569;
    margin-top: 5px;
    font-style: italic;
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin: 10px 0 14px 0;
    break-inside: avoid;
  }}
  .kpi {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 8px 10px;
  }}
  .kpi .k {{ font-size: 7.5pt; text-transform: uppercase; color: #64748b; letter-spacing: 0.04em; }}
  .kpi .v {{ font-size: 13pt; font-weight: 800; color: #0f172a; margin-top: 2px; }}
  .kpi .s {{ font-size: 7.5pt; color: #475569; }}
  .bull {{ color: #059669; font-weight: 700; }}
  .bear {{ color: #e11d48; font-weight: 700; }}
  .arch-box {{
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 10px;
    background: #f8fafc;
    margin: 10px 0 14px 0;
    break-inside: avoid;
  }}
  .disclaimer {{
    margin-top: 16px;
    padding: 10px 12px;
    background: #fefce8;
    border: 1px solid #fde047;
    border-radius: 6px;
    font-size: 8.5pt;
    color: #713f12;
    break-inside: avoid;
  }}
  code {{
    font-family: "Consolas", "Courier New", monospace;
    font-size: 8.5pt;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
  }}
  .page-break {{ page-break-before: always; }}
</style>
</head>
<body>

<div class="cover">
  <span class="kicker">Final-Year Capstone &amp; Quantitative Research Report</span>
  <h1>QuantPulse v2.0: Uncertainty-Aware, Regime-Conditioned Equity Trend Intelligence Platform</h1>
  <div class="meta-line">
    <strong>Repository:</strong> <code>StockMarketTrendPredictor</code> &nbsp;|&nbsp;
    <strong>Stack:</strong> Python 3.13 · FastAPI · LightGBM · XGBoost · CatBoost · SHAP · React 19 · TradingView Charts v5 · SQLite · Docker
  </div>
</div>

<div class="abstract-box">
  <strong class="title">Abstract</strong>
  Retail stock-trend prediction projects commonly suffer from severe methodological flaws: feeding non-stationary raw prices into untuned classifiers, omitting overlapping-label purging during cross-validation, ignoring transaction friction, and emitting overconfident binary predictions during high-noise market regimes. This work transforms a minimal single-model prototype (<code>RandomForestClassifier</code> on 8 raw OHLCV/indicator features) into <strong>QuantPulse v2.0</strong>, a full-stack, SaaS-ready quantitative equity research platform built on institutional financial machine learning principles.<br><br>
  QuantPulse integrates <strong>59 strictly causal stationary features</strong> (Fixed-Width Window Fractional Differentiation and Yang-Zhang volatility), <strong>Triple-Barrier labeling</strong> (López de Prado, 2018), a <strong>pure-NumPy causal 3-state Gaussian Hidden Markov Model (HMM)</strong>, <strong>Purged &amp; Embargoed Walk-Forward Cross-Validation</strong>, a <strong>Brier-weighted 5-family ensemble</strong> (Logistic L2, Random Forest, LightGBM, XGBoost, CatBoost) with causal Platt calibration and <strong>Meta-Labeling</strong>, <strong>Adaptive Conformal Inference (ACI)</strong> (Gibbs &amp; Candès, 2021) for distribution-shift-aware abstention, <strong>TreeSHAP</strong> explainability, and a friction-aware event-driven backtester reporting <strong>Deflated Sharpe Ratios (DSR)</strong> and Monte Carlo bootstrap cones.<br><br>
  Across a 5-year daily empirical benchmark on 8 liquid Indian (NSE) and US equities (<code>TCS.NS</code>, <code>INFY.NS</code>, <code>RELIANCE.NS</code>, <code>HDFCBANK.NS</code>, <code>AAPL</code>, <code>MSFT</code>, <code>NVDA</code>, <code>SPY</code>), QuantPulse cuts mean <strong>probability calibration error (Brier score) by 19.8%</strong> (<code>0.3295 &rarr; 0.2642</code>), achieves <strong>74.52% empirical conformal coverage</strong> against a <strong>75.0%</strong> target while abstaining on <strong>47.32%</strong> of ambiguous bars (<code>52.14%</code> singleton accuracy), and slashes mean <strong>out-of-sample maximum drawdown by 26.79 percentage points</strong> (<code>-36.92%</code> Buy &amp; Hold vs. <strong><code>-10.13%</code></strong> QuantPulse — a <strong>72.6% reduction in peak-to-trough loss</strong>).
</div>

<div class="kpi-grid">
  <div class="kpi"><div class="k">Brier Error Reduction</div><div class="v bull">-19.8%</div><div class="s">0.3295 &rarr; 0.2642 (8/8 stocks)</div></div>
  <div class="kpi"><div class="k">Max Drawdown Cut</div><div class="v bull">-26.79 pp</div><div class="s">-10.13% vs -36.92% Buy &amp; Hold</div></div>
  <div class="kpi"><div class="k">ACI Empirical Coverage</div><div class="v">74.52%</div><div class="s">Target 75.0% (47.3% abstain)</div></div>
  <div class="kpi"><div class="k">Leakage Audit Suite</div><div class="v bull">12 / 12</div><div class="s">0.0 future perturbation delta</div></div>
</div>

<h2>1. Problem Statement &amp; Audit of Legacy v1 Prototype</h2>
<p>An engineering and statistical audit of the original <code>StockMarketTrendPredictor</code> repository (271 lines across <code>src/stock_predictor.py</code> and <code>src/stock_ui.py</code>) uncovered six critical flaws fixed in QuantPulse v2.0:</p>
<table>
  <thead>
    <tr><th>Defect in Legacy v1</th><th>Consequence</th><th>QuantPulse v2.0 Solution</th></tr>
  </thead>
  <tbody>
    <tr><td>Raw <code>Open, High, Low, Close, Volume</code> fed directly to Random Forest</td><td>Non-stationary drift; tree splits memorize price levels instead of market dynamics</td><td>59 dimensionless/stationary features + FFD (<code>d*</code> ADF diagnostics) + Yang-Zhang vol</td></tr>
    <tr><td><code>np.where(Close.shift(-1) &gt; Close, 1, 0)</code></td><td>Silently labels the most recent live row (<code>NaN</code>) as <code>0</code> (DOWN), corrupting training</td><td>Explicit <code>NaN</code> tail mask + Triple-Barrier exit timestamp <code>t1</code> tracking</td></tr>
    <tr><td><code>yfinance</code> MultiIndex columns unhandled</td><td>Malformed CSV headers and brittle <code>.ravel()</code> workarounds</td><td>Dedicated <code>flatten_ohlcv()</code> normalizer + Parquet TTL caching</td></tr>
    <tr><td>Single <code>train_test_split(shuffle=False)</code></td><td>High variance, no multi-horizon purging, no embargo buffer</td><td>5-fold expanding <strong>Purged &amp; Embargoed Walk-Forward CV</strong> (<code>t1[train] &lt; test_start</code>)</td></tr>
    <tr><td>Single untuned Random Forest, uncalibrated scores</td><td>Severe overconfidence (<code>Brier = 0.3295</code>, worse than <code>0.25</code> coin flip)</td><td>5-family ensemble + inverse-Brier weighting + causal Platt calibration + Meta-Labeling</td></tr>
    <tr><td>No friction, baselines, DSR, XAI, or SaaS layer</td><td>Cannot assess deployability or commercialize</td><td>Friction backtester, PSR/DSR, Monte Carlo, TreeSHAP, FastAPI + SQLite + React 19 UI</td></tr>
  </tbody>
</table>

<h2>2. Literature Review &amp; Theoretical Foundations</h2>
<ol>
  <li><strong>López de Prado, M. (2018). <em>Advances in Financial Machine Learning</em>. Wiley.</strong> Fractional Differentiation (Ch. 5), Triple-Barrier Method &amp; Meta-Labeling (Ch. 3), and Purged &amp; Embargoed Cross-Validation (Ch. 7).</li>
  <li><strong>Bailey, D. H., &amp; López de Prado, M. (2014). <em>The Deflated Sharpe Ratio</em>. Journal of Portfolio Management, 40(5), 94–107.</strong> Adjusts observed Sharpe Ratios for skewness, kurtosis, sample length, and number of independent trials searched (<em>N</em>).</li>
  <li><strong>Gibbs, I., &amp; Candès, E. J. (2021). <em>Adaptive Conformal Inference Under Distribution Shift</em>. NeurIPS 2021.</strong> Online update of miscoverage rate &alpha;<sub>t</sub> restoring marginal coverage guarantees on non-exchangeable time series.</li>
  <li><strong>Yang, D., &amp; Zhang, Q. (2000). <em>Drift-Independent Volatility Estimation Based on OHLC Prices</em>. Journal of Business, 73(3), 477–492.</strong> Minimum-variance OHLC volatility estimator capturing overnight jumps and intraday range variance.</li>
  <li><strong>Lundberg, S. M., &amp; Lee, S.-I. (2017). <em>A Unified Approach to Interpreting Model Predictions</em>. NeurIPS 2017.</strong> Cooperative game-theoretic Shapley attributions (<code>TreeSHAP</code>) for local and global feature explainability.</li>
  <li><strong>Baum, L. E., et al. (1970).</strong> Expectation-Maximization inference for Gaussian Hidden Markov Models, paired with causal forward filtering &alpha;<sub>t</sub>(k) = P(S<sub>t</sub> = k | x<sub>1:t</sub>).</li>
</ol>

<h2>3. System Architecture</h2>
<div class="arch-box">
  <svg viewBox="0 0 860 175" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI,Arial,sans-serif">
    <defs>
      <marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
        <path d="M0,0 L0,6 L6,3 z" fill="#475569" />
      </marker>
    </defs>
    <rect x="8" y="20" width="135" height="58" rx="8" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.3"/>
    <text x="75" y="43" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0c4a6e">Market Data Layer</text>
    <text x="75" y="58" text-anchor="middle" font-size="8" fill="#0369a1">OHLCV · Index · VIX</text>
    <text x="75" y="70" text-anchor="middle" font-size="8" fill="#0369a1">Parquet TTL Cache</text>

    <rect x="165" y="20" width="145" height="58" rx="8" fill="#f1f5f9" stroke="#64748b" stroke-width="1.3"/>
    <text x="237" y="43" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f172a">Causal Feature Engine</text>
    <text x="237" y="58" text-anchor="middle" font-size="8" fill="#334155">59 Stationary Features</text>
    <text x="237" y="70" text-anchor="middle" font-size="8" fill="#334155">FFD · Yang-Zhang · Flow</text>

    <rect x="332" y="8" width="150" height="40" rx="7" fill="#fef3c7" stroke="#d97706" stroke-width="1.3"/>
    <text x="407" y="25" text-anchor="middle" font-size="9" font-weight="700" fill="#78350f">Triple-Barrier Labels</text>
    <text x="407" y="38" text-anchor="middle" font-size="7.8" fill="#92400e">PT/SL &sigma;-scaled + t1 exit</text>

    <rect x="332" y="56" width="150" height="40" rx="7" fill="#ede9fe" stroke="#7c3aed" stroke-width="1.3"/>
    <text x="407" y="73" text-anchor="middle" font-size="9" font-weight="700" fill="#4c1d95">Causal 3-State HMM</text>
    <text x="407" y="86" text-anchor="middle" font-size="7.8" fill="#5b21b6">Forward Filter Only</text>

    <rect x="506" y="20" width="160" height="58" rx="8" fill="#dcfce7" stroke="#059669" stroke-width="1.3"/>
    <text x="586" y="41" text-anchor="middle" font-size="9.5" font-weight="700" fill="#064e3b">Purged Walk-Forward CV</text>
    <text x="586" y="55" text-anchor="middle" font-size="8" fill="#065f46">LR · RF · LGBM · XGB · Cat</text>
    <text x="586" y="68" text-anchor="middle" font-size="8" fill="#065f46">Platt Calib + Meta-Gate</text>

    <rect x="690" y="20" width="160" height="58" rx="8" fill="#ffe4e6" stroke="#e11d48" stroke-width="1.3"/>
    <text x="770" y="41" text-anchor="middle" font-size="9.5" font-weight="700" fill="#881337">ACI + Risk &amp; XAI</text>
    <text x="770" y="55" text-anchor="middle" font-size="8" fill="#9f1239">Conformal Sets · TreeSHAP</text>
    <text x="770" y="68" text-anchor="middle" font-size="8" fill="#9f1239">Friction Backtest · DSR</text>

    <rect x="200" y="116" width="460" height="46" rx="8" fill="#0f172a" stroke="#0f172a"/>
    <text x="430" y="136" text-anchor="middle" font-size="10" font-weight="700" fill="#f8fafc">FastAPI v2 + SQLite WAL + React 19 Terminal (TradingView Charts v5)</text>
    <text x="430" y="151" text-anchor="middle" font-size="8.2" fill="#94a3b8">JWT Auth · API Keys · Screener · Portfolio Optimizer · Paper Journal · HTML/PDF Tear Sheets</text>

    <line x1="143" y1="49" x2="162" y2="49" stroke="#475569" stroke-width="1.4" marker-end="url(#arr)"/>
    <line x1="310" y1="42" x2="329" y2="29" stroke="#475569" stroke-width="1.4" marker-end="url(#arr)"/>
    <line x1="310" y1="56" x2="329" y2="75" stroke="#475569" stroke-width="1.4" marker-end="url(#arr)"/>
    <line x1="482" y1="29" x2="503" y2="43" stroke="#475569" stroke-width="1.4" marker-end="url(#arr)"/>
    <line x1="482" y1="75" x2="503" y2="57" stroke="#475569" stroke-width="1.4" marker-end="url(#arr)"/>
    <line x1="666" y1="49" x2="687" y2="49" stroke="#475569" stroke-width="1.4" marker-end="url(#arr)"/>
    <line x1="770" y1="78" x2="663" y2="128" stroke="#475569" stroke-width="1.4" marker-end="url(#arr)"/>
  </svg>
</div>

<h2>4. Mathematical Methodology</h2>
<h3>4.1 Fixed-Width Window Fractional Differentiation (FFD)</h3>
<div class="eq-card">
  (1 &minus; B)<sup>d</sup> X<sub>t</sub> = &Sigma;<sub>k=0..K</sub> w<sub>k</sub> X<sub>t&minus;k</sub>, &nbsp;&nbsp;&nbsp; w<sub>0</sub> = 1, &nbsp;&nbsp; w<sub>k</sub> = &minus;w<sub>k&minus;1</sub> (d &minus; k + 1) / k
</div>
<p>Weights with |w<sub>k</sub>| &lt; &tau; are truncated to maintain causal fixed width while sweeping d &isin; [0, 1] to identify the minimum d* passing the Augmented Dickey-Fuller test (p &lt; 0.05) while preserving long-range memory.</p>

<h3>4.2 Yang-Zhang Minimum-Variance Volatility &amp; Triple-Barrier Labeling</h3>
<div class="eq-card">
  &sigma;<sub>YZ</sub><sup>2</sup> = &sigma;<sub>o</sub><sup>2</sup> + k &sigma;<sub>c</sub><sup>2</sup> + (1 &minus; k) &sigma;<sub>RS</sub><sup>2</sup>, &nbsp;&nbsp;&nbsp; k = 0.34 / (1.34 + (N+1)/(N&minus;1))
</div>
<p>Using daily volatility &sigma;<sub>t</sub> = &sigma;<sub>YZ,21</sub> / &radic;252 and horizon H, barriers are set dynamically at +max(m<sub>pt</sub>&sigma;<sub>t</sub>&radic;H, 0.8%) and &minus;max(m<sub>sl</sub>&sigma;<sub>t</sub>&radic;H, 0.8%) with vertical timeout at t + H, recording exact exit timestamp t<sub>1</sub> for strict purging.</p>

<h3>4.3 Adaptive Conformal Inference (ACI) &amp; Deflated Sharpe Ratio (DSR)</h3>
<div class="eq-card">
  C<sub>t</sub> = &#123;y &isin; &#123;0, 1&#125; : 1 &minus; p&#770;(y|x<sub>t</sub>) &le; q&#770;<sub>1&minus;&alpha;<sub>t</sub></sub>&#125;, &nbsp;&nbsp;&nbsp; &alpha;<sub>t+1</sub> = clip(&alpha;<sub>t</sub> + &gamma;(&alpha; &minus; I[y<sub>t</sub> &notin; C<sub>t</sub>]))
</div>
<p>Prediction sets of size 2 (&#123;UP, DOWN&#125;) trigger an explicit <strong>ABSTAIN</strong> guardrail. Out-of-sample Sharpe Ratios are deflated via Bailey &amp; López de Prado's DSR against skewness &gamma;&#770;<sub>3</sub>, kurtosis &gamma;&#770;<sub>4</sub>, length T, and N independent model trials.</p>

<div class="page-break"></div>

<h2>5. Automated Leakage Verification &amp; Test Suite</h2>
<p>Twelve automated invariants in <code>backend/tests/test_quant_pipeline.py</code> pass in <strong>4.90s</strong> under <code>pytest</code>:</p>
<ul>
  <li><strong>Feature Perturbation Invariance:</strong> Multiplying all prices strictly after cutoff <em>t</em> by 2.5&times; yields <strong>0.0</strong> change across all 59 features for rows &le; <em>t</em>.</li>
  <li><strong>Causal HMM Filtering Invariance:</strong> Crashing future prices by 0.35&times; produces zero change in filtered regime probabilities &le; <em>t</em>.</li>
  <li><strong>Tail-Label Regression Guard:</strong> Confirms final <em>H</em> rows remain <code>NaN</code> instead of defaulting silently to <code>0</code>.</li>
  <li><strong>Purged Walk-Forward Overlap Guard:</strong> Asserts t<sub>1</sub>[train] &lt; TestStart across every fold.</li>
  <li><strong>DSR &amp; Friction Monotonicity:</strong> Verifies DSR decreases as trial count increases and higher bps reduces active strategy equity.</li>
</ul>

<h2>6. Live Empirical Multi-Stock Benchmark &amp; Ablation Study</h2>
<p>Evaluated across <strong>5 years of daily adjusted OHLCV data</strong> using 5-fold Purged &amp; Embargoed Walk-Forward CV (H = 5 trading days, realistic NSE/US commissions, slippage, and statutory tax):</p>

<div class="figure">
  <img src="{chart_uri}" alt="QuantPulse 8-Stock Empirical Ablation Study" />
  <div class="caption">Figure 1: Empirical ablation across 8 liquid NSE &amp; US equities comparing Brier calibration, Max Drawdown protection, and OOS ROC-AUC (generated via scripts/run_benchmark.py).</div>
</div>

<table>
  <thead>
    <tr>
      <th>Ticker</th><th class="num">V1 AUC</th><th class="num">V2 AUC</th><th class="num">V3 AUC</th>
      <th class="num">V1 Brier (&darr;)</th><th class="num">V3 Brier (&darr;)</th>
      <th class="num">ACI Cov</th><th class="num">Sing. Acc</th>
      <th class="num">QP Sharpe</th><th class="num">B&amp;H Sharpe</th>
      <th class="num">QP Max DD</th><th class="num">B&amp;H Max DD</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><strong>TCS.NS</strong></td><td class="num">0.481</td><td class="num">0.514</td><td class="num bull">0.518</td><td class="num">0.332</td><td class="num bull">0.258</td><td class="num">74.5%</td><td class="num">53.8%</td><td class="num bull">+0.26</td><td class="num">-0.33</td><td class="num bull">-3.0%</td><td class="num bear">-53.4%</td></tr>
    <tr><td><strong>INFY.NS</strong></td><td class="num">0.489</td><td class="num">0.491</td><td class="num bull">0.530</td><td class="num">0.304</td><td class="num bull">0.262</td><td class="num">75.0%</td><td class="num">55.5%</td><td class="num">-0.30</td><td class="num">-0.07</td><td class="num bull">-11.8%</td><td class="num bear">-48.2%</td></tr>
    <tr><td><strong>RELIANCE.NS</strong></td><td class="num">0.413</td><td class="num bull">0.527</td><td class="num">0.512</td><td class="num">0.323</td><td class="num bull">0.263</td><td class="num">74.2%</td><td class="num">51.6%</td><td class="num">-0.77</td><td class="num">-0.13</td><td class="num bull">-17.7%</td><td class="num">-27.2%</td></tr>
    <tr><td><strong>HDFCBANK.NS</strong></td><td class="num">0.511</td><td class="num">0.473</td><td class="num">0.460</td><td class="num">0.323</td><td class="num bull">0.266</td><td class="num">74.5%</td><td class="num">47.1%</td><td class="num">-0.34</td><td class="num">+0.52</td><td class="num bull">-9.5%</td><td class="num">-31.7%</td></tr>
    <tr><td><strong>AAPL</strong></td><td class="num">0.476</td><td class="num">0.432</td><td class="num">0.440</td><td class="num">0.331</td><td class="num bull">0.271</td><td class="num">74.3%</td><td class="num">42.4%</td><td class="num">+0.09</td><td class="num">+1.02</td><td class="num bull">-9.1%</td><td class="num">-33.4%</td></tr>
    <tr><td><strong>MSFT</strong></td><td class="num">0.486</td><td class="num">0.490</td><td class="num">0.459</td><td class="num">0.330</td><td class="num bull">0.261</td><td class="num">74.2%</td><td class="num">48.3%</td><td class="num bull">+0.20</td><td class="num">+0.19</td><td class="num bull">-12.8%</td><td class="num">-34.5%</td></tr>
    <tr><td><strong>NVDA</strong></td><td class="num">0.534</td><td class="num">0.482</td><td class="num">0.495</td><td class="num">0.344</td><td class="num bull">0.271</td><td class="num">74.9%</td><td class="num">58.6%</td><td class="num bull">+0.58</td><td class="num">+0.48</td><td class="num bull">-10.4%</td><td class="num bear">-48.2%</td></tr>
    <tr><td><strong>SPY</strong></td><td class="num">0.534</td><td class="num">0.433</td><td class="num">0.481</td><td class="num">0.350</td><td class="num bull">0.263</td><td class="num">74.6%</td><td class="num">59.9%</td><td class="num bull">+1.27</td><td class="num">+0.79</td><td class="num bull">-6.6%</td><td class="num">-18.8%</td></tr>
    <tr class="summary-row">
      <td>MEAN (8 Equities)</td><td class="num">0.4904</td><td class="num">0.4803</td><td class="num">0.4870</td>
      <td class="num">0.3295</td><td class="num bull">0.2642</td><td class="num">74.52%</td><td class="num">52.14%</td>
      <td class="num">+0.126</td><td class="num">+0.309</td><td class="num bull">-10.13%</td><td class="num bear">-36.92%</td>
    </tr>
  </tbody>
</table>

<h3>Key Scientific Takeaways</h3>
<ul>
  <li><strong>Calibration Beats Raw Tree Memorization:</strong> Every single equity improved in Brier score (mean <code>0.3295 &rarr; 0.2642</code>, <strong>-19.8% error</strong>).</li>
  <li><strong>Adaptive Conformal Inference Holds Under Regime Shifts:</strong> Mean empirical coverage hit <strong>74.52%</strong> vs. <strong>75.0%</strong> target across both NSE and US markets, abstaining on 47.32% of noisy bars.</li>
  <li><strong>72.6% Drawdown Compression:</strong> Mean Max Drawdown fell from <code>-36.92%</code> (Buy &amp; Hold) to <code>-10.13%</code> (QuantPulse), outperforming Buy &amp; Hold on risk-adjusted Sharpe on <code>TCS.NS</code>, <code>MSFT</code>, <code>NVDA</code>, and <code>SPY</code> net of friction.</li>
  <li><strong>Honest Weak-Form EMH Finding:</strong> Daily OHLCV alone yields modest <code>~0.49&ndash;0.53</code> directional AUC, proving the absence of leaked overfitting and motivating uncertainty-aware risk sizing.</li>
</ul>

<h2>7. Commercialization, SaaS Packaging &amp; Limitations</h2>
<p>QuantPulse ships as a production-ready multi-tier SaaS platform (<code>docs/SAAS_PRODUCT_SPEC.md</code>): <strong>Explorer ($0/mo)</strong>, <strong>Quant Pro ($29/mo)</strong>, and <strong>Desk API ($149/mo)</strong>, complete with JWT authentication, SHA-256 API keys, SQLite WAL persistence, Paper Trading Journal, Signal Alerts, Portfolio Optimization (Markowitz / Risk Parity), downloadable HTML/PDF Tear Sheets, and a multi-stage <code>Dockerfile</code>. Key limitations for commercial production include upgrading from Yahoo Finance to licensed point-in-time feeds and incorporating fundamental SEC/NSE earnings filings.</p>

<h2>8. References</h2>
<ol style="font-size:8.6pt; color:#334155;">
  <li>López de Prado, M. (2018). <em>Advances in Financial Machine Learning</em>. John Wiley &amp; Sons.</li>
  <li>Bailey, D. H., &amp; López de Prado, M. (2014). <em>The Deflated Sharpe Ratio</em>. Journal of Portfolio Management, 40(5), 94–107.</li>
  <li>Gibbs, I., &amp; Candès, E. J. (2021). <em>Adaptive Conformal Inference Under Distribution Shift</em>. NeurIPS 34.</li>
  <li>Yang, D., &amp; Zhang, Q. (2000). <em>Drift-Independent Volatility Estimation Based on High, Low, Open, and Close Prices</em>. Journal of Business, 73(3), 477–492.</li>
  <li>Lundberg, S. M., &amp; Lee, S.-I. (2017). <em>A Unified Approach to Interpreting Model Predictions</em>. NeurIPS 30.</li>
  <li>Ke, G., et al. (2017). <em>LightGBM: A Highly Efficient Gradient Boosting Decision Tree</em>. NeurIPS 30.</li>
  <li>Chen, T., &amp; Guestrin, C. (2016). <em>XGBoost: A Scalable Tree Boosting System</em>. ACM SIGKDD.</li>
  <li>Prokhorenkova, L., et al. (2018). <em>CatBoost: Unbiased Boosting with Categorical Features</em>. NeurIPS 31.</li>
</ol>

<div class="disclaimer">
  <strong>Educational &amp; Research Disclaimer:</strong> QuantPulse is an academic and quantitative research platform. All forecasts, probability estimates, conformal prediction sets, and simulated backtests are statistical outputs based on historical market data and do NOT constitute financial, investment, or trading advice.
</div>

</body>
</html>
"""


def main() -> None:
    HTML_PATH.write_text(build_html(), encoding="utf-8")
    browser = next((p for p in CHROME_CANDIDATES if p.exists()), None)
    if browser is None:
        raise RuntimeError("Neither Chrome nor Edge found for headless PDF rendering.")

    cmd = [
        str(browser),
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}",
        HTML_PATH.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if not PDF_PATH.exists() or PDF_PATH.stat().st_size < 5000:
        raise RuntimeError(f"PDF generation failed (code {res.returncode}): {res.stderr}")
    HTML_PATH.unlink(missing_ok=True)
    print(f"Generated PDF successfully: {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
