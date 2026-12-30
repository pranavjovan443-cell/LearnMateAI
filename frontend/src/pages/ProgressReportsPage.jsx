import React, { useEffect, useState } from 'react';
import { Download } from 'lucide-react';
import { api, extractError } from '../services/api';
import { Badge, EmptyState, ErrorBanner, PageHeader, Panel, SkeletonRows } from '../components/ui/Primitives';

export function ProgressReportsPage() {
  const [ov, setOv] = useState(null);
  const [dna, setDna] = useState(null);
  const [assessments, setAssessments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([api.dashboardOverview(), api.getLearningDna(), api.listAssessments()])
      .then(([d, l, a]) => { setOv(d); setDna(l); setAssessments(a); })
      .catch((err) => setError(extractError(err)))
      .finally(() => setLoading(false));
  }, []);

  const exportCsv = () => {
    const header = ['Type', 'Topic', 'Score %', 'Difficulty', 'Summary'];
    const rows = assessments.map((a) => [a.assessment_type, a.topic_name, a.percentage, a.difficulty, (a.feedback_summary || '').replaceAll('"', '""')]);
    const csv = [header, ...rows].map((r) => r.map((v) => `"${v}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `learnmate-report-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div>
      <PageHeader
        title="Progress Reports"
        subtitle="Exportable performance summary compiled directly from your persisted records."
        actions={
          <button type="button" className="btn btn-secondary btn-sm" onClick={exportCsv} disabled={!assessments.length}>
            <Download size={13} /> Export CSV
          </button>
        }
      />

      <ErrorBanner message={error} />

      {loading ? (
        <div className="panel"><SkeletonRows rows={5} /></div>
      ) : (
        <div className="stack" style={{ gap: 20 }}>
          <Panel title="Summary metrics">
            <div className="table-wrap">
              <table className="data-table">
                <thead><tr><th>Metric</th><th>Measured Value</th><th>Source</th></tr></thead>
                <tbody>
                  <tr><td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>Overall mastery</td><td className="tabular">{ov?.mastery_summary?.has_measured_data ? `${ov.mastery_summary.overall_mastery_score}%` : 'Unmeasured'}</td><td>Weighted formula (quizzes, coding, lessons, cards)</td></tr>
                  <tr><td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>Tutor conversations</td><td className="tabular">{dna?.observed_interactions?.conversations || 0}</td><td>Persisted conversation history</td></tr>
                  <tr><td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>Total study time</td><td className="tabular">{dna?.observed_interactions?.total_study_minutes || 0} min</td><td>Logged activity across {dna?.observed_interactions?.active_study_days || 0} active day(s)</td></tr>
                  <tr><td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>Quiz attempts</td><td className="tabular">{dna?.observed_interactions?.quiz_attempts || 0}</td><td>Graded assessments table</td></tr>
                  <tr><td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>Coding submissions</td><td className="tabular">{dna?.observed_interactions?.coding_submissions || 0}</td><td>Sandboxed code lab executions</td></tr>
                  <tr><td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>Observed learning style</td><td><Badge>{(dna?.inferred_learning_style || 'mixed').replaceAll('_', ' ')}</Badge></td><td>Inferred from interaction distribution</td></tr>
                </tbody>
              </table>
            </div>
          </Panel>

          <Panel title="Weak topics & focus recommendations">
            {(ov?.weak_topics || []).length === 0 ? (
              <EmptyState title="No weak topics recorded" description="Complete assessments to detect weak areas automatically." />
            ) : (
              <table className="data-table">
                <thead><tr><th>Topic</th><th>Subject</th><th>Mastery</th><th>Attempts</th></tr></thead>
                <tbody>
                  {ov.weak_topics.map((wt) => (
                    <tr key={wt.id}>
                      <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{wt.title}</td>
                      <td>{wt.subject}</td>
                      <td><Badge variant="warning">{wt.mastery_level}%</Badge></td>
                      <td className="tabular">{wt.attempts_count || 0}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Panel>
        </div>
      )}
    </div>
  );
}
