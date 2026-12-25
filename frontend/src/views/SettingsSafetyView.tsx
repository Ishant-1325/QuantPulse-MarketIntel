import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Lock, Moon, Shield, Sun } from 'lucide-react';
import { api } from '../api';
import type { SystemStatusResponse } from '../types';

interface Props {
  isDark: boolean;
  onToggleTheme: () => void;
  onOpenAuth: () => void;
}

export function SettingsSafetyView({ isDark, onToggleTheme, onOpenAuth }: Props) {
  const [status, setStatus] = useState<SystemStatusResponse | null>(null);

  useEffect(() => {
    api.getSystemStatus().then(setStatus).catch(() => {});
  }, []);

  return (
    <div className="flex flex-col gap-5 animate-fade-in">
      <section className="qp-card-static p-5">
        <h1 className="text-lg font-bold flex items-center gap-2">
          <Shield className="w-5 h-5" style={{ color: 'var(--accent)' }} />
          Settings, Security Status &amp; Legal Disclosures
        </h1>
        <p className="text-xs mt-0.5" style={{ color: 'var(--ink-muted)' }}>
          Preferences, live backend safety posture, data source attribution, privacy policy, and model limitations
        </p>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Preferences */}
        <section className="qp-card p-5 flex flex-col gap-4">
          <h2 className="text-sm font-bold">Workspace Preferences</h2>
          <div className="flex items-center justify-between p-3.5 rounded-lg border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
            <div>
              <div className="text-sm font-medium">Appearance Theme</div>
              <div className="text-xs" style={{ color: 'var(--ink-muted)' }}>
                Currently using {isDark ? 'Dark Mode (#080C14 obsidian)' : 'Light Mode'}
              </div>
            </div>
            <button
              type="button"
              onClick={onToggleTheme}
              className="px-3.5 py-2 rounded-lg border text-xs font-semibold flex items-center gap-2 cursor-pointer"
              style={{ borderColor: 'var(--border-strong)', background: 'var(--bg-elevated)' }}
            >
              {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
              Switch to {isDark ? 'Light' : 'Dark'}
            </button>
          </div>

          <div className="flex items-center justify-between p-3.5 rounded-lg border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
            <div>
              <div className="text-sm font-medium">Account, JWT Session &amp; API Keys</div>
              <div className="text-xs" style={{ color: 'var(--ink-muted)' }}>
                PBKDF2-HMAC-SHA256 password hashing · SHA-256 hashed API keys
              </div>
            </div>
            <button
              type="button"
              onClick={onOpenAuth}
              className="px-3.5 py-2 rounded-lg text-xs font-semibold cursor-pointer"
              style={{ background: 'var(--accent)', color: '#ffffff' }}
            >
              Manage
            </button>
          </div>
        </section>

        {/* Live Backend Security & Operational Status */}
        <section className="qp-card p-5 flex flex-col gap-3">
          <h2 className="text-sm font-bold flex items-center gap-2">
            <Lock className="w-4 h-4" style={{ color: 'var(--bull)' }} />
            Backend Safety &amp; Runtime Status
          </h2>
          {status ? (
            <div className="grid grid-cols-2 gap-2.5 text-xs">
              {[
                { k: 'API Version', v: `v${status.version}` },
                { k: 'Debug Mode', v: status.debug_mode ? 'ON (Dev)' : 'OFF (Safe)' },
                { k: 'Database', v: status.database_mode },
                { k: 'Cached Predictions', v: `${status.cached_predictions} (TTL ${status.cache_ttl_hours}h)` },
                { k: 'Analyze Rate Limit', v: `${status.rate_limit_analyze_per_min} req/min/IP` },
                { k: 'Stock Catalog', v: `${status.catalog_count} symbols` },
                { k: 'AI Summary Engine', v: status.gemini_enabled ? 'Gemini (Grounded)' : 'Deterministic Local' },
                { k: 'Paid Subscriptions', v: status.paid_plans_active ? 'Active' : 'Disabled (Safe Beta)' },
              ].map((m) => (
                <div key={m.k} className="rounded-lg p-2.5 border" style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)' }}>
                  <div className="text-[10px]" style={{ color: 'var(--ink-muted)' }}>{m.k}</div>
                  <div className="font-semibold mt-0.5 truncate">{m.v}</div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-xs" style={{ color: 'var(--ink-muted)' }}>Loading backend status…</div>
          )}
        </section>
      </div>

      {/* Product Triage & Scope Transparency */}
      <section className="qp-card p-5 grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
        <div>
          <h2 className="text-sm font-bold mb-2 flex items-center gap-1.5" style={{ color: 'var(--bull)' }}>
            <CheckCircle2 className="w-4 h-4" /> Security &amp; Reliability Protections Enabled
          </h2>
          <ul className="flex flex-col gap-1.5 list-disc pl-4" style={{ color: 'var(--ink-secondary)' }}>
            <li>Strict stock-symbol regex validation preventing malformed inputs</li>
            <li>Per-IP rate limiting on expensive ML analysis, compare &amp; auth endpoints</li>
            <li>Security HTTP headers (<code>nosniff</code>, <code>DENY</code> framing, strict referrer policy)</li>
            <li>Environment-controlled CORS origins and safe <code>DEBUG=false</code> error handling</li>
            <li>Pre-computed prediction cache so repeat lookups do not retrain models</li>
            <li>Salted PBKDF2 password hashing and expiring HS256 JWT tokens</li>
            <li>No fabricated numbers — optional Gemini summary enforces numeric anti-hallucination validation</li>
          </ul>
        </div>

        <div>
          <h2 className="text-sm font-bold mb-2 flex items-center gap-1.5" style={{ color: 'var(--warn)' }}>
            <AlertTriangle className="w-4 h-4" /> Intentionally Deferred Before Commercial Launch
          </h2>
          <ul className="flex flex-col gap-1.5 list-disc pl-4" style={{ color: 'var(--ink-secondary)' }}>
            <li><strong>Paid Subscriptions / Checkout:</strong> Disabled intentionally until commercial licensed market data replaces <code>yfinance</code>.</li>
            <li><strong>AI Financial Chatbot:</strong> Deferred to avoid hallucinated investment advice and regulatory exposure.</li>
            <li><strong>Google Sign-In &amp; Email Alerts:</strong> Require production OAuth Client ID and SMTP credentials.</li>
            <li><strong>FII/DII Flows &amp; Quarterly Filings:</strong> Require licensed point-in-time institutional feeds (not reliably exposed by free APIs without look-ahead bias).</li>
          </ul>
        </div>
      </section>

      {/* Risk Disclosure, Data Attribution, Privacy & Terms */}
      <section className="qp-card-static p-5 flex flex-col gap-4 text-xs leading-relaxed" style={{ color: 'var(--ink-secondary)' }}>
        <div>
          <h2 className="text-sm font-bold mb-1" style={{ color: 'var(--ink-primary)' }}>Risk Disclosure &amp; Non-Advisory Notice</h2>
          <p>
            QuantPulse is an educational and quantitative research platform. Nothing displayed on this site — including probabilities, risk scores, AI summaries, news sentiment, or simulated backtests — constitutes financial, investment, tax, or trading advice, nor a recommendation to buy or sell any security. Historical performance does not guarantee future results.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-3 border-t" style={{ borderColor: 'var(--border-subtle)' }}>
          <div>
            <h3 className="font-bold mb-1" style={{ color: 'var(--ink-primary)' }}>Data Source Attribution</h3>
            <p>
              Historical and delayed market data is retrieved via Yahoo Finance (<code>yfinance</code>), intended strictly for personal and educational research. Macro proxies include <code>^NSEI</code>, <code>^BSESN</code>, <code>^INDIAVIX</code>, <code>^GSPC</code>, <code>^VIX</code>, <code>INR=X</code>, <code>CL=F</code>, and <code>^TNX</code>.
            </p>
          </div>
          <div>
            <h3 className="font-bold mb-1" style={{ color: 'var(--ink-primary)' }}>Model Limitations</h3>
            <p>
              Daily equity direction has low signal-to-noise ratio (~0.49–0.53 ROC-AUC in leak-free testing). Forecasts reflect statistical tendencies from historical price, volatility, and macro features — they cannot foresee unexpected earnings shocks, regulatory events, or sudden macro crises.
            </p>
          </div>
          <div>
            <h3 className="font-bold mb-1" style={{ color: 'var(--ink-primary)' }}>Privacy &amp; Terms (Beta)</h3>
            <p>
              Guest Demo runs store watchlists, simulated paper trades, and analysis history locally in the app database (never sold or shared). Account passwords are never stored in plain text. Use this software as-is at your own discretion.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
