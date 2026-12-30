import React, { useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { api, extractError } from '../services/api';
import { Badge, ErrorBanner, PageHeader, Panel, StatCell } from '../components/ui/Primitives';
import { useToast } from '../components/ui/Toast';

export function AdminDashboardPage() {
  const toast = useToast();
  const [overview, setOverview] = useState(null);
  const [users, setUsers] = useState([]);
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState('');

  const load = async () => {
    setError('');
    try {
      const [o, u, l] = await Promise.all([api.adminOverview(), api.adminUsers(), api.adminAuditLogs()]);
      setOverview(o);
      setUsers(u);
      setLogs(l);
    } catch (err) {
      setError(extractError(err));
    }
  };

  useEffect(() => { load(); }, []);

  const updateUser = async (u, patch) => {
    try {
      await api.adminUpdateUser(u.id, { role: patch.role ?? u.role, is_active: patch.is_active ?? u.is_active });
      toast.push('User updated.', 'success');
      load();
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  return (
    <div>
      <PageHeader
        title="Admin Console"
        subtitle="Role-gated platform telemetry, user administration, and security audit logs."
        actions={<button type="button" className="btn btn-secondary btn-sm" onClick={load}><RefreshCw size={13} /> Refresh</button>}
      />

      <ErrorBanner message={error} onRetry={load} />

      {overview && (
        <div className="stack" style={{ gap: 20 }}>
          <div className="panel" style={{ display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0, 1fr))' }}>
            <div style={{ borderRight: '1px solid var(--border)' }}><StatCell label="Total users" value={overview.total_users} hint={`${overview.active_users} active · ${overview.admin_users} admin`} /></div>
            <div style={{ borderRight: '1px solid var(--border)' }}><StatCell label="Conversations / Docs" value={`${overview.total_conversations} / ${overview.total_documents}`} hint="Persisted threads & files" /></div>
            <div style={{ borderRight: '1px solid var(--border)' }}><StatCell label="Quizzes / Code runs" value={`${overview.total_quiz_attempts} / ${overview.total_coding_submissions}`} hint={`${overview.total_interviews} mock interviews`} /></div>
            <div><StatCell label="AI / Cache" value={overview.ai_provider?.provider || 'local'} hint={`Cache: ${overview.cache_backend}`} /></div>
          </div>

          <Panel title="Users" meta={`${users.length}`}>
            <div className="table-wrap">
              <table className="data-table">
                <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Actions</th></tr></thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{u.full_name}</td>
                      <td>{u.email}</td>
                      <td><Badge variant={u.role === 'admin' ? 'accent' : 'default'}>{u.role}</Badge></td>
                      <td><Badge variant={u.is_active ? 'success' : 'error'}>{u.is_active ? 'Active' : 'Disabled'}</Badge></td>
                      <td>
                        <div className="row" style={{ gap: 6 }}>
                          <button type="button" className="btn btn-secondary btn-sm" onClick={() => updateUser(u, { role: u.role === 'admin' ? 'student' : 'admin' })}>Toggle role</button>
                          <button type="button" className="btn btn-danger btn-sm" onClick={() => updateUser(u, { is_active: !u.is_active })}>{u.is_active ? 'Disable' : 'Enable'}</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>

          <Panel title="Audit log" meta={`Latest ${logs.length}`}>
            <div className="table-wrap">
              <table className="data-table">
                <thead><tr><th>Event</th><th>User ID</th><th>Detail</th><th>Status</th><th>Timestamp</th></tr></thead>
                <tbody>
                  {logs.map((l) => (
                    <tr key={l.id}>
                      <td><Badge style={{ fontFamily: 'var(--font-mono)' }}>{l.event_type}</Badge></td>
                      <td className="tabular">{l.user_id ?? '—'}</td>
                      <td style={{ fontSize: 12 }}>{l.detail}</td>
                      <td className="tabular">{l.status_code}</td>
                      <td className="tabular" style={{ fontSize: 12, color: 'var(--text-tertiary)' }}>{String(l.created_at).slice(0, 19).replace('T', ' ')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}
    </div>
  );
}
