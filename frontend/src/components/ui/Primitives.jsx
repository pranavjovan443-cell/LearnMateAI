import React from 'react';
import { AlertCircle } from 'lucide-react';

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 16, flexWrap: 'wrap', marginBottom: 20 }}>
      <div style={{ minWidth: 0 }}>
        <h1 style={{ fontSize: 20, fontWeight: 600, letterSpacing: '-0.02em', color: 'var(--text-primary)', lineHeight: 1.3 }}>
          {title}
        </h1>
        {subtitle && (
          <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginTop: 3 }}>
            {subtitle}
          </p>
        )}
      </div>
      {actions && <div className="row" style={{ flexWrap: 'wrap' }}>{actions}</div>}
    </div>
  );
}

export function Panel({ title, meta, actions, children, padded = false, style }) {
  return (
    <section className="panel" style={style}>
      {(title || actions) && (
        <div className="panel-header">
          <div className="row" style={{ minWidth: 0 }}>
            {title && <h2 className="panel-title">{title}</h2>}
            {meta && <span style={{ fontSize: 12, color: 'var(--text-tertiary)' }}>{meta}</span>}
          </div>
          {actions && <div className="row">{actions}</div>}
        </div>
      )}
      <div className={padded ? 'panel-pad' : undefined}>{children}</div>
    </section>
  );
}

export function Badge({ variant = 'default', children, style }) {
  const cls = variant === 'default' ? 'badge' : `badge badge-${variant}`;
  return <span className={cls} style={style}>{children}</span>;
}

export function ProgressBar({ value = 0, tone = 'accent', height = 4 }) {
  const clamped = Math.max(0, Math.min(100, Number(value) || 0));
  const bg = tone === 'success' ? 'var(--success)' : tone === 'warning' ? 'var(--warning)' : tone === 'error' ? 'var(--error)' : 'var(--accent)';
  return (
    <div className="progress-track" style={{ height }}>
      <div className="progress-fill" style={{ width: `${clamped}%`, background: bg }} />
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div style={{ padding: '32px 20px', textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8 }}>
      {Icon && <Icon size={20} style={{ color: 'var(--text-tertiary)' }} />}
      <div style={{ fontSize: 13.5, fontWeight: 500, color: 'var(--text-primary)' }}>{title}</div>
      {description && <p style={{ fontSize: 12.5, color: 'var(--text-secondary)', maxWidth: 420 }}>{description}</p>}
      {action && <div style={{ marginTop: 6 }}>{action}</div>}
    </div>
  );
}

export function ErrorBanner({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="banner banner-error" style={{ marginBottom: 16 }}>
      <span className="row" style={{ gap: 8 }}>
        <AlertCircle size={15} style={{ flexShrink: 0 }} />
        <span>{message}</span>
      </span>
      {onRetry && <button type="button" className="btn btn-secondary btn-sm" onClick={onRetry}>Retry</button>}
    </div>
  );
}

export function SkeletonRows({ rows = 4, height = 16 }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10, padding: 16 }}>
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="skeleton" style={{ height, width: `${92 - (i % 3) * 14}%` }} />
      ))}
    </div>
  );
}

export function Tabs({ items, value, onChange }) {
  return (
    <div className="tabs-bar" role="tablist">
      {items.map((item) => (
        <button
          key={item.id}
          type="button"
          role="tab"
          aria-selected={value === item.id}
          className={`tab-btn ${value === item.id ? 'active' : ''}`}
          onClick={() => onChange(item.id)}
        >
          {item.icon && <item.icon size={14} />}
          <span>{item.label}</span>
          {item.count !== undefined && (
            <span style={{ fontSize: 11, color: 'var(--text-tertiary)' }}>{item.count}</span>
          )}
        </button>
      ))}
    </div>
  );
}

export function StatCell({ label, value, hint, tone }) {
  const valColor = tone === 'success' ? 'var(--success)' : tone === 'warning' ? 'var(--warning)' : tone === 'error' ? 'var(--error)' : 'var(--text-primary)';
  return (
    <div style={{ padding: '14px 16px' }}>
      <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginBottom: 6 }}>{label}</div>
      <div className="tabular" style={{ fontSize: 22, fontWeight: 600, letterSpacing: '-0.02em', color: valColor, lineHeight: 1.2 }}>
        {value}
      </div>
      {hint && <div style={{ fontSize: 11.5, color: 'var(--text-tertiary)', marginTop: 4 }}>{hint}</div>}
    </div>
  );
}
