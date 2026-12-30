import React from 'react';
import { 
  LayoutGrid, 
  BookOpen, 
  MessageSquare, 
  BarChart3, 
  Layers,
  Code2,
  Calendar,
  Bookmark,
  GraduationCap,
  Settings
} from 'lucide-react';

const navItems = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutGrid },
  { id: 'documents', label: 'Materials & Docs', icon: BookOpen },
  { id: 'chat', label: 'AI Tutor', icon: MessageSquare },
  { id: 'quizzes', label: 'Quizzes & Practice', icon: BarChart3 },
  { id: 'flashcards', label: 'Flashcards', icon: Layers },
  { id: 'planner', label: 'Study Planner', icon: Calendar },
  { id: 'coding', label: 'Coding Arena', icon: Code2 },
  { id: 'bookmarks', label: 'Saved Content', icon: Bookmark }
];

export function Sidebar({ activeTab, setActiveTab }) {
  return (
    <aside style={{
      width: '240px',
      minWidth: '240px',
      height: '100vh',
      position: 'sticky',
      top: 0,
      background: 'var(--bg-sidebar)',
      display: 'flex',
      flexDirection: 'column',
      padding: '24px 16px',
      zIndex: 50
    }}>
      {/* Brand Logo */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', padding: '0 8px 32px 8px' }}>
        <div style={{
          width: '34px',
          height: '34px',
          borderRadius: '10px',
          background: 'var(--primary)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: '#FFFFFF'
        }}>
          <GraduationCap size={22} />
        </div>
        <div>
          <div style={{ fontSize: '1.15rem', fontWeight: 800, color: '#FFFFFF', letterSpacing: '-0.3px', lineHeight: 1.1 }}>
            ScholarAI
          </div>
          <div style={{ fontSize: '0.68rem', color: '#94A3B8', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Learning Assistant
          </div>
        </div>
      </div>

      {/* Main Navigation List */}
      <nav style={{ display: 'flex', flexDirection: 'column', gap: '4px', flex: 1 }}>
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '11px 14px',
                borderRadius: '12px',
                border: 'none',
                background: isActive ? 'rgba(255, 255, 255, 0.1)' : 'transparent',
                color: isActive ? '#FFFFFF' : '#94A3B8',
                fontWeight: isActive ? 700 : 500,
                fontSize: '0.88rem',
                cursor: 'pointer',
                transition: 'all 0.15s ease'
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <Icon size={18} color={isActive ? '#FFFFFF' : '#94A3B8'} />
                <span>{item.label}</span>
              </div>
            </button>
          );
        })}
      </nav>

      {/* Bottom Footer Item */}
      <div style={{ paddingTop: '16px', borderTop: '1px solid rgba(255, 255, 255, 0.1)' }}>
        <div style={{ fontSize: '0.75rem', color: '#64748B', textAlign: 'center', fontWeight: 600 }}>
          ScholarAI Platform v1.0
        </div>
      </div>
    </aside>
  );
}
