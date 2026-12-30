import React, { useState } from 'react';

export function BarChart({ data = [], xKey = 'label', yKey = 'value', unit = '', height = 180, color = 'var(--accent)' }) {
  const [hoverIdx, setHoverIdx] = useState(null);
  if (!data.length) {
    return <div style={{ height, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, color: 'var(--text-tertiary)' }}>No data yet</div>;
  }

  const maxVal = Math.max(1, ...data.map((d) => Number(d[yKey]) || 0));
  const yTicks = [0, Math.round(maxVal / 2), Math.round(maxVal)];
  const padL = 34;
  const padR = 12;
  const padT = 14;
  const padB = 26;
  const W = 560;
  const H = height;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const slot = innerW / data.length;
  const barW = Math.min(34, slot * 0.56);

  return (
    <div style={{ position: 'relative', width: '100%' }}>
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height, display: 'block' }}>
        {yTicks.map((t) => {
          const y = padT + innerH - (t / maxVal) * innerH;
          return (
            <g key={t}>
              <line x1={padL} y1={y} x2={W - padR} y2={y} stroke="var(--border)" strokeWidth="1" strokeDasharray={t === 0 ? undefined : '2 3'} />
              <text x={padL - 8} y={y + 4} textAnchor="end" fontSize="10" fill="var(--text-tertiary)">{t}</text>
            </g>
          );
        })}
        {data.map((d, i) => {
          const val = Number(d[yKey]) || 0;
          const bh = val > 0 ? Math.max(2, (val / maxVal) * innerH) : 1;
          const x = padL + i * slot + (slot - barW) / 2;
          const y = padT + innerH - bh;
          const active = hoverIdx === i;
          return (
            <g
              key={i}
              onMouseEnter={() => setHoverIdx(i)}
              onMouseLeave={() => setHoverIdx(null)}
              style={{ cursor: 'default' }}
            >
              <rect x={padL + i * slot} y={padT} width={slot} height={innerH} fill="transparent" />
              <rect
                x={x}
                y={y}
                width={barW}
                height={bh}
                rx="2"
                fill={val > 0 ? color : 'var(--border)'}
                opacity={hoverIdx === null || active ? 1 : 0.45}
              />
              <text x={x + barW / 2} y={H - 8} textAnchor="middle" fontSize="10.5" fill={active ? 'var(--text-primary)' : 'var(--text-tertiary)'}>
                {d[xKey]}
              </text>
            </g>
          );
        })}
      </svg>
      {hoverIdx !== null && data[hoverIdx] && (
        <div style={{
          position: 'absolute', top: 4, right: 8,
          background: 'var(--bg-surface)', border: '1px solid var(--border-strong)',
          borderRadius: 'var(--r-sm)', padding: '3px 8px', fontSize: 11, color: 'var(--text-primary)',
        }} className="tabular">
          {data[hoverIdx][xKey]}: <strong>{data[hoverIdx][yKey]}{unit}</strong>
        </div>
      )}
    </div>
  );
}

export function LineChart({ data = [], xKey = 'label', yKey = 'value', maxY, unit = '%', height = 180, color = 'var(--accent)' }) {
  const [hoverIdx, setHoverIdx] = useState(null);
  if (!data.length) {
    return <div style={{ height, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, color: 'var(--text-tertiary)' }}>No data yet</div>;
  }

  const ceiling = maxY ?? Math.max(1, ...data.map((d) => Number(d[yKey]) || 0));
  const ticks = [0, Math.round(ceiling / 2), Math.round(ceiling)];
  const padL = 36;
  const padR = 14;
  const padT = 14;
  const padB = 26;
  const W = 560;
  const H = height;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;

  const pts = data.map((d, i) => {
    const val = Number(d[yKey]) || 0;
    const x = data.length === 1 ? padL + innerW / 2 : padL + (i / (data.length - 1)) * innerW;
    const y = padT + innerH - (val / ceiling) * innerH;
    return { x, y, val, label: d[xKey] };
  });

  const linePath = pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ');

  return (
    <div style={{ position: 'relative', width: '100%' }}>
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height, display: 'block' }}>
        {ticks.map((t) => {
          const y = padT + innerH - (t / ceiling) * innerH;
          return (
            <g key={t}>
              <line x1={padL} y1={y} x2={W - padR} y2={y} stroke="var(--border)" strokeWidth="1" strokeDasharray={t === 0 ? undefined : '2 3'} />
              <text x={padL - 8} y={y + 4} textAnchor="end" fontSize="10" fill="var(--text-tertiary)">{t}</text>
            </g>
          );
        })}
        {pts.length > 1 && <path d={linePath} fill="none" stroke={color} strokeWidth="2" />}
        {pts.map((p, i) => (
          <g key={i} onMouseEnter={() => setHoverIdx(i)} onMouseLeave={() => setHoverIdx(null)}>
            <circle cx={p.x} cy={p.y} r="10" fill="transparent" />
            <circle cx={p.x} cy={p.y} r={hoverIdx === i ? 4.5 : 3} fill="var(--bg-secondary)" stroke={color} strokeWidth="2" />
            {(data.length <= 8 || i % Math.ceil(data.length / 7) === 0 || i === data.length - 1) && (
              <text x={p.x} y={H - 8} textAnchor="middle" fontSize="10" fill={hoverIdx === i ? 'var(--text-primary)' : 'var(--text-tertiary)'}>
                {p.label}
              </text>
            )}
          </g>
        ))}
      </svg>
      {hoverIdx !== null && pts[hoverIdx] && (
        <div style={{
          position: 'absolute', top: 4, right: 8,
          background: 'var(--bg-surface)', border: '1px solid var(--border-strong)',
          borderRadius: 'var(--r-sm)', padding: '3px 8px', fontSize: 11, color: 'var(--text-primary)',
        }} className="tabular">
          {pts[hoverIdx].label}: <strong>{pts[hoverIdx].val}{unit}</strong>
        </div>
      )}
    </div>
  );
}
