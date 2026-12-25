import React, { useEffect, useState } from 'react';
import { ExternalLink, Loader2, Newspaper, Search } from 'lucide-react';
import { api } from '../api';

interface Props {
  onOpenTicker: (ticker: string) => void;
}

export function NewsView({ onOpenTicker }: Props) {
  const [filterTicker, setFilterTicker] = useState('');
  const [sentimentFilter, setSentimentFilter] = useState<'ALL' | 'Bullish' | 'Bearish' | 'Neutral'>('ALL');
  const [data, setData] = useState<Awaited<ReturnType<typeof api.getNews>> | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async (sym?: string) => {
    setLoading(true);
    try {
      const res = await api.getNews(sym?.trim() ? sym.trim().toUpperCase() : undefined);
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const articles = (data?.articles ?? []).filter((a) => sentimentFilter === 'ALL' || a.label === sentimentFilter);

  return (
    <div className="flex flex-col gap-5 animate-fade-in">
      <section className="qp-card-static p-5 flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-bold flex items-center gap-2">
              <Newspaper className="w-5 h-5" style={{ color: 'var(--accent)' }} />
              Market News Sentiment
            </h1>
            <p className="text-xs mt-0.5" style={{ color: 'var(--ink-muted)' }}>
              {data?.live_only_note ?? 'Live headline polarity scoring for context only; excluded from historical backtests to prevent look-ahead bias.'}
            </p>
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              load(filterTicker);
            }}
            className="flex gap-2"
          >
            <div className="relative">
              <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2" style={{ color: 'var(--ink-muted)' }} />
              <input
                value={filterTicker}
                onChange={(e) => setFilterTicker(e.target.value)}
                placeholder="Filter ticker (e.g. NVDA)"
                className="rounded-lg pl-8 pr-3 py-1.5 border text-xs outline-none w-48"
                style={{ background: 'var(--bg-canvas)', borderColor: 'var(--border-subtle)', color: 'var(--ink-primary)' }}
              />
            </div>
            <button type="submit" className="px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer" style={{ background: 'var(--accent)', color: '#ffffff' }}>
              Fetch
            </button>
          </form>
        </div>

        {data && (
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <span className="qp-pill" style={{ background: 'var(--bg-elevated)' }}>
              Aggregate: <strong>{data.sentiment_label}</strong> ({data.aggregate_score >= 0 ? '+' : ''}{data.aggregate_score.toFixed(2)})
            </span>
            {(['ALL', 'Bullish', 'Neutral', 'Bearish'] as const).map((lbl) => (
              <button
                key={lbl}
                type="button"
                onClick={() => setSentimentFilter(lbl)}
                className="px-3 py-1 rounded-md border font-medium cursor-pointer"
                style={{
                  background: sentimentFilter === lbl ? 'color-mix(in srgb, var(--accent) 16%, transparent)' : 'var(--bg-canvas)',
                  borderColor: sentimentFilter === lbl ? 'var(--accent)' : 'var(--border-subtle)',
                  color: sentimentFilter === lbl ? 'var(--accent)' : 'var(--ink-secondary)',
                }}
              >
                {lbl}
                {lbl === 'Bullish' ? ` (${data.bullish_count})` : lbl === 'Bearish' ? ` (${data.bearish_count})` : lbl === 'Neutral' ? ` (${data.neutral_count})` : ` (${data.article_count})`}
              </button>
            ))}
          </div>
        )}
      </section>

      {loading ? (
        <div className="qp-card-static p-12 flex items-center justify-center gap-2 text-sm" style={{ color: 'var(--ink-muted)' }}>
          <Loader2 className="w-4 h-4 animate-spin" /> Loading live market headlines…
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {articles.length === 0 ? (
            <div className="qp-card-static p-10 text-center text-xs md:col-span-2" style={{ color: 'var(--ink-muted)' }}>
              No headlines matched this filter.
            </div>
          ) : (
            articles.map((art, i) => {
              const color = art.label === 'Bullish' ? 'var(--bull)' : art.label === 'Bearish' ? 'var(--bear)' : 'var(--ink-secondary)';
              return (
                <article key={i} className="qp-card p-4 flex flex-col justify-between gap-3">
                  <div className="flex items-start justify-between gap-3">
                    <a href={art.link || '#'} target="_blank" rel="noreferrer" className="text-sm font-semibold leading-snug hover:underline">
                      {art.title}
                    </a>
                    <span className="qp-pill shrink-0 text-[11px] tabular-nums" style={{ color, background: `color-mix(in srgb, ${color} 14%, transparent)` }}>
                      {art.label} {art.score >= 0 ? '+' : ''}{art.score.toFixed(2)}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-xs" style={{ color: 'var(--ink-muted)' }}>
                    <div className="flex items-center gap-2">
                      {art.ticker && (
                        <button
                          type="button"
                          onClick={() => onOpenTicker(art.ticker!)}
                          className="font-semibold cursor-pointer"
                          style={{ color: 'var(--accent)' }}
                        >
                          {art.ticker}
                        </button>
                      )}
                      <span>{art.publisher}</span>
                      {art.published && <span>· {art.published}</span>}
                    </div>
                    {art.link && (
                      <a href={art.link} target="_blank" rel="noreferrer" aria-label="Read article">
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    )}
                  </div>
                </article>
              );
            })
          )}
        </div>
      )}
    </div>
  );
}
