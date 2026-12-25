"""Self-contained Institutional HTML Research Tear-Sheet generator (Print-to-PDF ready)."""

from __future__ import annotations

import html
from datetime import datetime, timezone
from typing import Any


def generate_tearsheet_html(result: dict[str, Any]) -> str:
    meta = result["meta"]
    quote = result["quote"]
    fc = result["forecast"]
    reg = result["regime"]["current"]
    ens = result["models"]["ensemble_metrics"]
    conf = result["conformal"]
    bt = result["backtest"]
    qp = bt["strategies"][0]
    bh = bt["strategies"][-1]
    sym = html.escape(meta["currency_symbol"])

    leader_rows = "\n".join(
        f"<tr>"
        f"<td>{html.escape(r['name'])}</td>"
        f"<td>{html.escape(r['family'])}</td>"
        f"<td class='num'>{r['roc_auc']:.4f}</td>"
        f"<td class='num'>{r['balanced_accuracy'] * 100:.1f}%</td>"
        f"<td class='num'>{r['mcc']:.3f}</td>"
        f"<td class='num'>{r['brier_score']:.4f}</td>"
        f"<td class='num'>{r['ece']:.4f}</td>"
        f"</tr>"
        for r in result["models"]["leaderboard"]
    )

    strat_rows = "\n".join(
        f"<tr>"
        f"<td><strong>{html.escape(s['name'])}</strong></td>"
        f"<td class='num'>{s['total_return_pct']:+.2f}%</td>"
        f"<td class='num'>{s['cagr_pct']:+.2f}%</td>"
        f"<td class='num'>{s['sharpe']:.3f}</td>"
        f"<td class='num'>{s['sortino']:.3f}</td>"
        f"<td class='num'>{s['max_drawdown_pct']:.2f}%</td>"
        f"<td class='num'>{s['var_95_pct']:.2f}%</td>"
        f"<td class='num'>{s['dsr']:.3f}</td>"
        f"</tr>"
        for s in bt["strategies"]
    )

    driver_rows = "\n".join(
        f"<tr>"
        f"<td>{html.escape(d['label'])}</td>"
        f"<td>{html.escape(d['group'])}</td>"
        f"<td class='num'>{d['value']:.4f}</td>"
        f"<td class='num {'bull' if d['contribution'] >= 0 else 'bear'}'>{d['contribution']:+.5f}</td>"
        f"</tr>"
        for d in result["xai"]["local_waterfall"][:10]
    )

    gen_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>QuantPulse Tear Sheet — {html.escape(meta['ticker'])}</title>
