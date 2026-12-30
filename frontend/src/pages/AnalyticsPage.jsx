import React, { useEffect, useState } from 'react';
import { api, extractError } from '../services/api';
import { Badge, EmptyState, ErrorBanner, PageHeader, Panel, ProgressBar, SkeletonRows, StatCell } from '../components/ui/Primitives';
import { BarChart, LineChart } from '../components/ui/Charts';

export function AnalyticsPage() {
  const [ov, setOv] = useState(null);
  const [mastery, setMastery] = useState(null);
  const [dna, setDna] = useState(null);
  const [assessments, setAssessments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [dash, m, d, a] = await Promise.all([
        api.dashboardOverview(),
        api.getMastery(),
        api.getLearningDna(),
        api.listAssessments(),
      ]);
      setOv(dash);
      setMastery(m);
      setDna(d);
      setAssessments(a);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const scoreTrend = [...assessments]
    .reverse()
    .slice(-10)
    .map((a, i) => ({ label: `#${i + 1}`, value: Math.round(a.percentage || 0) }));

  const subjectBars = (ov?.subject_progress || [])
    .slice(0, 8)
    .map((s) => ({ label: s.code || s.title.slice(0, 6), value: Math.round(s.mastery_percentage || 0) }));

  return (
    <div>
      <PageHeader
        title="Learning Analytics"
        subtitle="Measured mastery, weekly study trends, subject performance, and assessment history."
      />

      <ErrorBanner message={error} onRetry={load} />

      {loading ? (
        <div className="panel"><SkeletonRows rows={6} /></div>
      ) : (
        <div className="stack" style={{ gap: 20 }}>
          {/* Top Metric Strip */}
          <div className="panel" style={{ display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0, 1fr))' }}>
            <div style={{ borderRight: '1px solid var(--border)' }}>
              <StatCell label="Overall mastery" value={mastery?.has_measured_data ? `${mastery.overall_mastery_score}%` : '—'} hint={mastery?.has_measured_data ? 'Weighted score' : 'Unmeasured'} />
            </div>
            <div style={{ borderRight: '1px solid var(--border)' }}>
              <StatCell label="Study streak" value={`${ov?.streak_days || 0}d`} hint={`${ov?.today_study_minutes || 0}m logged today`} />
            </div>
            <div style={{ borderRight: '1px solid var(--border)' }}>
              <StatCell label="Velocity" value={`${dna?.velocity_minutes_per_active_day || 0}m`} hint="Avg per active day" />
            </div>
            <div>
              <StatCell label="Next difficulty" value={dna?.recommended_next_difficulty || 'Medium'} hint={`Style: ${(dna?.inferred_learning_style || 'mixed').replaceAll('_', ' ')}`} />
            </div>
          </div>

          {/* Line + Bar Charts */}
          <div className="grid-2">
            <Panel title="Weekly study trend" meta="Minutes per day" padded>
              <BarChart
                data={(ov?.activity_trend || []).map((d) => ({ label: d.label, value: d.study_minutes }))}
                unit=" min"
                height={186}
              />
            </Panel>
            <Panel title="Assessment score trend" meta="Last 10 graded assessments" padded>
              <LineChart data={scoreTrend} maxY={100} unit="%" height={186} />
            </Panel>
          </div>

          {/* Subject Mastery + Formula Breakdown */}
          <div className="grid-2">
            <Panel title="Subject mastery" meta="Avg across topic records" padded>
              <BarChart data={subjectBars} unit="%" height={186} color="var(--success)" />
            </Panel>

            <Panel title="Transparent mastery formula" meta="No arbitrary scores" padded>
              <p style={{ fontSize: 12, color: 'var(--text-secondary)', marginBottom: 14, lineHeight: 1.5 }}>
                {mastery?.formula_explanation}
              </p>
              <div className="stack" style={{ gap: 10 }}>
                {Object.entries(mastery?.components || {}).map(([k, v]) => (
                  <div key={k}>
                    <div className="row-between" style={{ fontSize: 12.5, marginBottom: 4 }}>
                      <span style={{ color: 'var(--text-primary)', textTransform: 'capitalize' }}>
                        {k.replaceAll('_', ' ')} <span style={{ color: 'var(--text-tertiary)' }}>({Math.round(v.weight * 100)}%)</span>
                      </span>
                      <span className="tabular" style={{ color: v.measured ? 'var(--text-primary)' : 'var(--text-tertiary)' }}>
                        {v.measured ? `${v.score}%` : 'Unmeasured'}
                      </span>
                    </div>
                    <ProgressBar value={v.measured ? v.score : 0} tone={v.measured && v.score >= 75 ? 'success' : 'accent'} />
                    <div style={{ fontSize: 11, color: 'var(--text-tertiary)', marginTop: 2 }}>{v.evidence}</div>
                  </div>
                ))}
              </div>
            </Panel>
          </div>

          {/* Assessment History Table */}
          <Panel title="Assessment history" meta={`${assessments.length} record(s)`}>
            {assessments.length === 0 ? (
              <EmptyState title="No assessments recorded" description="Take a quiz, submit a coding solution, or finish a mock interview to populate history." />
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead><tr><th>Type</th><th>Topic</th><th>Score</th><th>Difficulty</th><th>Summary</th></tr></thead>
                  <tbody>
                    {assessments.map((a) => (
                      <tr key={a.id}>
                        <td><Badge>{a.assessment_type}</Badge></td>
                        <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{a.topic_name}</td>
                        <td className="tabular">
                          <Badge variant={a.percentage >= 75 ? 'success' : a.percentage >= 50 ? 'warning' : 'error'}>
                            {a.percentage}%
                          </Badge>
                        </td>
                        <td>{a.difficulty}</td>
                        <td style={{ fontSize: 12 }}>{a.feedback_summary?.slice(0, 100)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
        </div>
      )}
    </div>
  );
}
