import React, { useEffect, useState } from 'react';
import { Clock, RotateCcw, CheckCircle2, XCircle, ClipboardCheck } from 'lucide-react';
import { api, extractError } from '../services/api';
import { Badge, EmptyState, ErrorBanner, PageHeader, Panel } from '../components/ui/Primitives';
import { useToast } from '../components/ui/Toast';

export function QuizCentrePage() {
  const toast = useToast();
  const [topic, setTopic] = useState('Binary Search Trees');
  const [difficulty, setDifficulty] = useState('Adaptive');
  const [qType, setQType] = useState('mcq');
  const [numQ, setNumQ] = useState(5);
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [elapsed, setElapsed] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const loadHistory = async () => {
    try { setHistory(await api.quizHistory()); }
    catch (err) { setError(extractError(err)); }
  };

  useEffect(() => { loadHistory(); }, []);

  useEffect(() => {
    if (!quiz || result) return;
    const id = setInterval(() => {
      setElapsed((s) => s + 1);
      setSecondsLeft((s) => (s > 0 ? s - 1 : 0));
    }, 1000);
    return () => clearInterval(id);
  }, [quiz, result]);

  const handleGenerate = async (e) => {
    e.preventDefault();
    setLoading(true); setError(''); setResult(null); setAnswers({});
    try {
      const q = await api.generateQuiz({ topic, difficulty, question_type: qType, num_questions: numQ });
      setQuiz(q);
      setSecondsLeft((q.time_limit_minutes || 10) * 60);
      setElapsed(0);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async () => {
    if (!quiz) return;
    setLoading(true); setError('');
    try {
      const res = await api.submitQuiz(quiz.id, { answers, time_taken_seconds: elapsed });
      setResult(res);
      loadHistory();
      toast.push(`Graded: ${res.score}/${res.total_questions} (${res.accuracy_percentage}%)`, 'success');
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleRetest = async () => {
    if (!quiz) return;
    setLoading(true); setError(''); setResult(null); setAnswers({});
    try {
      const retest = await api.retestQuiz(quiz.id);
      setQuiz(retest);
      setSecondsLeft((retest.time_limit_minutes || 8) * 60);
      setElapsed(0);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  const fmt = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

  return (
    <div>
      <PageHeader
        title="Assessments"
        subtitle="Timed MCQ, descriptive, and coding assessments with adaptive difficulty and retests."
      />

      <ErrorBanner message={error} />

      <div className="stack" style={{ gap: 20 }}>
        <Panel title="Generate assessment" padded>
          <form onSubmit={handleGenerate} style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr 90px auto', gap: 10, alignItems: 'end' }}>
            <div><label className="field-label">Topic</label><input className="input" required value={topic} onChange={(e) => setTopic(e.target.value)} /></div>
            <div>
              <label className="field-label">Difficulty</label>
              <select className="select" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                <option>Adaptive</option><option>Easy</option><option>Medium</option><option>Hard</option>
              </select>
            </div>
            <div>
              <label className="field-label">Format</label>
              <select className="select" value={qType} onChange={(e) => setQType(e.target.value)}>
                <option value="mcq">Multiple choice</option><option value="descriptive">Descriptive</option><option value="coding">Coding</option>
              </select>
            </div>
            <div><label className="field-label">Questions</label><input className="input tabular" type="number" min={1} max={10} value={numQ} onChange={(e) => setNumQ(Number(e.target.value))} /></div>
            <button type="submit" className="btn btn-primary" disabled={loading}>{loading ? 'Creating...' : 'Start'}</button>
          </form>
        </Panel>

        {quiz && (
          <Panel
            title={quiz.title}
            meta={`${quiz.quiz_mode} · ${quiz.difficulty}`}
            actions={!result ? <Badge variant="warning"><Clock size={11} /> {fmt(secondsLeft)}</Badge> : <button type="button" className="btn btn-secondary btn-sm" onClick={handleRetest}><RotateCcw size={12} /> Retest weak areas</button>}
          >
            <div style={{ padding: 16 }} className="stack">
              {quiz.questions.map((q, idx) => {
                const qr = result?.question_results?.find((r) => r.question_id === q.id);
                return (
                  <div key={q.id} style={{ paddingBottom: 14, borderBottom: idx < quiz.questions.length - 1 ? '1px solid var(--border)' : 'none' }}>
                    <div style={{ fontSize: 13.5, fontWeight: 500, color: 'var(--text-primary)', marginBottom: 10 }}>
                      <span className="tabular" style={{ color: 'var(--text-tertiary)', marginRight: 6 }}>{idx + 1}.</span>
                      {q.question_text}
                    </div>
                    {q.options?.length > 0 ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                        {q.options.map((opt) => {
                          const picked = answers[q.id] === opt;
                          return (
                            <button
                              key={opt}
                              type="button"
                              disabled={!!result}
                              onClick={() => setAnswers((a) => ({ ...a, [q.id]: opt }))}
                              style={{
                                textAlign: 'left', padding: '8px 12px', fontSize: 13,
                                background: picked ? 'var(--accent-soft)' : 'var(--bg-inset)',
                                border: `1px solid ${picked ? 'var(--accent-border)' : 'var(--border)'}`,
                                borderRadius: 'var(--r-md)',
                                color: picked ? 'var(--text-primary)' : 'var(--text-secondary)',
                                cursor: result ? 'default' : 'pointer',
                              }}
                            >
                              {opt}
                            </button>
                          );
                        })}
                      </div>
                    ) : (
                      <textarea className="textarea" rows={3} disabled={!!result} value={answers[q.id] || ''} onChange={(e) => setAnswers((a) => ({ ...a, [q.id]: e.target.value }))} placeholder="Write your response..." />
                    )}
                    {qr && (
                      <div style={{ marginTop: 8, fontSize: 12.5, color: qr.is_correct ? 'var(--success)' : 'var(--error)', display: 'flex', alignItems: 'flex-start', gap: 6 }}>
                        {qr.is_correct ? <CheckCircle2 size={14} style={{ flexShrink: 0, marginTop: 2 }} /> : <XCircle size={14} style={{ flexShrink: 0, marginTop: 2 }} />}
                        <span><strong>{qr.is_correct ? 'Correct' : 'Incorrect'}</strong> — {qr.explanation}</span>
                      </div>
                    )}
                  </div>
                );
              })}

              {!result ? (
                <div style={{ display: 'flex', justifyContent: 'flex-end', paddingTop: 4 }}>
                  <button type="button" className="btn btn-primary" onClick={handleSubmit} disabled={loading}>Submit assessment</button>
                </div>
              ) : (
                <div className="banner banner-success">
                  <span>Score: <strong>{result.score}/{result.total_questions} ({result.accuracy_percentage}%)</strong>{result.weak_topics?.length > 0 ? ` · Flagged for review: ${result.weak_topics.join(', ')}` : ''}</span>
                </div>
              )}
            </div>
          </Panel>
        )}

        <Panel title="Assessment History" meta={`${history.length} attempt(s)`}>
          {history.length === 0 ? (
            <EmptyState icon={ClipboardCheck} title="No assessment attempts yet" description="Start an assessment above to build your performance record." />
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead><tr><th>Assessment</th><th>Score</th><th>Accuracy</th><th>Duration</th><th>Weak topics</th></tr></thead>
                <tbody>
                  {history.map((h) => (
                    <tr key={h.id}>
                      <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{h.quiz_title}</td>
                      <td className="tabular">{h.score}/{h.total_questions}</td>
                      <td>
                        <Badge variant={h.accuracy_percentage >= 75 ? 'success' : h.accuracy_percentage >= 50 ? 'warning' : 'error'}>
                          {h.accuracy_percentage}%
                        </Badge>
                      </td>
                      <td className="tabular">{h.time_taken_seconds}s</td>
                      <td>{(h.weak_topics || []).join(', ') || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      </div>
    </div>
  );
}
