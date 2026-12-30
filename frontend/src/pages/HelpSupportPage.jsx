import React from 'react';
import { Keyboard, ShieldCheck, ExternalLink } from 'lucide-react';
import { API_ORIGIN } from '../services/api';
import { PageHeader, Panel } from '../components/ui/Primitives';

const SHORTCUTS = [
  ['Ctrl / Cmd + K', 'Open global search across documents, chats, assessments, and flashcards'],
  ['Esc', 'Close modals, notification popovers, and mobile navigation'],
  ['Ctrl / Cmd + Enter', 'Run code inside the Coding Lab editor'],
  ['Tab', 'Insert 4-space indentation inside the Coding Lab editor'],
];

export function HelpSupportPage({ onNavigate }) {
  return (
    <div>
      <PageHeader
        title="Help & Support"
        subtitle="Keyboard shortcuts, system transparency notes, and API documentation."
      />

      <div className="stack" style={{ gap: 20 }}>
        <Panel title="Keyboard shortcuts">
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th style={{ width: 200 }}>Shortcut</th><th>Action</th></tr></thead>
              <tbody>
                {SHORTCUTS.map(([key, desc]) => (
                  <tr key={key}>
                    <td><kbd className="mono" style={{ fontSize: 12, padding: '2px 7px', background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 'var(--r-sm)', color: 'var(--text-primary)' }}>{key}</kbd></td>
                    <td>{desc}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <div className="grid-2">
          <Panel title="AI Engine & Privacy Notes" padded>
            <div className="stack" style={{ gap: 10, fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.55 }}>
              <div className="row" style={{ gap: 8, color: 'var(--text-primary)', fontWeight: 500 }}>
                <ShieldCheck size={15} style={{ color: 'var(--success)' }} /> Honest local engine disclosure
              </div>
              <p>
                When no external API key (<code>OPENAI_API_KEY</code> or <code>GEMINI_API_KEY</code>) is configured in <code>backend/.env</code>,
                LearnMate AI operates in transparent <strong>local_engine</strong> mode using dense vector retrieval
                and structured curriculum logic without fabricating citations.
              </p>
              <p>
                Code execution in local mode runs in isolated temporary subprocesses with stripped environment variables
                and timeouts. Use <code>SANDBOX_MODE=judge0</code> for multi-tenant public deployments.
              </p>
            </div>
          </Panel>

          <Panel title="Developer & API Links" padded>
            <div className="stack" style={{ gap: 8 }}>
              <a href={`${API_ORIGIN || window.location.origin}/docs`} target="_blank" rel="noreferrer" className="btn btn-secondary" style={{ justifyContent: 'space-between' }}>
                <span>FastAPI Swagger Documentation</span>
                <ExternalLink size={13} />
              </a>
              <a href={`${API_ORIGIN || window.location.origin}/health`} target="_blank" rel="noreferrer" className="btn btn-secondary" style={{ justifyContent: 'space-between' }}>
                <span>Backend Health Endpoint</span>
                <ExternalLink size={13} />
              </a>
              <button type="button" className="btn btn-secondary" style={{ justifyContent: 'space-between' }} onClick={() => onNavigate('settings')}>
                <span>Manage Active Sessions & Memories</span>
                <Keyboard size={13} />
              </button>
            </div>
          </Panel>
        </div>
      </div>
    </div>
  );
}