<style>
  :root {{ --ink: #0f172a; --muted: #475569; --line: #cbd5e1; --bg: #ffffff; --panel: #f8fafc; --bull: #059669; --bear: #e11d48; --accent: #0284c7; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: var(--ink); background: var(--bg); margin: 0; padding: 32px; line-height: 1.45; }}
  .wrap {{ max-width: 980px; margin: 0 auto; }}
  header {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 3px solid var(--ink); padding-bottom: 14px; margin-bottom: 24px; }}
  h1 {{ margin: 0; font-size: 28px; letter-spacing: -0.02em; }}
  h2 {{ margin: 28px 0 10px; font-size: 16px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); border-bottom: 1px solid var(--line); padding-bottom: 6px; }}
  .subtitle {{ color: var(--muted); font-size: 13px; margin-top: 4px; }}
  .badge {{ display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; background: #e0f2fe; color: var(--accent); }}
  .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 18px; }}
  .card {{ background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 12px 14px; }}
  .card .k {{ font-size: 11px; text-transform: uppercase; color: var(--muted); letter-spacing: 0.04em; }}
  .card .v {{ font-size: 20px; font-weight: 700; margin-top: 4px; font-variant-numeric: tabular-nums; }}
  .bull {{ color: var(--bull); }}
  .bear {{ color: var(--bear); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; }}
  th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--line); text-align: left; }}
  th {{ background: var(--panel); font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }}
  td.num, th.num {{ text-align: right; }}
  .note {{ margin-top: 28px; padding: 12px 14px; background: #fefce8; border: 1px solid #fde047; border-radius: 6px; font-size: 12px; color: #713f12; }}
  @media print {{ body {{ padding: 14px; }} }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <span class="badge">QUANTPULSE INSTITUTIONAL RESEARCH MEMO</span>
      <h1>{html.escape(meta['ticker'])} · {html.escape(meta['name'])}</h1>
      <div class="subtitle">{html.escape(meta['sector'])} · {html.escape(meta['market'])} · Data: {meta['data_start']} → {meta['data_end']} ({meta['total_trading_days']} trading days)</div>
    </div>
    <div style="text-align:right">
      <div style="font-size:26px;font-weight:800;font-variant-numeric:tabular-nums">{sym}{quote['price']:,.2f}</div>
      <div class="subtitle {'bull' if quote['change_1d_pct'] >= 0 else 'bear'}">{quote['change_1d_pct']:+.2f}% 1D · Generated {gen_time}</div>
    </div>
  </header>

  <div class="grid">
    <div class="card"><div class="k">Live Signal</div><div class="v" style="font-size:15px">{html.escape(fc['action_signal'])}</div></div>
    <div class="card"><div class="k">Calibrated P(UP)</div><div class="v">{fc['prob_up'] * 100:.1f}%</div></div>
    <div class="card"><div class="k">Conformal Set</div><div class="v" style="font-size:16px">{"{" + ", ".join(fc['conformal']['prediction_set']) + "}"}</div></div>
    <div class="card"><div class="k">QuantPulse Score</div><div class="v">{fc['quantpulse_score']} / 100</div></div>
    <div class="card"><div class="k">HMM Market Regime</div><div class="v" style="font-size:15px">{html.escape(reg['name'])}</div></div>
    <div class="card"><div class="k">OOS Ensemble ROC-AUC</div><div class="v">{ens['roc_auc']:.4f}</div></div>
    <div class="card"><div class="k">Strategy Sharpe / DSR</div><div class="v">{qp['sharpe']:.2f} / {qp['dsr']:.2f}</div></div>
    <div class="card"><div class="k">Max DD vs Buy &amp; Hold</div><div class="v">{qp['max_drawdown_pct']:.1f}% vs {bh['max_drawdown_pct']:.1f}%</div></div>
  </div>

  <h2>1. Purged Walk-Forward Model Zoo Leaderboard ({meta['oos_samples']} OOS Samples)</h2>
  <p class="subtitle">Labeling: {html.escape(meta['label_method'])} · Horizon: {meta['horizon']} trading days · PT/SL: {meta['pt_mult']}σ / {meta['sl_mult']}σ · Embargo: {meta['embargo_bars']} bars · Features: {meta['feature_count']} stationary causal features</p>
  <table>
    <thead><tr><th>Model</th><th>Family</th><th class="num">ROC-AUC</th><th class="num">Bal. Acc</th><th class="num">MCC</th><th class="num">Brier</th><th class="num">ECE</th></tr></thead>
    <tbody>{leader_rows}</tbody>
  </table>

  <h2>2. Out-of-Sample Strategy Backtest (Friction: {bt['params']['one_way_cost_bps']} bps one-way)</h2>
  <table>
    <thead><tr><th>Strategy</th><th class="num">Total Ret</th><th class="num">CAGR</th><th class="num">Sharpe</th><th class="num">Sortino</th><th class="num">Max DD</th><th class="num">VaR 95%</th><th class="num">DSR</th></tr></thead>
    <tbody>{strat_rows}</tbody>
  </table>

  <h2>3. Adaptive Conformal Inference (ACI) Diagnostics</h2>
  <div class="grid">
    <div class="card"><div class="k">Target Coverage</div><div class="v">{conf['target_coverage'] * 100:.1f}%</div></div>
    <div class="card"><div class="k">Empirical Coverage</div><div class="v">{conf['empirical_coverage'] * 100:.1f}%</div></div>
    <div class="card"><div class="k">Singleton Accuracy</div><div class="v">{conf['singleton_accuracy'] * 100:.1f}%</div></div>
    <div class="card"><div class="k">Abstention Rate</div><div class="v">{conf['abstain_rate'] * 100:.1f}%</div></div>
  </div>

  <h2>4. Explainable AI — Local Driver Attribution ({html.escape(result['xai']['method'])})</h2>
  <table>
    <thead><tr><th>Feature</th><th>Domain Group</th><th class="num">Latest Value</th><th class="num">SHAP Contribution</th></tr></thead>
    <tbody>{driver_rows}</tbody>
  </table>

  <div class="note">
    <strong>Educational Research Disclaimer:</strong> {html.escape(result['disclaimer'])}
  </div>
</div>
</body>
</html>"""
