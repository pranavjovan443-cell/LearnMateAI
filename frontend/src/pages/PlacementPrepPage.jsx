import React, { useEffect, useState } from 'react';
import { Send, Play } from 'lucide-react';
import { api, extractError } from '../services/api';
import { MarkdownLite } from '../components/MarkdownLite';
import { Badge, ErrorBanner, PageHeader, Panel } from '../components/ui/Primitives';
import { useToast } from '../components/ui/Toast';

export function PlacementPrepPage() {
  const toast = useToast();
  const [overview, setOverview] = useState(null);
  const [session, setSession] = useState(null);
  const [answer, setAnswer] = useState('');
  const [difficulty, setDifficulty] = useState('Medium');
  const [resumeText, setResumeText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const load = async () => {
    try { setOverview(await api.placementOverview()); }
    catch (err) { setError(extractError(err)); }
  };

  useEffect(() => { load(); }, []);

  const startTrack = async (trackId) => {
    setLoading(true); setError(''); setAnswer('');
    try {
      const s = await api.startInterview({ track: trackId, difficulty, resume_text: trackId === 'resume' ? resumeText : '' });
      setSession(s);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  const sendAnswer = async (e) => {
    e.preventDefault();
    if (!session || !answer.trim()) return;
    setLoading(true); setError('');
    try {
      const updated = await api.answerInterview(session.id, answer);
      setSession(updated);
      setAnswer('');
      if (updated.status === 'completed') {
        load();
        toast.push(`Interview complete: ${updated.overall_score}/100`, 'success');
      }
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Mock Interviews"
        subtitle="Technical, core CS, HR, and resume-based interviews with scored rubric reports."
        actions={
          <>
            <Badge>{overview?.sessions_completed || 0} completed</Badge>
            <Badge variant="success">Avg: {overview?.sessions_completed ? `${overview.average_interview_score}/100` : '—'}</Badge>
            <select className="select" style={{ width: 110, height: 28, fontSize: 12 }} value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              <option>Easy</option><option>Medium</option><option>Hard</option>
            </select>
          </>
        }
      />

      <ErrorBanner message={error} />

      <div className="stack" style={{ gap: 20 }}>
        {session && (
          <Panel
            title={session.title}
            meta={session.status === 'completed' ? `Score: ${session.overall_score}/100` : 'Active session'}
            actions={<Badge variant={session.status === 'completed' ? 'success' : 'warning'}>{session.status}</Badge>}
          >
            <div style={{ padding: 16, maxHeight: 380, overflowY: 'auto' }} className="stack">
              {(session.transcript || []).map((m, i) => (
                <div key={i} style={{ padding: '10px 12px', border: '1px solid var(--border)', borderRadius: 'var(--r-md)', background: m.role === 'interviewer' ? 'var(--bg-inset)' : 'var(--bg-surface)' }}>
                  <div className="row-between" style={{ fontSize: 11, color: 'var(--text-tertiary)', marginBottom: 4 }}>
                    <span style={{ textTransform: 'uppercase', fontWeight: 600 }}>
                      {m.role === 'interviewer' ? `Interviewer · Q${(m.question_index || 0) + 1}/${m.total_questions || 5}` : 'Your response'}
                    </span>
                    {m.score != null && <Badge variant={m.score >= 70 ? 'success' : 'warning'}>{m.score}/100</Badge>}
                  </div>
                  <div style={{ fontSize: 13.5, color: 'var(--text-primary)' }}>{m.content}</div>
                  {m.feedback && (
                    <div style={{ marginTop: 8, paddingTop: 8, borderTop: '1px solid var(--border)' }}>
                      <MarkdownLite text={m.feedback} />
                    </div>
                  )}
                </div>
              ))}
            </div>
            <div style={{ padding: '12px 16px', borderTop: '1px solid var(--border)' }}>
              {session.status === 'completed' ? (
                <div className="banner banner-success"><MarkdownLite text={session.report_summary} /></div>
              ) : (
                <form onSubmit={sendAnswer} style={{ display: 'flex', gap: 8 }}>
                  <textarea className="textarea" rows={2} value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Answer concisely: definition, trade-offs/complexity, and concrete example..." />
                  <button type="submit" className="btn btn-primary" disabled={loading || !answer.trim()} style={{ alignSelf: 'flex-end' }}>
                    <Send size={13} /> Submit
                  </button>
                </form>
              )}
            </div>
          </Panel>
        )}

        <Panel title="Interview tracks">
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>Track</th><th>Category</th><th>Focus</th><th style={{ width: 110 }} /></tr></thead>
              <tbody>
                {(overview?.tracks || []).map((t) => (
                  <tr key={t.id}>
                    <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{t.title}</td>
                    <td><Badge>{t.category}</Badge></td>
                    <td>{t.description}</td>
                    <td>
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => startTrack(t.id)} disabled={loading}>
                        <Play size={11} /> Start
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <Panel title="Resume context" meta="Used for resume-based mock interviews" padded>
          <div style={{ display: 'flex', gap: 10, alignItems: 'flex-end' }}>
            <textarea className="textarea" rows={2} value={resumeText} onChange={(e) => setResumeText(e.target.value)} placeholder="Paste key projects, technologies, and achievements..." />
            <button type="button" className="btn btn-secondary" onClick={() => startTrack('resume')} disabled={loading} style={{ whiteSpace: 'nowrap' }}>
              Start resume mock
            </button>
          </div>
        </Panel>

        <Panel title="DSA Preparation Roadmap" meta="6 phases">
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>Phase</th><th>Milestone</th><th>Topics</th><th>Est. hours</th></tr></thead>
              <tbody>
                {(overview?.dsa_roadmap || []).map((p) => (
                  <tr key={p.phase}>
                    <td className="tabular"><Badge>Phase {p.phase}</Badge></td>
                    <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{p.title}</td>
                    <td>{p.topics.join(' · ')}</td>
                    <td className="tabular">{p.est_hours}h</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        {overview?.recent_sessions?.length > 0 && (
          <Panel title="Recent interview reports">
            <div className="table-wrap">
              <table className="data-table">
                <thead><tr><th>Session</th><th>Track</th><th>Difficulty</th><th>Status</th><th>Score</th></tr></thead>
                <tbody>
                  {overview.recent_sessions.map((s) => (
                    <tr key={s.id} style={{ cursor: 'pointer' }} onClick={() => api.getInterview(s.id).then(setSession)}>
                      <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{s.title}</td>
                      <td>{s.track.toUpperCase()}</td>
                      <td>{s.difficulty}</td>
                      <td><Badge variant={s.status === 'completed' ? 'success' : 'warning'}>{s.status}</Badge></td>
                      <td className="tabular">{s.overall_score != null ? `${s.overall_score}/100` : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        )}
      </div>
    </div>
  );
}
