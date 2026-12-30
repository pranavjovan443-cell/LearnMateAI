import React, { useState } from 'react';
import { Check, Copy } from 'lucide-react';

const KEYWORDS = new Set([
  'def', 'return', 'if', 'elif', 'else', 'for', 'while', 'in', 'not', 'and', 'or', 'import', 'from',
  'class', 'try', 'except', 'finally', 'with', 'as', 'pass', 'break', 'continue', 'lambda', 'True',
  'False', 'None', 'const', 'let', 'var', 'function', 'async', 'await', 'new', 'this', 'true', 'false',
  'null', 'undefined', 'public', 'private', 'static', 'void', 'int', 'long', 'double', 'float', 'char',
  'bool', 'boolean', 'String', 'auto', 'using', 'namespace', 'include', 'struct', 'sizeof', 'cout', 'endl',
  'SELECT', 'FROM', 'WHERE', 'ORDER', 'BY', 'GROUP', 'HAVING', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'ON',
  'AS', 'LIMIT', 'DESC', 'ASC', 'INSERT', 'INTO', 'VALUES', 'CREATE', 'TABLE', 'UPDATE', 'DELETE', 'AND', 'OR',
]);

function tokenizeLine(line) {
  const tokens = [];
  let i = 0;
  while (i < line.length) {
    // Comments (# or // or --)
    if (line[i] === '#' || line.slice(i, i + 2) === '//' || line.slice(i, i + 2) === '--') {
      tokens.push({ t: 'com', v: line.slice(i) });
      break;
    }
    // Strings
    if (line[i] === '"' || line[i] === "'" || line[i] === '`') {
      const q = line[i];
      let j = i + 1;
      while (j < line.length && line[j] !== q) {
        if (line[j] === '\\') j += 1;
        j += 1;
      }
      tokens.push({ t: 'str', v: line.slice(i, j + 1) });
      i = j + 1;
      continue;
    }
    // Numbers
    if (/\d/.test(line[i]) && (i === 0 || !/[A-Za-z_]/.test(line[i - 1]))) {
      let j = i;
      while (j < line.length && /[\d.]/.test(line[j])) j += 1;
      tokens.push({ t: 'num', v: line.slice(i, j) });
      i = j;
      continue;
    }
    // Identifiers / Keywords
    if (/[A-Za-z_]/.test(line[i])) {
      let j = i;
      while (j < line.length && /[A-Za-z0-9_]/.test(line[j])) j += 1;
      const word = line.slice(i, j);
      if (KEYWORDS.has(word) || KEYWORDS.has(word.toUpperCase()) && word.length >= 2 && word === word.toUpperCase()) {
        tokens.push({ t: 'kw', v: word });
      } else if (line[j] === '(') {
        tokens.push({ t: 'fn', v: word });
      } else {
        tokens.push({ t: 'plain', v: word });
      }
      i = j;
      continue;
    }
    tokens.push({ t: 'plain', v: line[i] });
    i += 1;
  }
  return tokens;
}

const COLOR_MAP = {
  kw: 'var(--code-kw)',
  str: 'var(--code-str)',
  num: 'var(--code-num)',
  com: 'var(--code-com)',
  fn: 'var(--code-fn)',
  plain: '#E5E7EB',
};

export function HighlightedCode({ code }) {
  const lines = String(code || '').split('\n');
  return (
    <>
      {lines.map((line, idx) => (
        <div key={idx} style={{ minHeight: '1.55em' }}>
          {tokenizeLine(line).map((tok, j) => (
            <span key={j} style={{ color: COLOR_MAP[tok.t] }}>{tok.v}</span>
          ))}
        </div>
      ))}
    </>
  );
}

export function CodeBlock({ code, language = '', maxHeight }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div style={{ border: '1px solid var(--border)', borderRadius: 'var(--r-md)', overflow: 'hidden', background: 'var(--code-bg)', margin: '8px 0' }}>
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '5px 10px', borderBottom: '1px solid rgba(255,255,255,0.06)',
        background: 'rgba(255,255,255,0.02)', fontSize: 11, color: '#969BA5',
      }}>
        <span className="mono">{language || 'code'}</span>
        <button
          type="button"
          onClick={handleCopy}
          style={{
            display: 'inline-flex', alignItems: 'center', gap: 5,
            background: 'none', border: 'none', color: '#969BA5',
            cursor: 'pointer', fontSize: 11, padding: '2px 4px',
          }}
        >
          {copied ? <><Check size={12} style={{ color: 'var(--success)' }} /> Copied</> : <><Copy size={12} /> Copy</>}
        </button>
      </div>
      <pre className="mono" style={{
        margin: 0, padding: '12px 14px', fontSize: 12.5, lineHeight: 1.55,
        overflowX: 'auto', maxHeight: maxHeight || 'none',
      }}>
        <HighlightedCode code={code} />
      </pre>
    </div>
  );
}
