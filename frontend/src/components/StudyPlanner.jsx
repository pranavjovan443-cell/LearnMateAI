import React, { useState } from 'react';
import { Calendar, Sparkles, CheckCircle, Clock, BookOpen, Check } from 'lucide-react';
import { api } from '../services/api';

export function StudyPlanner() {
  const [title, setTitle] = useState('End Term Exam Mastery');
  const [targetExam, setTargetExam] = useState('End Term Examinations');
  const [targetDate, setTargetDate] = useState('2026-09-15');
  const [dailyHours, setDailyHours] = useState(2.0);
  const [loading, setLoading] = useState(false);
  const [studyPlan, setStudyPlan] = useState({
    id: 1,
    title: 'End Term Exam Mastery',
    target_exam: 'End Term Examinations',
    target_date: '2026-09-15',
    daily_study_hours: 2.0,
    daily_tasks: [
      { day: 1, topic: 'Binary Search Trees & Balancing Mechanics', hours: 2.0, task_type: 'Concept Reading', is_completed: true },
      { day: 2, topic: 'B-Trees, Hashing & Relational Algebra', hours: 2.0, task_type: 'Deep Reading', is_completed: false },
      { day: 3, topic: 'Practice Questions & Flashcard Drill', hours: 2.0, task_type: 'Active Recall', is_completed: false },
      { day: 4, topic: 'Hands-on Coding Problems & Edge Cases', hours: 2.0, task_type: 'Hands-on Coding', is_completed: false },
      { day: 5, topic: 'Full Timed Mock Quiz & Final Revision', hours: 2.0, task_type: 'Exam Simulation', is_completed: false }
    ]
  });

  const handleGenerate = async () => {
    setLoading(true);
    const plan = await api.generateStudyPlan(title, targetExam, targetDate, dailyHours);
    setLoading(false);
    setStudyPlan(plan);
  };

  const toggleTask = (day) => {
    setStudyPlan((prev) => ({
      ...prev,
      daily_tasks: prev.daily_tasks.map((t) =>
        t.day === day ? { ...t, is_completed: !t.is_completed } : t
      )
    }));
  };

  const completedCount = studyPlan?.daily_tasks?.filter((t) => t.is_completed).length || 0;
  const totalCount = studyPlan?.daily_tasks?.length || 1;
  const progressPct = Math.round((completedCount / totalCount) * 100);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', maxWidth: '1000px', margin: '0 auto' }}>
      {/* Generator Header */}
      <div className="card-panel" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '18px' }}>
          <div>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)' }}>
              AI Study Planner & Roadmap
            </h2>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
              Custom multi-day schedule allocating study topics up to your exam date
            </p>
          </div>
          <button onClick={handleGenerate} disabled={loading} className="btn-primary">
            <Sparkles size={16} />
            <span>{loading ? 'Generating Schedule...' : 'Generate New Plan'}</span>
          </button>
        </div>

        {/* Inputs Row */}
        <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr 1fr', gap: '12px' }}>
          <div>
            <label style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 700, display: 'block', marginBottom: '4px' }}>
              Plan Title
            </label>
            <input
              type="text"
              className="form-input"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>
          <div>
            <label style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 700, display: 'block', marginBottom: '4px' }}>
              Target Exam
            </label>
            <input
              type="text"
              className="form-input"
              value={targetExam}
              onChange={(e) => setTargetExam(e.target.value)}
            />
          </div>
          <div>
            <label style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 700, display: 'block', marginBottom: '4px' }}>
              Target Date
            </label>
            <input
              type="date"
              className="form-input"
              value={targetDate}
              onChange={(e) => setTargetDate(e.target.value)}
            />
          </div>
          <div>
            <label style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 700, display: 'block', marginBottom: '4px' }}>
              Daily Hours
            </label>
            <input
              type="number"
              step="0.5"
              className="form-input"
              value={dailyHours}
              onChange={(e) => setDailyHours(Number(e.target.value))}
            />
          </div>
        </div>
      </div>

      {/* Plan Roadmap */}
      {studyPlan && (
        <div className="card-panel" style={{ padding: '28px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Progress Header */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div>
              <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                {studyPlan.title}
              </h3>
              <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                Target: {studyPlan.target_exam} • {studyPlan.target_date} ({studyPlan.daily_study_hours} hrs/day)
              </p>
            </div>

            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--accent-teal)' }}>
                {progressPct}% Completed
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                {completedCount} of {totalCount} Tasks Done
              </div>
            </div>
          </div>

          {/* Progress Bar */}
          <div style={{ height: '8px', width: '100%', background: 'var(--bg-input)', borderRadius: '4px', overflow: 'hidden' }}>
            <div style={{ height: '100%', width: `${progressPct}%`, background: 'var(--primary)', transition: 'width 0.5s ease' }} />
          </div>

          {/* Daily Tasks List */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginTop: '10px' }}>
            {studyPlan.daily_tasks.map((task) => (
              <div
                key={task.day}
                onClick={() => toggleTask(task.day)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '14px 18px',
                  borderRadius: 'var(--radius-md)',
                  background: task.is_completed ? 'var(--badge-green-bg)' : 'var(--bg-input)',
                  border: '1px solid ' + (task.is_completed ? 'var(--badge-green-text)' : 'var(--border-subtle)'),
                  cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
                  <div style={{
                    width: '32px',
                    height: '32px',
                    borderRadius: '50%',
                    background: task.is_completed ? 'var(--badge-green-text)' : 'var(--primary-light)',
                    color: task.is_completed ? '#FFFFFF' : 'var(--primary)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: 800,
                    fontSize: '0.85rem'
                  }}>
                    {task.is_completed ? <Check size={18} /> : task.day}
                  </div>
                  <div>
                    <div style={{ fontSize: '0.92rem', fontWeight: 700, color: 'var(--text-primary)', textDecoration: task.is_completed ? 'line-through' : 'none' }}>
                      Day {task.day}: {task.topic}
                    </div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '2px' }}>
                      {task.hours} Hours • {task.task_type}
                    </div>
                  </div>
                </div>

                <span className={`badge ${task.is_completed ? 'badge-green' : 'badge-amber'}`}>
                  {task.is_completed ? 'Completed' : 'Pending'}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
