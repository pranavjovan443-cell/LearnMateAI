import React, { useEffect, useState } from 'react';
import { Trash2, Save, LogOut } from 'lucide-react';
import { api, extractError } from '../services/api';
import { Badge, EmptyState, ErrorBanner, PageHeader, Panel } from '../components/ui/Primitives';
import { useToast } from '../components/ui/Toast';

export function ProfileSettingsPage({ user, onUserUpdated, onLogout }) {
  const toast = useToast();
  const [profile, setProfile] = useState({
    full_name: '', education_level: '', course: '', semester: '', target_exam: '',
    daily_goal_minutes: 60, bio: '', institution: '', career_target: '', resume_text: '',
  });
  const [prefs, setPrefs] = useState({
    default_teaching_mode: 'beginner', learning_style: 'visual_hands_on',
    preferred_pace: 'moderate', daily_reminder_time: '19:00', voice_enabled: true,
    focus_pomodoro_minutes: 25,
  });
  const [sessions, setSessions] = useState([]);
  const [memories, setMemories] = useState([]);
  const [error, setError] = useState('');

  const load = async () => {
    setError('');
    try {
      const [me, sess, mems] = await Promise.all([api.me(), api.listSessions(), api.listMemories()]);
      setProfile({
        full_name: me.full_name || '',
        education_level: me.education_level || '',
        course: me.course || '',
        semester: me.semester || '',
        target_exam: me.target_exam || '',
        daily_goal_minutes: me.daily_goal_minutes || 60,
        bio: me.profile?.bio || '',
        institution: me.profile?.institution || '',
        career_target: me.profile?.career_target || '',
        resume_text: me.profile?.resume_text || '',
      });
      setPrefs(me.preferences || prefs);
      setSessions(sess);
      setMemories(mems);
      onUserUpdated(me);
    } catch (err) {
      setError(extractError(err));
    }
  };

  useEffect(() => { load(); }, []);

  const save = async (e) => {
    e.preventDefault();
    try {
      const me = await api.updateProfile(profile);
      await api.updatePreferences(prefs);
      onUserUpdated(me);
      toast.push('Settings saved.', 'success');
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const revoke = async (id) => {
    try {
      await api.revokeSession(id);
      setSessions(await api.listSessions());
      toast.push('Session revoked.', 'info');
    } catch (err) { toast.push(extractError(err), 'error'); }
  };

  const removeMem = async (id) => {
    try {
      await api.deleteMemory(id);
      setMemories((prev) => prev.filter((m) => m.id !== id));
    } catch (err) { toast.push(extractError(err), 'error'); }
  };

  return (
    <div>
      <PageHeader
        title="Settings"
        subtitle={`${user?.email} · Role: ${user?.role}`}
        actions={<button type="button" className="btn btn-danger btn-sm" onClick={onLogout}><LogOut size={13} /> Sign out</button>}
      />

      <ErrorBanner message={error} onRetry={load} />

      <div className="stack" style={{ gap: 20 }}>
        <Panel title="Profile & Preferences" padded>
          <form onSubmit={save} className="stack" style={{ gap: 14 }}>
            <div className="grid-3">
              <div><label className="field-label">Full name</label><input className="input" value={profile.full_name} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} /></div>
              <div><label className="field-label">Program / course</label><input className="input" value={profile.course} onChange={(e) => setProfile({ ...profile, course: e.target.value })} /></div>
              <div><label className="field-label">Semester</label><input className="input" value={profile.semester} onChange={(e) => setProfile({ ...profile, semester: e.target.value })} /></div>
              <div><label className="field-label">Target exam</label><input className="input" value={profile.target_exam} onChange={(e) => setProfile({ ...profile, target_exam: e.target.value })} /></div>
              <div><label className="field-label">Career target</label><input className="input" value={profile.career_target} onChange={(e) => setProfile({ ...profile, career_target: e.target.value })} /></div>
              <div><label className="field-label">Daily goal (minutes)</label><input className="input tabular" type="number" value={profile.daily_goal_minutes} onChange={(e) => setProfile({ ...profile, daily_goal_minutes: Number(e.target.value) })} /></div>
              <div>
                <label className="field-label">Default teaching mode</label>
                <select className="select" value={prefs.default_teaching_mode} onChange={(e) => setPrefs({ ...prefs, default_teaching_mode: e.target.value })}>
                  {['beginner', 'practical', 'advanced', 'interview', 'revision', 'socratic', 'exam_prep'].map((m) => <option key={m} value={m}>{m}</option>)}
                </select>
              </div>
              <div><label className="field-label">Daily reminder</label><input className="input" type="time" value={prefs.daily_reminder_time} onChange={(e) => setPrefs({ ...prefs, daily_reminder_time: e.target.value })} /></div>
              <div><label className="field-label">Pomodoro duration (min)</label><input className="input tabular" type="number" value={prefs.focus_pomodoro_minutes} onChange={(e) => setPrefs({ ...prefs, focus_pomodoro_minutes: Number(e.target.value) })} /></div>
            </div>
            <div>
              <label className="field-label">Resume summary (used in resume-based mock interviews)</label>
              <textarea className="textarea" rows={3} value={profile.resume_text} onChange={(e) => setProfile({ ...profile, resume_text: e.target.value })} placeholder="Projects, skills, internships..." />
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
              <button type="submit" className="btn btn-primary"><Save size={13} /> Save changes</button>
            </div>
          </form>
        </Panel>

        <div className="grid-2">
          <Panel title="Active sessions" meta={`${sessions.length}`}>
            {sessions.length === 0 ? (
              <EmptyState title="No sessions recorded" />
            ) : (
              <table className="data-table">
                <thead><tr><th>Device</th><th>Status</th><th style={{ width: 80 }} /></tr></thead>
                <tbody>
                  {sessions.map((s) => (
                    <tr key={s.id}>
                      <td>
                        <div className="truncate" style={{ maxWidth: 220, color: 'var(--text-primary)' }}>{s.user_agent}</div>
                        <div style={{ fontSize: 11, color: 'var(--text-tertiary)' }}>{s.ip_address || 'local'}</div>
                      </td>
                      <td><Badge variant={s.is_revoked ? 'default' : 'success'}>{s.is_revoked ? 'Revoked' : 'Active'}</Badge></td>
                      <td>
                        {!s.is_revoked && (
                          <button type="button" className="btn btn-danger btn-sm" onClick={() => revoke(s.id)}>Revoke</button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Panel>

          <Panel title="AI long-term memories" meta={`${memories.length}`}>
            {memories.length === 0 ? (
              <EmptyState title="No memories stored" description="Share a goal, preference, or confusing concept with the AI Tutor to store it." />
            ) : (
              <div style={{ maxHeight: 300, overflowY: 'auto' }}>
                {memories.map((m) => (
                  <div key={m.id} className="surface-row" style={{ alignItems: 'flex-start' }}>
                    <div style={{ minWidth: 0, flex: 1 }}>
                      <div className="row" style={{ gap: 6, marginBottom: 3 }}>
                        <Badge>{m.memory_type}</Badge>
                        <span style={{ fontSize: 12.5, fontWeight: 500, color: 'var(--text-primary)' }}>{m.topic_name}</span>
                      </div>
                      <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{m.content}</div>
                    </div>
                    <button type="button" className="btn btn-ghost btn-icon btn-sm" onClick={() => removeMem(m.id)} aria-label="Delete memory"><Trash2 size={13} /></button>
                  </div>
                ))}
              </div>
            )}
          </Panel>
        </div>
      </div>
    </div>
  );
}
