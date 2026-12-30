import React from 'react';
import { 
  Clock, 
  CheckCircle, 
  AlertTriangle, 
  ArrowRight, 
  MessageSquare, 
  Upload, 
  HelpCircle, 
  Layers, 
  Calendar, 
  Code2, 
  BookOpen, 
  Zap,
  Plus
} from 'lucide-react';

export function Dashboard({ overview, subjects = [], activeSubject, onNavigate, onOpenSubjectsModal }) {
  const userName = overview?.user_name || "Alex Rivera";
  const streakDays = overview?.streak_days || 7;
  const todayMinutes = overview?.today_study_minutes || 45;
  const solvedCount = overview?.questions_solved || 12;
  const accuracy = overview?.overall_accuracy || 88.5;
  const continueCard = overview?.continue_learning;
  const weakTopics = overview?.weak_topics || [];
  const upcomingTasks = overview?.upcoming_tasks || [];

  // Use dynamic user subjects if available
  const displaySubjects = subjects.length > 0 ? subjects : (overview?.subject_progress || []);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '28px', maxWidth: '1200px', margin: '0 auto' }}>
      
      {/* 1. Personal Greeting Banner */}
      <div className="card-panel" style={{
        background: 'linear-gradient(135deg, var(--bg-card) 0%, var(--primary-light) 100%)',
        border: '1px solid var(--border-subtle)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '28px 32px'
      }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
            <span style={{ fontSize: '1.25rem' }}>👋</span>
            <h1 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-primary)' }}>
              Good evening, {userName.split(' ')[0]}!
            </h1>
          </div>
          <p style={{ fontSize: '0.88rem', color: 'var(--text-muted)' }}>
            Ready to continue learning? You are on a <strong style={{ color: 'var(--primary)' }}>{streakDays}-day study streak</strong>.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '12px' }}>
          <button onClick={() => onNavigate('chat')} className="btn-primary">
            <MessageSquare size={16} /> Ask AI Tutor
          </button>
          <button onClick={() => onNavigate('documents')} className="btn-secondary">
            <Upload size={16} /> Upload Notes
          </button>
        </div>
      </div>

      {/* 2. Quick Action Shortcut Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: '14px' }}>
        {[
          { id: 'chat', label: 'AI Tutor', icon: MessageSquare, color: 'var(--primary)' },
          { id: 'documents', label: 'Notes Hub', icon: Upload, color: 'var(--accent-teal)' },
          { id: 'quizzes', label: 'Generate Quiz', icon: HelpCircle, color: 'var(--accent-amber)' },
          { id: 'flashcards', label: 'Flashcards', icon: Layers, color: '#8B5CF6' },
          { id: 'planner', label: 'Study Plan', icon: Calendar, color: '#EC4899' },
          { id: 'coding', label: 'Coding Arena', icon: Code2, color: '#10B981' }
        ].map((act) => {
          const Icon = act.icon;
          return (
            <button
              key={act.id}
              onClick={() => onNavigate(act.id)}
              className="card-panel card-panel-hover"
              style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '10px',
                padding: '16px 10px',
                border: '1px solid var(--border-subtle)',
                cursor: 'pointer',
                textAlign: 'center'
              }}
            >
              <div style={{ width: '38px', height: '38px', borderRadius: '10px', background: 'var(--bg-input)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Icon size={20} color={act.color} />
              </div>
              <span style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--text-primary)' }}>{act.label}</span>
            </button>
          );
        })}
      </div>

      {/* 3. Continue Learning & Real Analytics Row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: '24px' }}>
        
        {/* Continue Learning Card */}
        <div className="card-panel" style={{ display: 'flex', flexDirection: 'column', justifyBetween: 'space-between', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--primary)', letterSpacing: '0.5px' }}>
              📌 Continue Learning
            </span>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Last Active Today</span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            <div style={{ width: '48px', height: '48px', borderRadius: 'var(--radius-md)', background: 'var(--primary-light)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <BookOpen size={24} />
            </div>
            <div>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                {continueCard?.title || "Doubt Session: Binary Search Trees & Balancing"}
              </h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: '2px' }}>
                {continueCard?.subtitle || "Level: Intermediate • Data Structures & Algorithms"}
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', paddingTop: '12px', borderTop: '1px solid var(--border-subtle)' }}>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
              Progress: <strong style={{ color: 'var(--text-primary)' }}>80% Mastered</strong>
            </div>
            <button onClick={() => onNavigate('chat')} className="btn-primary" style={{ padding: '8px 16px', fontSize: '0.82rem' }}>
              Resume Session <ArrowRight size={14} />
            </button>
          </div>
        </div>

        {/* Real Progress Metrics Summary */}
        <div className="card-panel" style={{ display: 'flex', flexDirection: 'column', gap: '14px', justifyContent: 'center' }}>
          <div style={{ fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--text-muted)', letterSpacing: '0.5px' }}>
            📊 Today's Learning Metrics
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            <div style={{ background: 'var(--bg-input)', padding: '12px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                <Clock size={14} color="var(--primary)" /> Study Time
              </div>
              <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)', marginTop: '4px' }}>
                {todayMinutes} mins
              </div>
            </div>

            <div style={{ background: 'var(--bg-input)', padding: '12px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                <CheckCircle size={14} color="var(--accent-teal)" /> Solved
              </div>
              <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)', marginTop: '4px' }}>
                {solvedCount} Qs
              </div>
            </div>
          </div>

          <div style={{ background: 'var(--badge-green-bg)', padding: '10px 14px', borderRadius: 'var(--radius-sm)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--badge-green-text)' }}>Quiz Accuracy Rate</span>
            <span style={{ fontSize: '0.95rem', fontWeight: 800, color: 'var(--badge-green-text)' }}>{accuracy}%</span>
          </div>
        </div>
      </div>

      {/* 4. Subject Progress & Weak Topics Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
        
        {/* Subject Progress Panel */}
        <div className="card-panel" style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
              Curriculum Subjects Mastery
            </h3>
            <button onClick={onOpenSubjectsModal} className="btn-secondary" style={{ padding: '4px 10px', fontSize: '0.78rem' }}>
              <Plus size={14} /> Add Subject
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {displaySubjects.map((sub) => {
              const mastery = sub.mastery_percentage || 75.0;
              return (
                <div key={sub.id} style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', fontWeight: 700 }}>
                    <span style={{ color: 'var(--text-primary)' }}>{sub.title} {sub.code ? `(${sub.code})` : ''}</span>
                    <span style={{ color: sub.color || 'var(--primary)' }}>{mastery}%</span>
                  </div>
                  <div style={{ height: '8px', width: '100%', background: 'var(--bg-input)', borderRadius: '4px', overflow: 'hidden' }}>
                    <div style={{ height: '100%', width: `${mastery}%`, background: sub.color || 'var(--primary)', borderRadius: '4px' }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Weak Topics & AI Practice Recommendations */}
        <div className="card-panel" style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <AlertTriangle size={18} color="var(--badge-red-text)" />
              <h3 style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                Weak Areas Needing Review
              </h3>
            </div>
            <span className="badge badge-amber">Targeted Revision</span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {weakTopics.map((wt) => (
              <div key={wt.id} style={{ background: 'var(--bg-input)', padding: '12px 14px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <div>
                  <div style={{ fontWeight: 700, fontSize: '0.85rem', color: 'var(--text-primary)' }}>{wt.title}</div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{wt.subject} • Mastery: {wt.mastery_level}%</div>
                </div>
                <button onClick={() => onNavigate('quizzes')} className="btn-secondary" style={{ padding: '6px 12px', fontSize: '0.75rem' }}>
                  Practice <Zap size={12} />
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* 5. Upcoming Study Tasks Timeline */}
      <div className="card-panel" style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
            Upcoming Study Tasks & Goals
          </h3>
          <button onClick={() => onNavigate('planner')} style={{ background: 'none', border: 'none', color: 'var(--primary)', fontWeight: 700, fontSize: '0.78rem', cursor: 'pointer' }}>
            View Full Study Plan
          </button>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '14px' }}>
          {upcomingTasks.map((t, idx) => (
            <div key={idx} style={{ background: 'var(--bg-input)', padding: '14px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)', display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="badge badge-green">Day {t.day}</span>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{t.hours} hrs</span>
              </div>
              <div style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-primary)' }}>{t.topic}</div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Type: {t.task_type}</div>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
