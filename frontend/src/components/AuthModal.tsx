import React, { useEffect, useRef, useState } from 'react';
import { Check, Copy, KeyRound, LogOut, ShieldCheck, X } from 'lucide-react';
import { api } from '../api';
import type { UserSession } from '../types';

interface Props {
  open: boolean;
  onClose: () => void;
  session: UserSession | null;
  onSessionChange: (session: UserSession | null) => void;
}

export function AuthModal({ open, onClose, session, onSessionChange }: Props) {
  const dlgRef = useRef<HTMLDialogElement | null>(null);
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('demo@quantpulse.io');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('QuantPulse2026!');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const [keys, setKeys] = useState<Array<{ id: number; name: string; key_prefix: string; created_at: string }>>([]);
  const [newKeyName, setNewKeyName] = useState('Algorithmic Trading Bot');
  const [createdKey, setCreatedKey] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const dlg = dlgRef.current;
    if (!dlg) return;
    if (open && !dlg.open) {
      setError('');
      setCreatedKey(null);
      dlg.showModal();
      api.getApiKeys().then((r) => setKeys(r.keys)).catch(() => {});
    } else if (!open && dlg.open) {
      dlg.close();
    }
  }, [open]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res =
        mode === 'login' ? await api.login(email, password) : await api.register(email, fullName, password);
      localStorage.setItem('qp_session', JSON.stringify(res));
      onSessionChange(res);
      const kr = await api.getApiKeys();
      setKeys(kr.keys);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateKey = async () => {
    try {
      const res = await api.createApiKey(newKeyName);
      setCreatedKey(res.api_key);
      const kr = await api.getApiKeys();
      setKeys(kr.keys);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create API key');
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('qp_session');
    onSessionChange(null);
  };

  return (
    <dialog
      ref={dlgRef}
      className="qp-dialog"
      aria-labelledby="auth-modal-title"
      onClose={onClose}
      {...({ closedby: 'any' } as Record<string, string>)}
    >
      <div className="flex items-center justify-between px-5 py-4 border-b" style={{ borderColor: 'var(--border-subtle)' }}>
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-5 h-5" style={{ color: 'var(--accent)' }} />
          <h1 id="auth-modal-title" className="text-base font-bold">
            {session ? 'Account & Programmatic API Keys' : 'QuantPulse Account Access'}
          </h1>
        </div>
        <button type="button" onClick={onClose} aria-label="Close modal" className="p-1 cursor-pointer" style={{ color: 'var(--ink-muted)' }}>
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="p-5 flex flex-col gap-4">
        {session ? (
          <>
            <div className="rounded-xl p-4 border flex items-center justify-between" style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-subtle)' }}>
              <div>
                <div className="font-semibold text-sm">{session.full_name}</div>
                <div className="text-xs" style={{ color: 'var(--ink-secondary)' }}>
                  {session.email}
                </div>
                <span className="qp-pill mt-2" style={{ background: 'color-mix(in srgb, var(--bull) 15%, transparent)', color: 'var(--bull)' }}>
                  Plan: {session.plan.toUpperCase()}
                </span>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border cursor-pointer"
                style={{ borderColor: 'var(--border-strong)', color: 'var(--ink-secondary)' }}
              >
                <LogOut className="w-3.5 h-3.5" /> Sign Out
              </button>
            </div>

            <div>
              <div className="text-xs font-semibold uppercase tracking-wider mb-2 flex items-center gap-1.5" style={{ color: 'var(--ink-muted)' }}>
                <KeyRound className="w-3.5 h-3.5" /> REST API Keys (Desk Tier)
              </div>
              <div className="flex gap-2 mb-3">
                <input
                  value={newKeyName}
                  onChange={(e) => setNewKeyName(e.target.value)}
                  placeholder="Key label..."
                  className="flex-1 rounded-lg px-3 py-2 text-xs border outline-none"
                  style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
                />
                <button
                  type="button"
                  onClick={handleCreateKey}
                  className="px-3.5 py-2 rounded-lg text-xs font-semibold cursor-pointer"
                  style={{ background: 'var(--accent)', color: '#07111d' }}
                >
                  Generate Key
                </button>
              </div>

              {createdKey && (
                <div className="rounded-lg p-3 mb-3 border text-xs flex items-center justify-between gap-2" style={{ background: 'color-mix(in srgb, var(--bull) 10%, transparent)', borderColor: 'var(--bull)' }}>
                  <code className="font-mono-num truncate">{createdKey}</code>
                  <button
                    type="button"
                    onClick={() => {
                      navigator.clipboard?.writeText(createdKey);
                      setCopied(true);
                      setTimeout(() => setCopied(false), 1800);
                    }}
                    className="shrink-0 p-1 cursor-pointer"
                  >
                    {copied ? <Check className="w-4 h-4" style={{ color: 'var(--bull)' }} /> : <Copy className="w-4 h-4" />}
                  </button>
                </div>
              )}

              <div className="flex flex-col gap-1.5 max-h-40 overflow-y-auto">
                {keys.length === 0 ? (
                  <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
                    No API keys generated yet.
                  </p>
                ) : (
                  keys.map((k) => (
                    <div
                      key={k.id}
                      className="flex items-center justify-between px-3 py-2 rounded-lg border text-xs"
                      style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-canvas)' }}
                    >
                      <span className="font-medium">{k.name}</span>
                      <span className="font-mono-num" style={{ color: 'var(--ink-muted)' }}>
                        {k.key_prefix}••••••
                      </span>
                    </div>
                  ))
                )}
              </div>
            </div>
          </>
        ) : (
          <form onSubmit={handleSubmit} className="flex flex-col gap-3">
            <div className="flex gap-1 p-1 rounded-xl" style={{ background: 'var(--bg-elevated)' }}>
              {(['login', 'register'] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setMode(m)}
                  className="flex-1 py-1.5 rounded-lg text-xs font-semibold cursor-pointer"
                  style={{
                    background: mode === m ? 'var(--bg-surface)' : 'transparent',
                    color: mode === m ? 'var(--ink-primary)' : 'var(--ink-muted)',
                  }}
                >
                  {m === 'login' ? 'Sign In' : 'Create Account'}
                </button>
              ))}
            </div>

            {mode === 'register' && (
              <label className="flex flex-col gap-1 text-xs">
                <span style={{ color: 'var(--ink-secondary)' }}>Full Name</span>
                <input
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="rounded-lg px-3 py-2 border outline-none text-sm"
                  style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
                />
              </label>
            )}

            <label className="flex flex-col gap-1 text-xs">
              <span style={{ color: 'var(--ink-secondary)' }}>Email</span>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="rounded-lg px-3 py-2 border outline-none text-sm"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              />
            </label>

            <label className="flex flex-col gap-1 text-xs">
              <span style={{ color: 'var(--ink-secondary)' }}>Password</span>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="rounded-lg px-3 py-2 border outline-none text-sm"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              />
            </label>

            {error && (
              <div className="text-xs px-3 py-2 rounded-lg" style={{ background: 'color-mix(in srgb, var(--bear) 14%, transparent)', color: 'var(--bear)' }}>
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="mt-1 py-2.5 rounded-xl text-sm font-semibold cursor-pointer disabled:opacity-60"
              style={{ background: 'var(--accent)', color: '#07111d' }}
            >
              {loading ? 'Authenticating…' : mode === 'login' ? 'Sign In (Demo Pre-Filled)' : 'Create Free Account'}
            </button>

            <p className="text-[11px] text-center" style={{ color: 'var(--ink-muted)' }}>
              All analysis runs work immediately in Guest Demo mode without signing in.
            </p>
          </form>
        )}
      </div>
    </dialog>
  );
}
