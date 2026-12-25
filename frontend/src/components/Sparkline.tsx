import React from 'react';

interface Props {
  data: number[];
  width?: number;
  height?: number;
  positive?: boolean;
}

export function Sparkline({ data, width = 88, height = 28, positive }: Props) {
  if (!data || data.length < 2) {
    return <span className="text-xs" style={{ color: 'var(--ink-muted)' }}>—</span>;
  }
  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;
  const stepX = width / (data.length - 1);
  const points = data.map((v, i) => {
    const x = i * stepX;
    const y = height - 3 - ((v - min) / range) * (height - 6);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });
  const isUp = positive ?? data[data.length - 1] >= data[0];
  const color = isUp ? '#10b981' : '#f43f5e';
  const fillPath = `M0,${height} L${points.join(' L')} L${width},${height} Z`;

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} aria-hidden="true" className="shrink-0">
      <path d={fillPath} fill={color} fillOpacity={0.14} />
      <polyline points={points.join(' ')} fill="none" stroke={color} strokeWidth={1.6} strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  );
}
