import React from 'react';
import { CodeBlock } from './ui/CodeBlock';

export function MarkdownLite({ text }) {
  if (!text) return null;
  const raw = String(text);

  // Split out fenced code blocks first
  const segments = raw.split(/```([a-zA-Z0-9_+-]*)\n([\s\S]*?)```/g);
  const blocks = [];
  for (let i = 0; i < segments.length; i += 3) {
    if (segments[i]) blocks.push({ type: 'text', value: segments[i] });
    if (i + 2 < segments.length) blocks.push({ type: 'code', lang: segments[i + 1], value: segments[i + 2].replace(/\n$/, '') });
  }

  const renderInline = (line) => {
    const parts = line.split(/(\[[^\]]+\]\(https?:\/\/[^)]+\)|\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g);
    return parts.map((part, i) => {
      const linkMatch = part.match(/^\[([^\]]+)\]\((https?:\/\/[^)]+)\)$/);
      if (linkMatch) {
        return (
          <a key={i} href={linkMatch[2]} target="_blank" rel="noreferrer" style={{ color: 'var(--accent)' }}>
            {linkMatch[1]}
          </a>
        );
      }
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={i} style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{part.slice(2, -2)}</strong>;
      }
      if (part.startsWith('`') && part.endsWith('`')) {
        return (
          <code
            key={i}
            className="mono"
            style={{
              background: 'var(--bg-surface)',
              border: '1px solid var(--border)',
              color: 'var(--text-primary)',
              padding: '1px 5px',
              borderRadius: 'var(--r-sm)',
              fontSize: '0.88em',
            }}
          >
            {part.slice(1, -1)}
          </code>
        );
      }
      if (part.startsWith('*') && part.endsWith('*') && part.length > 2) {
        return <em key={i} style={{ color: 'var(--text-secondary)' }}>{part.slice(1, -1)}</em>;
      }
      return <React.Fragment key={i}>{part}</React.Fragment>;
    });
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: 13.5, lineHeight: 1.62, color: 'var(--text-secondary)' }}>
      {blocks.map((blk, bIdx) => {
        if (blk.type === 'code') {
          return <CodeBlock key={bIdx} code={blk.value} language={blk.lang} />;
        }
        return blk.value.split('\n').map((rawLine, lIdx) => {
          const line = rawLine.trimEnd();
          const key = `${bIdx}-${lIdx}`;
          if (!line.trim()) return <div key={key} style={{ height: 3 }} />;
          if (line.startsWith('### ')) {
            return <h4 key={key} style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-primary)', marginTop: 6 }}>{renderInline(line.slice(4))}</h4>;
          }
          if (line.startsWith('## ')) {
            return <h3 key={key} style={{ fontSize: 15.5, fontWeight: 600, color: 'var(--text-primary)', marginTop: 8 }}>{renderInline(line.slice(3))}</h3>;
          }
          if (line.startsWith('> ')) {
            return (
              <div key={key} style={{ borderLeft: '2px solid var(--border-strong)', paddingLeft: 12, color: 'var(--text-secondary)', fontSize: 13 }}>
                {renderInline(line.slice(2))}
              </div>
            );
          }
          if (line.startsWith('- ') || line.startsWith('• ')) {
            return (
              <div key={key} style={{ display: 'flex', gap: 8, paddingLeft: 4 }}>
                <span style={{ color: 'var(--text-tertiary)' }}>–</span>
                <span>{renderInline(line.slice(2))}</span>
              </div>
            );
          }
          if (/^\d+\.\s/.test(line)) {
            const m = line.match(/^(\d+\.)\s(.*)$/);
            return (
              <div key={key} style={{ display: 'flex', gap: 8, paddingLeft: 2 }}>
                <span className="tabular" style={{ color: 'var(--text-tertiary)', minWidth: 16 }}>{m[1]}</span>
                <span>{renderInline(m[2])}</span>
              </div>
            );
          }
          return <p key={key}>{renderInline(line)}</p>;
        });
      })}
    </div>
  );
}
