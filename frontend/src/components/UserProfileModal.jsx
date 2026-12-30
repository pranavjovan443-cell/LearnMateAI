import React, { useState } from 'react';
import { X, Save, User, GraduationCap, Target, Clock, CheckCircle } from 'lucide-react';
import { api } from '../services/api';

export function UserProfileModal({ isOpen, onClose, user, onProfileUpdated }) {
  const [fullName, setFullName] = useState(user?.full_name || 'Alex Rivera');
  const [educationLevel, setEducationLevel] = useState(user?.education_level || 'Undergraduate');
  const [course, setCourse] = useState(user?.course || 'Computer Science');
  const [semester, setSemester] = useState(user?.semester || 'Semester 4');
  const [targetExam, setTargetExam] = useState(user?.target_exam || 'End Term Examinations');
  const [dailyGoal, setDailyGoal] = useState(user?.daily_goal_minutes || 60);

  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState(false);

  if (!isOpen) return null;

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await api.updateProfile({
        full_name: fullName,
        education_level: educationLevel,
        course: course,
        semester: semester,
        target_exam: targetExam,
        daily_goal_minutes: parseInt(dailyGoal, 10)
      });
      setSuccess(true);
      setTimeout(() => setSuccess(false), 2000);
      if (onProfileUpdated) onProfileUpdated(updated);
    } catch (err) {
      console.error("Failed to update profile", err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-overlay">
      <div className="card-panel" style={{ width: '480px', maxWidth: '92vw', position: 'relative' }}>
        <button
          onClick={onClose}
          style={{ position: 'absolute', top: '16px', right: '16px', background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}
        >
          <X size={20} />
        </button>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '20px' }}>
          <div style={{
            width: '44px', height: '44px', borderRadius: '50%', background: 'var(--primary-light)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center'
          }}>
            <User size={24} />
          </div>
          <div>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)' }}>
              Student Profile & Preferences
            </h2>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
              Customize your learning parameters & study targets
            </p>
          </div>
        </div>

        {success && (
          <div style={{
            background: 'var(--badge-green-bg)', color: 'var(--badge-green-text)', padding: '10px 14px', borderRadius: 'var(--radius-sm)', fontSize: '0.82rem', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px'
          }}>
            <CheckCircle size={16} />
            <span>Profile successfully saved!</span>
          </div>
        )}

        <form onSubmit={handleSave} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div>
            <label style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '4px', display: 'block' }}>
              Full Name
            </label>
            <input
              type="text"
              className="form-input"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            <div>
              <label style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '4px', display: 'block' }}>
                Education Level
              </label>
              <select
                className="form-input"
                value={educationLevel}
                onChange={(e) => setEducationLevel(e.target.value)}
              >
                <option value="High School">High School</option>
                <option value="Undergraduate">Undergraduate</option>
                <option value="Postgraduate">Postgraduate</option>
                <option value="Competitive Exams">Competitive Exams</option>
              </select>
            </div>

            <div>
              <label style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '4px', display: 'block' }}>
                Semester / Year
              </label>
              <input
                type="text"
                className="form-input"
                value={semester}
                onChange={(e) => setSemester(e.target.value)}
              />
            </div>
          </div>

          <div>
            <label style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '4px', display: 'block' }}>
              Course / Major
            </label>
            <input
              type="text"
              className="form-input"
              value={course}
              onChange={(e) => setCourse(e.target.value)}
            />
          </div>

          <div>
            <label style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '4px', display: 'block' }}>
              Target Examination
            </label>
            <input
              type="text"
              className="form-input"
              value={targetExam}
              onChange={(e) => setTargetExam(e.target.value)}
            />
          </div>

          <div>
            <label style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '4px', display: 'block' }}>
              Daily Study Goal (Minutes)
            </label>
            <input
              type="number"
              min="15"
              max="600"
              className="form-input"
              value={dailyGoal}
              onChange={(e) => setDailyGoal(e.target.value)}
            />
          </div>

          <button type="submit" className="btn-primary" disabled={saving} style={{ width: '100%', justifyContent: 'center', marginTop: '10px' }}>
            <Save size={18} />
            {saving ? 'Saving...' : 'Save Profile Changes'}
          </button>
        </form>
      </div>
    </div>
  );
}
