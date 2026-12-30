import React, { useEffect, useState } from 'react';
import { Plus, Trash2, CheckCircle2, Circle, RefreshCw, Play, Pause, RotateCcw, Calendar } from 'lucide-react';
import { api, extractError } from '../services/api';
import { Badge, EmptyState, ErrorBanner, PageHeader, Panel, ProgressBar } from '../components/ui/Primitives';
import { useToast } from '../components/ui/Toast';

export function StudyPlannerPage() {
  const toast = useToast();
  const [tasks, setTasks] = useState([]);
  const [schedules, setSchedules] = useState([]);
  const [schedForm, setSchedForm] = useState({ title: 'Weekly Focus Plan', cadence: 'weekly', daily_hours: 2, priority: 'high' });
  const [taskForm, setTaskForm] = useState({ title: '', due_date: new Date().toISOString().slice(0, 10), estimated_minutes: 45, priority: 'medium', task_type: 'Concept Learning' });
  const [error, setError] = useState('');

  const [focusMinutes, setFocusMinutes] = useState(25);
  const [secondsLeft, setSecondsLeft] = useState(25 * 60);
  const [running, setRunning] = useState(false);

  const load = async () => {
    setError('');
    try {
      const [t, s] = await Promise.all([api.listTasks(), api.listSchedules()]);
      setTasks(t);
      setSchedules(s);
    } catch (err) {
      setError(extractError(err));
    }
  };

  useEffect(() => { load(); }, []);

  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          setRunning(false);
          api.logFocusSession(focusMinutes, 'Focus Timer').then(() => {
            toast.push(`Logged ${focusMinutes} focus minutes.`, 'success');
          });
          return focusMinutes * 60;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(id);
  }, [running, focusMinutes]);

  const handleGenSchedule = async (e) => {
    e.preventDefault();
    try {
      const res = await api.generateSchedule(schedForm);
      toast.push(`Created ${res.cadence} schedule (${res.tasks_created} tasks).`, 'success');
      load();
    } catch (err) { toast.push(extractError(err), 'error'); }
  };

  const handleAddTask = async (e) => {
    e.preventDefault();
    if (!taskForm.title.trim()) return;
    try {
      await api.createTask(taskForm);
      setTaskForm({ ...taskForm, title: '' });
      toast.push('Task added.', 'success');
      load();
    } catch (err) { toast.push(extractError(err), 'error'); }
  };

  const toggle = async (id) => {
    try { await api.toggleTask(id); load(); } catch (err) { toast.push(extractError(err), 'error'); }
  };

  const remove = async (id) => {
    try { await api.deleteTask(id); load(); } catch (err) { toast.push(extractError(err), 'error'); }
  };

  const reschedule = async () => {
    try {
      const res = await api.autoReschedule();
      toast.push(res.rescheduled_count > 0 ? `Rescheduled ${res.rescheduled_count} overdue task(s).` : 'No overdue tasks.', 'info');
      load();
    } catch (err) { toast.push(extractError(err), 'error'); }
  };

  const logNow = async () => {
    try {
      const res = await api.logFocusSession(focusMinutes, 'Manual Focus');
      toast.push(`Logged ${res.logged_minutes} min (today: ${res.today_study_minutes} min).`, 'success');
    } catch (err) { toast.push(extractError(err), 'error'); }
  };

  const mm = String(Math.floor(secondsLeft / 60)).padStart(2, '0');
  const ss = String(secondsLeft % 60).padStart(2, '0');
  const doneCount = tasks.filter((t) => t.is_completed).length;

  return (
    <div>
      <PageHeader
        title="Study Planner"
        subtitle="Schedules, deadlines, overdue rescheduling, and distraction-free focus sessions."
        actions={
          <button type="button" className="btn btn-secondary btn-sm" onClick={reschedule}>
            <RefreshCw size={13} /> Reschedule overdue
          </button>
        }
      />

      <ErrorBanner message={error} onRetry={load} />

      <div className="stack" style={{ gap: 20 }}>
        <div className="grid-2" style={{ gridTemplateColumns: '1.4fr 1fr' }}>
          <Panel title="Generate adaptive schedule" meta="Prioritizes weak topics" padded>
            <form onSubmit={handleGenSchedule} className="stack" style={{ gap: 12 }}>
              <div><label className="field-label">Plan title</label><input className="input" required value={schedForm.title} onChange={(e) => setSchedForm({ ...schedForm, title: e.target.value })} /></div>
              <div className="grid-3" style={{ gap: 10 }}>
                <div>
                  <label className="field-label">Cadence</label>
                  <select className="select" value={schedForm.cadence} onChange={(e) => setSchedForm({ ...schedForm, cadence: e.target.value })}>
                    <option value="daily">Daily</option><option value="weekly">Weekly</option><option value="monthly">Monthly</option>
                  </select>
                </div>
                <div><label className="field-label">Hours / day</label><input className="input tabular" type="number" min={0.5} max={12} step={0.5} value={schedForm.daily_hours} onChange={(e) => setSchedForm({ ...schedForm, daily_hours: Number(e.target.value) })} /></div>
                <div>
                  <label className="field-label">Priority</label>
                  <select className="select" value={schedForm.priority} onChange={(e) => setSchedForm({ ...schedForm, priority: e.target.value })}>
                    <option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option>
                  </select>
                </div>
              </div>
              <div className="row-between">
                <span style={{ fontSize: 12, color: 'var(--text-tertiary)' }}>{schedules.length} active schedule(s)</span>
                <button type="submit" className="btn btn-primary">Generate schedule</button>
              </div>
            </form>
          </Panel>

          <Panel title="Focus Mode" meta="Pomodoro timer" padded>
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 14, padding: '6px 0' }}>
              <div className="mono tabular" style={{ fontSize: 36, fontWeight: 600, letterSpacing: '0.02em', color: 'var(--text-primary)' }}>
                {mm}:{ss}
              </div>
              <div className="segmented">
                {[15, 25, 45].map((m) => (
                  <button key={m} type="button" className={focusMinutes === m ? 'active' : ''} onClick={() => { setRunning(false); setFocusMinutes(m); setSecondsLeft(m * 60); }}>
                    {m}m
                  </button>
                ))}
              </div>
              <div className="row" style={{ gap: 6 }}>
                <button type="button" className="btn btn-primary btn-sm" onClick={() => setRunning((r) => !r)}>
                  {running ? <><Pause size={12} /> Pause</> : <><Play size={12} /> Start</>}
                </button>
                <button type="button" className="btn btn-secondary btn-icon btn-sm" onClick={() => { setRunning(false); setSecondsLeft(focusMinutes * 60); }} aria-label="Reset timer">
                  <RotateCcw size={12} />
                </button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={logNow}>Log now</button>
              </div>
            </div>
          </Panel>
        </div>

        <Panel
          title="Tasks"
          meta={`${doneCount}/${tasks.length} completed`}
          actions={<div style={{ width: 120 }}><ProgressBar value={tasks.length ? (doneCount / tasks.length) * 100 : 0} tone="success" /></div>}
        >
          <form onSubmit={handleAddTask} style={{ display: 'grid', gridTemplateColumns: '2fr 140px 84px 160px auto', gap: 8, padding: '12px 16px', borderBottom: '1px solid var(--border)' }}>
            <input className="input" required value={taskForm.title} onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })} placeholder="Add study task..." />
            <input className="input" type="date" value={taskForm.due_date} onChange={(e) => setTaskForm({ ...taskForm, due_date: e.target.value })} />
            <input className="input tabular" type="number" min={10} max={240} value={taskForm.estimated_minutes} onChange={(e) => setTaskForm({ ...taskForm, estimated_minutes: Number(e.target.value) })} />
            <select className="select" value={taskForm.task_type} onChange={(e) => setTaskForm({ ...taskForm, task_type: e.target.value })}>
              <option>Concept Learning</option><option>Active Recall</option><option>Hands-on Practice</option><option>Mock Quiz</option><option>Revision</option>
            </select>
            <button type="submit" className="btn btn-primary"><Plus size={14} /> Add</button>
          </form>

          {tasks.length === 0 ? (
            <EmptyState icon={Calendar} title="No study tasks" description="Add a task above or generate an adaptive schedule." />
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead><tr><th style={{ width: 32 }} /><th>Task</th><th>Type</th><th>Due</th><th>Duration</th><th>Priority</th><th style={{ width: 40 }} /></tr></thead>
                <tbody>
                  {tasks.map((t) => (
                    <tr key={t.id}>
                      <td>
                        <button type="button" onClick={() => toggle(t.id)} style={{ background: 'none', border: 'none', cursor: 'pointer', display: 'flex', color: t.is_completed ? 'var(--success)' : 'var(--text-tertiary)' }}>
                          {t.is_completed ? <CheckCircle2 size={15} /> : <Circle size={15} />}
                        </button>
                      </td>
                      <td style={{ color: t.is_completed ? 'var(--text-tertiary)' : 'var(--text-primary)', textDecoration: t.is_completed ? 'line-through' : 'none', fontWeight: 500 }}>
                        {t.title}
                        {t.reschedule_count > 0 && <span style={{ fontSize: 11, color: 'var(--text-tertiary)', marginLeft: 6 }}>(moved {t.reschedule_count}x)</span>}
                      </td>
                      <td>{t.task_type}</td>
                      <td className="tabular">{t.due_date}</td>
                      <td className="tabular">{t.estimated_minutes}m</td>
                      <td><Badge variant={t.priority === 'high' ? 'error' : t.priority === 'medium' ? 'warning' : 'default'}>{t.priority}</Badge></td>
                      <td>
                        <button type="button" className="btn btn-ghost btn-icon btn-sm" onClick={() => remove(t.id)} aria-label="Delete task"><Trash2 size={13} /></button>
                      </td>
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
