import React, { useEffect, useState } from 'react';
import {
  ArrowRight, CheckCircle2, Circle, MessageSquare, TerminalSquare,
  ClipboardCheck, RefreshCw, Sparkles, BookOpen,
} from 'lucide-react';
import { api, extractError } from '../services/api';
import { Badge, EmptyState, ErrorBanner, PageHeader, Panel, ProgressBar, SkeletonRows, StatCell } from '../components/ui/Primitives';
import { BarChart } from '../components/ui/Charts';
import { useToast } from '../components/ui/Toast';

function getTimeGreeting() {
  const h = new Date().getHours();
  if (h < 12) return 'Good morning';
  if (h < 17) return 'Good afternoon';
  return 'Good evening';
}

function formatDateHeading() {
  return new Date().toLocaleDateString(undefined, { weekday: 'long', month: 'long', day: 'numeric' });
}

function relativeTime(iso) {
  if (!iso) return '';
  const diffMs = Date.now() - new Date(iso).getTime();
  const mins = Math.max(1, Math.round(diffMs / 60000));
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.round(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  return `${Math.round(hrs / 24)}d ago`;
}

export function DashboardPage({ onNavigate, user }) {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [recs, setRecs] = useState([]);
  const [activity, setActivity] = useState([]);
  const [topicCounts, setTopicCounts] = useState({ mastered: 0, inProgress: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [ov, taskList, recRes, convs, subs, assessments, subjects] = await Promise.all([
        api.dashboardOverview(),
        api.listTasks(),
        api.recommendations(),
        api.listConversations(),
        api.listSubmissions(),
        api.listAssessments(),
        api.listSubjects(),
      ]);
      setData(ov);
      setTasks(taskList.slice(0, 6));
      setRecs(recRes.recommendations || []);

      let mastered = 0;
      let inProgress = 0;
      (subjects || []).forEach((s) => {
        (s.topics || []).forEach((t) => {
          if ((t.mastery_level || 0) >= 75) mastered += 1;
          else inProgress += 1;
        });
      });
      setTopicCounts({ mastered, inProgress });

      // Merge real recent activity timeline sorted descending
      const merged = [
        ...(convs || []).slice(0, 4).map((c) => ({
          id: `c-${c.id}`,
          kind: 'Conversation',
          title: c.title,
          detail: `${c.level || 'learn'} mode`,
          ts: c.updated_at,
          target: 'tutor',
          icon: MessageSquare,
        })),
        ...(subs || []).slice(0, 4).map((s) => ({
          id: `s-${s.id}`,
          kind: 'Coding',
          title: `${s.language} submission`,
          detail: `${s.status} · ${s.runtime_ms}ms`,
          ts: s.created_at,
          target: 'coding',
          icon: TerminalSquare,
        })),
        ...(assessments || []).slice(0, 4).map((a) => ({
          id: `a-${a.id}`,
          kind: 'Assessment',
          title: a.topic_name,
          detail: `${a.percentage}% · ${a.assessment_type}`,
          ts: a.created_at,
          target: 'analytics',
          icon: ClipboardCheck,
        })),
      ].sort((a, b) => new Date(b.ts || 0) - new Date(a.ts || 0)).slice(0, 7);
      setActivity(merged);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const toggleTask = async (task) => {
    try {
      const updated = await api.toggleTask(task.id);
      setTasks((prev) => prev.map((t) => (t.id === task.id ? { ...t, is_completed: updated.is_completed } : t)));
      toast.push(updated.is_completed ? 'Task marked complete.' : 'Task reopened.', 'success');
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const firstName = (user?.full_name || data?.user_name || 'Student').split(' ')[0];
  const weeklyMinutes = (data?.activity_trend || []).reduce((acc, d) => acc + (d.study_minutes || 0), 0);
  const cont = data?.continue_learning;
  const primarySubject = data?.subject_progress?.[0];

  return (
    <div>
      <PageHeader
        title={`${getTimeGreeting()}, ${firstName}`}
        subtitle={`Your learning journey, organized in one place. ${formatDateHeading()}.`}
        actions={
          <button type="button" className="btn btn-secondary btn-sm" onClick={load} disabled={loading}>
            <RefreshCw size={13} /> Refresh
          </button>
        }
      />

      <ErrorBanner message={error} onRetry={load} />

      {loading ? (
        <div className="stack">
          <div className="panel"><SkeletonRows rows={2} height={18} /></div>
          <div className="panel"><SkeletonRows rows={4} height={14} /></div>
        </div>
      ) : data && (
        <div className="stack" style={{ gap: 20 }}>
          {/* SECTION A: Continue Learning */}
          <section className="panel" style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 24, flexWrap: 'wrap' }}>
            <div style={{ flex: '1 1 320px', minWidth: 0 }}>
              <div className="row" style={{ gap: 8, marginBottom: 6 }}>
                <span style={{ fontSize: 11, fontWeight: 600, letterSpacing: '0.05em', textTransform: 'uppercase', color: 'var(--accent)' }}>Continue Learning</span>
                {primarySubject && <span style={{ fontSize: 12, color: 'var(--text-tertiary)' }}>{primarySubject.title}</span>}
              </div>
              <div style={{ fontSize: 16, fontWeight: 600, color: 'var(--text-primary)', letterSpacing: '-0.01em' }}>
                {cont?.title || 'Start your first study session'}
              </div>
              <div style={{ fontSize: 12.5, color: 'var(--text-secondary)', marginTop: 3 }}>
                {cont?.subtitle}
                {cont?.updated_at && ` · Last active ${relativeTime(cont.updated_at)}`}
              </div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 20, flexWrap: 'wrap' }}>
              <div style={{ width: 160 }}>
                <div className="row-between" style={{ fontSize: 11.5, color: 'var(--text-secondary)', marginBottom: 5 }}>
                  <span>Overall mastery</span>
                  <span className="tabular" style={{ color: 'var(--text-primary)', fontWeight: 500 }}>
                    {data.mastery_summary?.has_measured_data ? `${data.mastery_summary.overall_mastery_score}%` : '—'}
                  </span>
                </div>
                <ProgressBar value={data.mastery_summary?.overall_mastery_score || 0} />
              </div>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => onNavigate(cont?.type === 'document' ? 'library' : 'tutor')}
              >
                Continue learning <ArrowRight size={14} />
              </button>
            </div>
          </section>

          {/* SECTION C: Learning Overview strip + Weekly Chart */}
          <div className="grid-2" style={{ gridTemplateColumns: '1.1fr 1fr' }}>
            <Panel title="Learning Overview" meta={data.ai_provider?.llm_configured ? `Engine: ${data.ai_provider.provider}` : 'Engine: local'}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))' }}>
                <div style={{ borderRight: '1px solid var(--border)', borderBottom: '1px solid var(--border)' }}>
                  <StatCell label="Topics mastered" value={topicCounts.mastered} hint="Mastery 75% or above" tone="success" />
                </div>
                <div style={{ borderBottom: '1px solid var(--border)' }}>
                  <StatCell label="Topics in progress" value={topicCounts.inProgress} hint="Active curriculum items" />
                </div>
                <div style={{ borderRight: '1px solid var(--border)' }}>
                  <StatCell
                    label="Assessment performance"
                    value={data.total_quiz_attempts > 0 ? `${data.overall_accuracy}%` : '—'}
                    hint={data.total_quiz_attempts > 0 ? `Across ${data.total_quiz_attempts} quiz attempt(s)` : 'No attempts recorded yet'}
                  />
                </div>
                <div>
                  <StatCell
                    label="Weekly study activity"
                    value={`${weeklyMinutes} min`}
                    hint={`${data.today_study_minutes} / ${data.daily_goal_minutes} min today · ${data.streak_days}d streak`}
                  />
                </div>
              </div>
            </Panel>

            <Panel title="Weekly Activity" meta="Minutes logged (persisted)" padded>
              <BarChart
                data={(data.activity_trend || []).map((d) => ({ label: d.label, value: d.study_minutes }))}
                unit=" min"
                height={152}
              />
            </Panel>
          </div>

          {/* SECTION B: Today's Plan + SECTION D: AI Recommendations */}
          <div className="grid-2" style={{ gridTemplateColumns: '1.35fr 1fr' }}>
            <Panel
              title="Today's Plan"
              meta={tasks.length > 0 ? `${tasks.filter((t) => t.is_completed).length}/${tasks.length} done` : undefined}
              actions={<button type="button" className="btn btn-ghost btn-sm" onClick={() => onNavigate('planner')}>Open planner</button>}
            >
              {tasks.length === 0 ? (
                <EmptyState
                  icon={BookOpen}
                  title="No study tasks scheduled"
                  description="Create a task or generate an adaptive schedule from your weak topics in Study Planner."
                  action={<button type="button" className="btn btn-secondary btn-sm" onClick={() => onNavigate('planner')}>Go to Study Planner</button>}
                />
              ) : (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th style={{ width: 32 }} />
                        <th>Task / Topic</th>
                        <th>Type</th>
                        <th>Duration</th>
                        <th>Priority</th>
                      </tr>
                    </thead>
                    <tbody>
                      {tasks.map((t) => (
                        <tr key={t.id}>
                          <td>
                            <button
                              type="button"
                              onClick={() => toggleTask(t)}
                              aria-label={t.is_completed ? 'Mark incomplete' : 'Mark complete'}
                              style={{ background: 'none', border: 'none', cursor: 'pointer', display: 'flex', color: t.is_completed ? 'var(--success)' : 'var(--text-tertiary)' }}
                            >
                              {t.is_completed ? <CheckCircle2 size={15} /> : <Circle size={15} />}
                            </button>
                          </td>
                          <td style={{ color: t.is_completed ? 'var(--text-tertiary)' : 'var(--text-primary)', textDecoration: t.is_completed ? 'line-through' : 'none', fontWeight: 500 }}>
                            {t.title}
                          </td>
                          <td>{t.task_type}</td>
                          <td className="tabular">{t.estimated_minutes}m</td>
                          <td>
                            <Badge variant={t.priority === 'high' ? 'error' : t.priority === 'medium' ? 'warning' : 'default'}>
                              {t.priority}
                            </Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Panel>

            <Panel
              title="Recommendations"
              meta="From mastery data"
              actions={<button type="button" className="btn btn-ghost btn-sm" onClick={() => onNavigate('learning')}>View all</button>}
            >
              {recs.length === 0 ? (
                <EmptyState
                  icon={Sparkles}
                  title="No urgent gaps flagged"
                  description="Complete an assessment or coding problem so LearnMate can identify prerequisite gaps."
                />
              ) : (
                <div>
                  {recs.slice(0, 5).map((r) => (
                    <div key={r.topic_id} className="surface-row">
                      <div style={{ minWidth: 0 }}>
                        <div className="truncate" style={{ fontSize: 13, fontWeight: 500, color: 'var(--text-primary)' }}>
                          Revise {r.topic_title}
                        </div>
                        <div className="truncate" style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                          {r.subject} · {r.recommended_action}
                        </div>
                      </div>
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => onNavigate('assessments')}>
                        {Math.round(r.mastery_level)}%
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </Panel>
          </div>

          {/* SECTION E: Recent Activity */}
          <Panel title="Recent Activity" meta="Conversations, coding submissions & assessments">
            {activity.length === 0 ? (
              <EmptyState
                title="No recent activity yet"
                description="Start a conversation with the AI Tutor, run code in the Lab, or complete an assessment."
              />
            ) : (
              <div>
                {activity.map((item) => {
                  const Icon = item.icon;
                  return (
                    <div
                      key={item.id}
                      className="surface-row"
                      style={{ cursor: 'pointer' }}
                      onClick={() => onNavigate(item.target)}
                    >
                      <div className="row" style={{ gap: 10, minWidth: 0 }}>
                        <Icon size={14} style={{ color: 'var(--text-tertiary)', flexShrink: 0 }} />
                        <span className="truncate" style={{ fontSize: 13, fontWeight: 500, color: 'var(--text-primary)' }}>{item.title}</span>
                        <Badge>{item.kind}</Badge>
                      </div>
                      <div className="row" style={{ gap: 14, fontSize: 12, color: 'var(--text-secondary)', flexShrink: 0 }}>
                        <span>{item.detail}</span>
                        <span className="tabular" style={{ color: 'var(--text-tertiary)', minWidth: 50, textAlign: 'right' }}>{relativeTime(item.ts)}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </Panel>
        </div>
      )}
    </div>
  );
}
