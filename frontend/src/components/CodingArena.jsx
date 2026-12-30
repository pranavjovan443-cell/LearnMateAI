import React, { useState, useEffect } from 'react';
import { Code2, Play, CheckCircle, XCircle, Sparkles, FileCode } from 'lucide-react';
import { api } from '../services/api';

export function CodingArena() {
  const [problems, setProblems] = useState([]);
  const [selectedProb, setSelectedProb] = useState(null);
  const [language, setLanguage] = useState('python');
  const [userCode, setUserCode] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);

  useEffect(() => {
    loadProblems();
  }, []);

  const loadProblems = async () => {
    const data = await api.getCodingProblems();
    setProblems(data);
    if (data.length > 0) {
      setSelectedProb(data[0]);
      setUserCode(data[0].starter_code);
    }
  };

  const handleSelectProblem = (prob) => {
    setSelectedProb(prob);
    setUserCode(prob.starter_code);
    setFeedback(null);
  };

  const handleSubmit = async () => {
    if (!selectedProb || !userCode.trim()) return;
    setSubmitting(true);
    const result = await api.submitCode(selectedProb.id, userCode, language);
    setSubmitting(false);
    setFeedback(result);
  };

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '300px 1fr', gap: '24px', height: 'calc(100vh - 120px)' }}>
      {/* Problems Sidebar */}
      <div className="card-panel" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <h3 style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Code2 size={20} color="var(--primary)" />
          <span>Coding Arena</span>
        </h3>

        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {problems.map((prob) => {
            const isSelected = selectedProb?.id === prob.id;
            return (
              <div
                key={prob.id}
                onClick={() => handleSelectProblem(prob)}
                style={{
                  padding: '12px 14px',
                  borderRadius: 'var(--radius-md)',
                  background: isSelected ? 'var(--primary-light)' : 'var(--bg-input)',
                  border: '1px solid ' + (isSelected ? 'var(--border-focus)' : 'var(--border-subtle)'),
                  cursor: 'pointer',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '4px'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary)' }}>{prob.title}</span>
                  <span className={`badge ${prob.difficulty === 'Easy' ? 'badge-green' : 'badge-amber'}`} style={{ fontSize: '0.65rem' }}>
                    {prob.difficulty}
                  </span>
                </div>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{prob.subject_name}</span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Editor & Statement Workspace */}
      {selectedProb ? (
        <div style={{ display: 'grid', gridTemplateRows: '1fr 1.2fr', gap: '16px', overflow: 'hidden' }}>
          {/* Problem Statement Box */}
          <div className="card-panel" style={{ padding: '20px', overflowY: 'auto' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <h2 style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                  {selectedProb.title}
                </h2>
                <span className="badge badge-green">{language.toUpperCase()}</span>
              </div>
              <span className="badge badge-amber">{selectedProb.difficulty}</span>
            </div>

            <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)', marginBottom: '14px', lineHeight: '1.6' }}>
              {selectedProb.statement}
            </p>

            {selectedProb.sample_input && (
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div style={{ background: 'var(--bg-input)', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-sm)', padding: '10px' }}>
                  <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 700, marginBottom: '4px' }}>SAMPLE INPUT</div>
                  <code style={{ fontSize: '0.82rem', color: 'var(--primary)' }}>{selectedProb.sample_input}</code>
                </div>
                <div style={{ background: 'var(--bg-input)', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-sm)', padding: '10px' }}>
                  <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 700, marginBottom: '4px' }}>EXPECTED OUTPUT</div>
                  <code style={{ fontSize: '0.82rem', color: 'var(--accent-teal)' }}>{selectedProb.sample_output}</code>
                </div>
              </div>
            )}
          </div>

          {/* Code Editor & AI Review Drawer */}
          <div className="card-panel" style={{ padding: '16px', display: 'flex', flexDirection: 'column', gap: '12px', overflow: 'hidden' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <FileCode size={16} /> Language:
                </span>
                <select
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  className="form-input"
                  style={{ width: '130px', padding: '4px 8px', fontSize: '0.8rem' }}
                >
                  <option value="python">Python 3</option>
                  <option value="javascript">JavaScript</option>
                  <option value="c">C</option>
                  <option value="cpp">C++</option>
                  <option value="java">Java</option>
                </select>
              </div>

              <button onClick={handleSubmit} disabled={submitting} className="btn-primary" style={{ padding: '6px 16px', fontSize: '0.82rem' }}>
                <Play size={14} />
                <span>{submitting ? 'Evaluating...' : 'Run & AI Review'}</span>
              </button>
            </div>

            {/* Code Textarea */}
            <textarea
              value={userCode}
              onChange={(e) => setUserCode(e.target.value)}
              style={{
                flex: 1,
                width: '100%',
                background: '#090D16',
                border: '1px solid var(--border-subtle)',
                borderRadius: 'var(--radius-sm)',
                padding: '14px',
                color: '#67E8F9',
                fontFamily: 'JetBrains Mono, monospace',
                fontSize: '0.88rem',
                lineHeight: '1.5',
                outline: 'none',
                resize: 'none'
              }}
            />

            {/* AI Feedback Drawer */}
            {feedback && (
              <div style={{
                background: feedback.status === 'Passed' ? 'var(--badge-green-bg)' : 'var(--badge-red-bg)',
                border: '1px solid ' + (feedback.status === 'Passed' ? 'var(--badge-green-text)' : 'var(--badge-red-text)'),
                borderRadius: 'var(--radius-sm)',
                padding: '12px',
                maxHeight: '120px',
                overflowY: 'auto'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                  {feedback.status === 'Passed' ? <Check size={18} color="var(--badge-green-text)" /> : <XCircle size={18} color="var(--badge-red-text)" />}
                  <span style={{ fontSize: '0.9rem', fontWeight: 800, color: feedback.status === 'Passed' ? 'var(--badge-green-text)' : 'var(--badge-red-text)' }}>
                    AI Code Evaluation: {feedback.status}
                  </span>
                </div>
                <div style={{ fontSize: '0.82rem', color: 'var(--text-primary)', whiteSpace: 'pre-wrap' }}>
                  {feedback.ai_feedback}
                </div>
              </div>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
}
