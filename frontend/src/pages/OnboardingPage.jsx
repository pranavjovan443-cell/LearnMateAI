import React, { useState } from 'react';
import { api, extractError } from '../services/api';

const STYLES = ['visual_hands_on', 'socratic', 'reading', 'assessment_driven', 'mixed'];
const MODES = ['beginner', 'intermediate', 'advanced', 'socratic', 'interview', 'exam_prep', 'practical', 'revision'];
const LANGS = ['python', 'javascript', 'c', 'cpp', 'java', 'sql'];

export function OnboardingPage({ user, onComplete }) {
  const [form, setForm] = useState({
    education_level: user?.education_level || 'Undergraduate',
    course: user?.course || 'Computer Science',
    semester: user?.semester || 'Semester 4',
    target_exam: user?.target_exam || 'End Term Exams',
    career_target: 'Software Engineer',
    learning_style: 'visual_hands_on',
    default_teaching_mode: 'beginner',
    daily_goal_minutes: 60,
    weekly_available_hours: 14,
    preferred_languages: ['python', 'sql', 'cpp'],
    primary_goal: '',
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const toggleLang = (lang) => {
    setForm((prev) => ({
      ...prev,
      preferred_languages: prev.preferred_languages.includes(lang)
        ? prev.preferred_languages.filter((l) => l !== lang)
        : [...prev.preferred_languages, lang],
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      const updated = await api.completeOnboarding(form);
      onComplete(updated);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', padding: '48px 20px' }}>
      <div style={{ maxWidth: 680, margin: '0 auto' }}>
        <div style={{ marginBottom: 20 }}>
          <h1 style={{ fontSize: 22, fontWeight: 600, letterSpacing: '-0.02em' }}>Set up your learning workspace</h1>
          <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginTop: 4 }}>
            This configures your tutor defaults, study planner targets, and initial memory context.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="panel" style={{ padding: 24 }}>
          {error && <div className="banner banner-error" style={{ marginBottom: 16 }}>{error}</div>}

          <div className="stack" style={{ gap: 16 }}>
            <div className="grid-2">
              <div>
                <label className="field-label">Education level</label>
                <select className="select" value={form.education_level} onChange={(e) => setForm({ ...form, education_level: e.target.value })}>
                  <option>High School</option>
                  <option>Undergraduate</option>
                  <option>Graduate / Masters</option>
                  <option>Professional / Self-taught</option>
                </select>
              </div>
              <div>
                <label className="field-label">Program / major</label>
                <input className="input" value={form.course} onChange={(e) => setForm({ ...form, course: e.target.value })} />
              </div>
              <div>
                <label className="field-label">Current semester / stage</label>
                <input className="input" value={form.semester} onChange={(e) => setForm({ ...form, semester: e.target.value })} />
              </div>
              <div>
                <label className="field-label">Target exam / milestone</label>
                <input className="input" value={form.target_exam} onChange={(e) => setForm({ ...form, target_exam: e.target.value })} />
              </div>
              <div>
                <label className="field-label">Career target</label>
                <input className="input" value={form.career_target} onChange={(e) => setForm({ ...form, career_target: e.target.value })} />
              </div>
              <div>
                <label className="field-label">Daily study goal (minutes)</label>
                <input className="input tabular" type="number" min={15} max={480} value={form.daily_goal_minutes} onChange={(e) => setForm({ ...form, daily_goal_minutes: Number(e.target.value) })} />
              </div>
            </div>

            <div className="grid-2">
              <div>
                <label className="field-label">Learning style</label>
                <select className="select" value={form.learning_style} onChange={(e) => setForm({ ...form, learning_style: e.target.value })}>
                  {STYLES.map((s) => <option key={s} value={s}>{s.replaceAll('_', ' ')}</option>)}
                </select>
              </div>
              <div>
                <label className="field-label">Default tutor mode</label>
                <select className="select" value={form.default_teaching_mode} onChange={(e) => setForm({ ...form, default_teaching_mode: e.target.value })}>
                  {MODES.map((m) => <option key={m} value={m}>{m.replaceAll('_', ' ')}</option>)}
                </select>
              </div>
            </div>

            <div>
              <label className="field-label">Preferred programming languages</label>
              <div className="row" style={{ flexWrap: 'wrap', gap: 6 }}>
                {LANGS.map((l) => {
                  const active = form.preferred_languages.includes(l);
                  return (
                    <button
                      key={l}
                      type="button"
                      className={`btn btn-sm ${active ? 'btn-primary' : 'btn-secondary'}`}
                      onClick={() => toggleLang(l)}
                    >
                      {l}
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <label className="field-label">Primary learning goal (optional)</label>
              <input className="input" value={form.primary_goal} onChange={(e) => setForm({ ...form, primary_goal: e.target.value })} placeholder="e.g., Master graph algorithms and SQL optimization before placements" />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', paddingTop: 8, borderTop: '1px solid var(--border)' }}>
              <button type="submit" className="btn btn-primary" disabled={saving}>
                {saving ? 'Saving...' : 'Complete setup'}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
