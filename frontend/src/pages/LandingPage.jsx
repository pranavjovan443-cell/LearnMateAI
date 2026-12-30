import React from 'react';
import { ArrowRight, MessageSquare, TerminalSquare, Library, LineChart, ShieldCheck, Calendar } from 'lucide-react';

const CAPABILITIES = [
  { icon: MessageSquare, title: 'Contextual AI Tutor', desc: 'Five teaching modes (Learn, Practice, Deep Dive, Interview, Revision) backed by conversation history, citations, and long-term learning memory.' },
  { icon: TerminalSquare, title: 'Multi-Language Coding Lab', desc: 'IDE workspace supporting Python, JavaScript, C, C++, Java, and SQL with isolated execution, test cases, static complexity review, and saved projects.' },
  { icon: Library, title: 'Knowledge Library & RAG', desc: 'Upload PDF, DOCX, PPTX, or TXT notes for page-cited vector retrieval, chapter summaries, exam sheets, and searchable bookmarks.' },
  { icon: Calendar, title: 'Adaptive Study Planner', desc: 'Daily, weekly, and monthly schedules prioritizing weak topics, deadline tracking, overdue rescheduling, and integrated focus sessions.' },
  { icon: LineChart, title: 'Transparent Analytics', desc: 'Every mastery figure is calculated from recorded quizzes, coding runs, lessons, and SM-2 card retention — zero fabricated scores.' },
  { icon: ShieldCheck, title: 'Secure Architecture', desc: 'PBKDF2 password hashing, JWT rotation with revocable sessions, RBAC admin console, rate limiting, and explicit local vs cloud AI disclosure.' },
];

export function LandingPage({ onNavigate }) {
  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', color: 'var(--text-primary)', display: 'flex', flexDirection: 'column' }}>
      <header style={{
        height: 56, borderBottom: '1px solid var(--border)',
        padding: '0 28px', display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        background: 'var(--bg-primary)', position: 'sticky', top: 0, zIndex: 20,
      }}>
        <div className="row" style={{ gap: 9 }}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <rect x="2" y="2" width="20" height="20" rx="5" fill="#1D2026" stroke="#2A2D34" strokeWidth="1.5" />
            <path d="M7 16V8h2.2v6.1h4.6V16H7z" fill="#F4F4F5" />
            <circle cx="16.5" cy="9.5" r="2.2" fill="#8B9CF6" />
          </svg>
          <span style={{ fontWeight: 600, fontSize: 14, letterSpacing: '-0.02em' }}>LearnMate AI</span>
        </div>
        <div className="row" style={{ gap: 8 }}>
          <button type="button" className="btn btn-ghost" onClick={() => onNavigate('login')}>Sign in</button>
          <button type="button" className="btn btn-primary" onClick={() => onNavigate('register')}>
            Get started <ArrowRight size={14} />
          </button>
        </div>
      </header>

      <main style={{ flex: 1, maxWidth: 1080, width: '100%', margin: '0 auto', padding: '72px 24px 64px' }}>
        <div style={{ maxWidth: 680 }}>
          <div className="badge badge-accent" style={{ marginBottom: 16 }}>LearnMate AI v2.0</div>
          <h1 style={{ fontSize: 'clamp(28px, 4vw, 42px)', fontWeight: 600, letterSpacing: '-0.03em', lineHeight: 1.15, marginBottom: 14 }}>
            Structured learning infrastructure for serious students.
          </h1>
          <p style={{ fontSize: 15, color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: 28, maxWidth: 580 }}>
            A single workspace connecting an AI tutor with persistent memory, a multi-language coding lab,
            page-cited document retrieval, adaptive assessments, SM-2 revision, and transparent mastery analytics.
          </p>
          <div className="row" style={{ gap: 10, flexWrap: 'wrap' }}>
            <button type="button" className="btn btn-primary btn-lg" onClick={() => onNavigate('register')}>
              Create workspace <ArrowRight size={15} />
            </button>
            <button type="button" className="btn btn-secondary btn-lg" onClick={() => onNavigate('login')}>
              Sign in to existing account
            </button>
          </div>
        </div>

        {/* Workspace Preview Table (clean structural overview, no fake charts) */}
        <div className="panel" style={{ marginTop: 48, overflow: 'hidden' }}>
          <div className="panel-header">
            <span className="panel-title">Platform Architecture</span>
            <span style={{ fontSize: 12, color: 'var(--text-tertiary)' }}>FastAPI · SQLAlchemy · Vector RAG · Sandbox</span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))' }}>
            {CAPABILITIES.map(({ icon: Icon, title, desc }, i) => (
              <div
                key={title}
                style={{
                  padding: '20px 20px',
                  borderRight: (i % 3 !== 2) ? '1px solid var(--border)' : undefined,
                  borderBottom: i < 3 ? '1px solid var(--border)' : undefined,
                }}
              >
                <div className="row" style={{ marginBottom: 8, gap: 8 }}>
                  <Icon size={15} style={{ color: 'var(--accent)' }} />
                  <h2 style={{ fontSize: 13.5, fontWeight: 600 }}>{title}</h2>
                </div>
                <p style={{ fontSize: 12.5, color: 'var(--text-secondary)', lineHeight: 1.55 }}>{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </main>

      <footer style={{ borderTop: '1px solid var(--border)', padding: '16px 28px', fontSize: 12, color: 'var(--text-tertiary)', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
        <span>LearnMate AI — Personal Intelligent Learning Ecosystem</span>
        <span>All displayed metrics come from persisted workspace records.</span>
      </footer>
    </div>
  );
}
