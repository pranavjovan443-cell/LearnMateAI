import React, { useEffect, useState } from 'react';
import { Plus, Trash2, CheckCircle2, Circle, BookOpen } from 'lucide-react';
import { api, extractError } from '../services/api';
import { Badge, EmptyState, ErrorBanner, PageHeader, Panel, ProgressBar, SkeletonRows } from '../components/ui/Primitives';
import { useToast } from '../components/ui/Toast';

export function MyLearningPage({ onNavigate }) {
  const toast = useToast();
  const [subjects, setSubjects] = useState([]);
  const [goals, setGoals] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [newSubj, setNewSubj] = useState('');
  const [newTopic, setNewTopic] = useState('');
  const [newGoal, setNewGoal] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [s, g] = await Promise.all([api.listSubjects(), api.listGoals()]);
      setSubjects(s);
      setGoals(g);
      if (s.length > 0 && !selectedId) setSelectedId(s[0].id);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const activeSubject = subjects.find((s) => s.id === selectedId) || subjects[0] || null;

  const handleAddSubject = async (e) => {
    e.preventDefault();
    if (!newSubj.trim()) return;
    try {
      const created = await api.createSubject({
        title: newSubj.trim(),
        code: newSubj.trim().slice(0, 4).toUpperCase(),
        color: '#8B9CF6',
      });
      setNewSubj('');
      await load();
      setSelectedId(created.id);
      toast.push('Subject added.', 'success');
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const handleDeleteSubject = async (id) => {
    try {
      await api.deleteSubject(id);
      toast.push('Subject removed.', 'info');
      setSelectedId(null);
      load();
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const handleAddTopic = async (e) => {
    e.preventDefault();
    if (!activeSubject || !newTopic.trim()) return;
    try {
      await api.addTopic(activeSubject.id, { title: newTopic.trim(), order: (activeSubject.topics?.length || 0) + 1 });
      setNewTopic('');
      load();
      toast.push('Topic added.', 'success');
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const handleAddGoal = async (e) => {
    e.preventDefault();
    if (!newGoal.trim()) return;
    try {
      await api.createGoal({ title: newGoal.trim(), priority: 'high' });
      setNewGoal('');
      load();
      toast.push('Goal created.', 'success');
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const handleToggleGoal = async (id) => {
    try {
      await api.toggleGoal(id);
      load();
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  return (
    <div>
      <PageHeader
        title="My Learning"
        subtitle="Manage enrolled subjects, syllabus topics, and learning goals."
        actions={
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => onNavigate('map')}>
            Open Knowledge Map
          </button>
        }
      />

      <ErrorBanner message={error} onRetry={load} />

      {loading ? (
        <div className="panel"><SkeletonRows rows={5} /></div>
      ) : (
        <div className="stack" style={{ gap: 20 }}>
          <div style={{ display: 'grid', gridTemplateColumns: '280px 1fr', gap: 16 }}>
            <Panel title="Subjects" meta={`${subjects.length}`}>
              <form onSubmit={handleAddSubject} style={{ display: 'flex', gap: 6, padding: 10, borderBottom: '1px solid var(--border)' }}>
                <input className="input" style={{ height: 30 }} value={newSubj} onChange={(e) => setNewSubj(e.target.value)} placeholder="New subject..." />
                <button type="submit" className="btn btn-secondary btn-icon btn-sm" style={{ height: 30 }} aria-label="Add subject"><Plus size={14} /></button>
              </form>
              {subjects.length === 0 ? (
                <EmptyState icon={BookOpen} title="No subjects" description="Add your first subject above." />
              ) : (
                <div style={{ maxHeight: 460, overflowY: 'auto' }}>
                  {subjects.map((s) => {
                    const topics = s.topics || [];
                    const avg = topics.length ? Math.round(topics.reduce((a, t) => a + (t.mastery_level || 0), 0) / topics.length) : 0;
                    const active = activeSubject?.id === s.id;
                    return (
                      <div
                        key={s.id}
                        className="surface-row"
                        onClick={() => setSelectedId(s.id)}
                        style={{ cursor: 'pointer', background: active ? 'var(--bg-surface)' : undefined }}
                      >
                        <div style={{ minWidth: 0, flex: 1 }}>
                          <div className="truncate" style={{ fontSize: 13, fontWeight: active ? 600 : 500, color: 'var(--text-primary)' }}>{s.title}</div>
                          <div style={{ fontSize: 11.5, color: 'var(--text-tertiary)' }}>{s.code || 'SUBJ'} · {topics.length} topic(s) · {avg}%</div>
                        </div>
                        <button
                          type="button"
                          className="btn btn-ghost btn-icon btn-sm"
                          style={{ width: 24, height: 24 }}
                          onClick={(e) => { e.stopPropagation(); handleDeleteSubject(s.id); }}
                          aria-label="Delete subject"
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    );
                  })}
                </div>
              )}
            </Panel>

            <Panel
              title={activeSubject ? activeSubject.title : 'Select a subject'}
              meta={activeSubject?.code}
              actions={activeSubject && (
                <button type="button" className="btn btn-primary btn-sm" onClick={() => onNavigate('tutor')}>
                  Ask AI Tutor
                </button>
              )}
            >
              {!activeSubject ? (
                <EmptyState title="Select a subject" description="Choose a subject on the left to inspect and add topics." />
              ) : (
                <>
                  {activeSubject.description && (
                    <div style={{ padding: '12px 16px', fontSize: 12.5, color: 'var(--text-secondary)', borderBottom: '1px solid var(--border)' }}>
                      {activeSubject.description}
                    </div>
                  )}
                  <form onSubmit={handleAddTopic} style={{ display: 'flex', gap: 8, padding: '12px 16px', borderBottom: '1px solid var(--border)' }}>
                    <input className="input" style={{ maxWidth: 380 }} value={newTopic} onChange={(e) => setNewTopic(e.target.value)} placeholder="Add topic to syllabus..." />
                    <button type="submit" className="btn btn-secondary"><Plus size={14} /> Add topic</button>
                  </form>
                  {(activeSubject.topics || []).length === 0 ? (
                    <EmptyState title="No topics yet" description="Add syllabus topics to track mastery and generate targeted quizzes." />
                  ) : (
                    <div className="table-wrap">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Topic</th>
                            <th style={{ width: 160 }}>Mastery</th>
                            <th>Status</th>
                            <th>Action</th>
                          </tr>
                        </thead>
                        <tbody>
                          {activeSubject.topics.map((t) => (
                            <tr key={t.id}>
                              <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{t.title}</td>
                              <td>
                                <div className="row" style={{ gap: 8 }}>
                                  <ProgressBar value={t.mastery_level || 0} tone={t.is_weak ? 'warning' : (t.mastery_level || 0) >= 75 ? 'success' : 'accent'} />
                                  <span className="tabular" style={{ fontSize: 12, minWidth: 34 }}>{Math.round(t.mastery_level || 0)}%</span>
                                </div>
                              </td>
                              <td>
                                <Badge variant={t.is_weak ? 'warning' : (t.mastery_level || 0) >= 75 ? 'success' : 'default'}>
                                  {t.is_weak ? 'Needs review' : (t.mastery_level || 0) >= 75 ? 'Mastered' : 'In progress'}
                                </Badge>
                              </td>
                              <td>
                                <button type="button" className="btn btn-ghost btn-sm" onClick={() => onNavigate('assessments')}>
                                  Practice
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </>
              )}
            </Panel>
          </div>

          {/* Learning Goals */}
          <Panel title="Learning Goals" meta={`${goals.filter((g) => g.status === 'completed').length}/${goals.length} completed`}>
            <form onSubmit={handleAddGoal} style={{ display: 'flex', gap: 8, padding: '12px 16px', borderBottom: '1px solid var(--border)' }}>
              <input className="input" value={newGoal} onChange={(e) => setNewGoal(e.target.value)} placeholder="Add a concrete learning goal..." />
              <button type="submit" className="btn btn-secondary"><Plus size={14} /> Add goal</button>
            </form>
            {goals.length === 0 ? (
              <EmptyState title="No learning goals yet" description="Define goals so the AI Tutor and planner stay aligned with your targets." />
            ) : (
              <div>
                {goals.map((g) => (
                  <div key={g.id} className="surface-row">
                    <button
                      type="button"
                      onClick={() => handleToggleGoal(g.id)}
                      style={{ display: 'flex', alignItems: 'center', gap: 10, background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-primary)', fontSize: 13 }}
                    >
                      {g.status === 'completed' ? <CheckCircle2 size={15} style={{ color: 'var(--success)' }} /> : <Circle size={15} style={{ color: 'var(--text-tertiary)' }} />}
                      <span style={{ textDecoration: g.status === 'completed' ? 'line-through' : 'none', color: g.status === 'completed' ? 'var(--text-tertiary)' : 'var(--text-primary)' }}>
                        {g.title}
                      </span>
                    </button>
                    <Badge>{g.priority}</Badge>
                  </div>
                ))}
              </div>
            )}
          </Panel>
        </div>
      )}
    </div>
  );
}
