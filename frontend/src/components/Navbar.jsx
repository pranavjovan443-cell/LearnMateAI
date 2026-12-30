import React from 'react';
import { Search, Bell, Sun, Moon, User, Flame, BookOpen, Plus } from 'lucide-react';

export function Navbar({
  user,
  theme,
  subjects = [],
  activeSubject,
  onSelectSubject,
  onOpenSubjectsModal,
  onToggleTheme,
  onOpenSearch,
  onOpenNotifications,
  onOpenProfile,
  streakDays = 7
}) {
  const todayFormatted = new Date().toLocaleDateString('en-US', {
    weekday: 'short',
    month: 'short',
    day: 'numeric'
  });

  return (
    <header style={{
      height: '64px',
      padding: '0 28px',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      background: 'var(--bg-card)',
      borderBottom: '1px solid var(--border-subtle)',
      position: 'sticky',
      top: 0,
      zIndex: 100
    }}>
      {/* Left: Active Subject Selector Dropdown */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <BookOpen size={18} color="var(--primary)" />
          <select
            value={activeSubject?.id || 'all'}
            onChange={(e) => {
              const val = e.target.value;
              if (val === 'all') onSelectSubject(null);
              else {
                const sub = subjects.find(s => s.id === Number(val));
                if (sub) onSelectSubject(sub);
              }
            }}
            className="form-input"
            style={{ width: '220px', fontWeight: 700, padding: '6px 12px', fontSize: '0.85rem' }}
          >
            <option value="all">📚 All Curriculum Subjects</option>
            {subjects.map(s => (
              <option key={s.id} value={s.id}>
                {s.title} {s.code ? `(${s.code})` : ''}
              </option>
            ))}
          </select>

          <button
            onClick={onOpenSubjectsModal}
            className="btn-secondary"
            title="Manage or Add Custom Subjects"
            style={{ padding: '6px 10px', fontSize: '0.78rem' }}
          >
            <Plus size={14} /> Subject
          </button>
        </div>
      </div>

      {/* Right Controls: Streak, Search, Theme Toggle, Bell, Profile Avatar */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        {/* Streak Pill */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          background: 'var(--badge-amber-bg)',
          color: 'var(--badge-amber-text)',
          padding: '6px 12px',
          borderRadius: '20px',
          fontSize: '0.82rem',
          fontWeight: 700
        }}>
          <Flame size={16} fill="#F59E0B" />
          <span>{streakDays} Days</span>
        </div>

        {/* Global Search Bar Button */}
        <div
          onClick={onOpenSearch}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            background: 'var(--bg-input)',
            border: '1px solid var(--border-subtle)',
            borderRadius: '20px',
            padding: '6px 14px',
            width: '200px',
            cursor: 'pointer'
          }}
        >
          <Search size={16} color="var(--text-muted)" />
          <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)', flex: 1 }}>Search (Ctrl+K)...</span>
        </div>

        {/* Dark / Light Theme Toggle */}
        <button
          onClick={onToggleTheme}
          title="Toggle Light/Dark Theme"
          style={{
            width: '36px',
            height: '36px',
            borderRadius: '50%',
            background: 'var(--bg-input)',
            border: '1px solid var(--border-subtle)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: 'pointer',
            color: 'var(--text-primary)'
          }}
        >
          {theme === 'dark' ? <Sun size={18} color="#F59E0B" /> : <Moon size={18} color="#4F46E5" />}
        </button>

        {/* Notifications Button */}
        <button
          onClick={onOpenNotifications}
          title="Notifications"
          style={{
            width: '36px',
            height: '36px',
            borderRadius: '50%',
            background: 'var(--bg-input)',
            border: '1px solid var(--border-subtle)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: 'pointer',
            color: 'var(--text-muted)',
            position: 'relative'
          }}
        >
          <Bell size={18} />
          <span style={{
            position: 'absolute',
            top: '8px',
            right: '8px',
            width: '6px',
            height: '6px',
            background: 'var(--primary)',
            borderRadius: '50%'
          }} />
        </button>

        {/* User Profile Avatar Trigger */}
        <button
          onClick={onOpenProfile}
          title="Edit Profile Settings"
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            background: 'none',
            border: 'none',
            cursor: 'pointer'
          }}
        >
          <div style={{
            width: '36px',
            height: '36px',
            borderRadius: '50%',
            background: 'var(--primary-light)',
            color: 'var(--primary)',
            fontWeight: 800,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '0.88rem',
            border: '2px solid var(--primary)'
          }}>
            {user?.full_name ? user.full_name.charAt(0).toUpperCase() : 'A'}
          </div>
        </button>
      </div>
    </header>
  );
}
