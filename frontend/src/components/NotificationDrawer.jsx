import React from 'react';
import { Bell, X, Flame, Target, BookOpen, AlertTriangle } from 'lucide-react';

export function NotificationDrawer({ isOpen, onClose, streakDays = 7, targetExam = "End Term Examinations" }) {
  if (!isOpen) return null;

  const notifications = [
    {
      id: 1,
      icon: <Flame size={18} color="#F59E0B" />,
      title: `${streakDays}-Day Learning Streak Active!`,
      time: "10m ago",
      desc: "Complete 1 quiz or doubt session today to keep your study streak alive!"
    },
    {
      id: 2,
      icon: <Target size={18} color="#4F46E5" />,
      title: `${targetExam} Countdown`,
      time: "2h ago",
      desc: "Your exam is approaching. 4 study plan tasks are recommended for today."
    },
    {
      id: 3,
      icon: <AlertTriangle size={18} color="#EF4444" />,
      title: "Weak Topic Recommendation",
      time: "1d ago",
      desc: "Your mastery in Recursion & Dynamic Programming is 35%. Take a 5-min practice drill."
    }
  ];

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        right: 0,
        bottom: 0,
        width: '360px',
        maxWidth: '90vw',
        background: 'var(--bg-card)',
        borderLeft: '1px solid var(--border-subtle)',
        boxShadow: 'var(--shadow-lg)',
        zIndex: 1100,
        display: 'flex',
        flexDirection: 'column',
        padding: '20px'
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', paddingBottom: '14px', borderBottom: '1px solid var(--border-subtle)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Bell size={20} color="var(--primary)" />
          <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
            Notifications
          </h3>
        </div>
        <button onClick={onClose} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
          <X size={20} />
        </button>
      </div>

      <div style={{ flex: 1, overflowY: 'auto', paddingTop: '16px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
        {notifications.map(n => (
          <div
            key={n.id}
            style={{
              padding: '14px',
              borderRadius: 'var(--radius-md)',
              background: 'var(--bg-input)',
              border: '1px solid var(--border-subtle)',
              display: 'flex',
              gap: '12px'
            }}
          >
            <div style={{ marginTop: '2px' }}>{n.icon}</div>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-primary)' }}>{n.title}</span>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{n.time}</span>
              </div>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '4px' }}>
                {n.desc}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
