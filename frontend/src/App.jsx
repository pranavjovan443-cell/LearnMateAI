import React, { useEffect, useState } from 'react';
import {
  LayoutGrid, MessageSquare, BookOpen, Calendar, Library,
  TerminalSquare, ClipboardCheck, Layers, Briefcase,
  LineChart, GitBranch, FileBarChart2,
  Settings, HelpCircle, ShieldCheck, Search, Bell,
  Sun, Moon, Menu, X, LogOut,
} from 'lucide-react';
import { api, tokenStore } from './services/api';
import { ToastProvider, useToast } from './components/ui/Toast';
import { LandingPage } from './pages/LandingPage';
import { AuthPage } from './pages/AuthPage';
import { OnboardingPage } from './pages/OnboardingPage';
import { DashboardPage } from './pages/DashboardPage';
import { AITutorPage } from './pages/AITutorPage';
import { MyLearningPage } from './pages/MyLearningPage';
import { StudyPlannerPage } from './pages/StudyPlannerPage';
import { KnowledgeLibraryPage } from './pages/KnowledgeLibraryPage';
import { CodingLabPage } from './pages/CodingLabPage';
import { QuizCentrePage } from './pages/QuizCentrePage';
import { FlashcardsPage } from './pages/FlashcardsPage';
import { PlacementPrepPage } from './pages/PlacementPrepPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { KnowledgeMapPage } from './pages/KnowledgeMapPage';
import { ProgressReportsPage } from './pages/ProgressReportsPage';
import { ProfileSettingsPage } from './pages/ProfileSettingsPage';
import { HelpSupportPage } from './pages/HelpSupportPage';
import { AdminDashboardPage } from './pages/AdminDashboardPage';

const NAV_GROUPS = [
  {
    label: 'Workspace',
    items: [
      { id: 'overview', label: 'Overview', icon: LayoutGrid },
      { id: 'tutor', label: 'AI Tutor', icon: MessageSquare },
      { id: 'learning', label: 'My Learning', icon: BookOpen },
      { id: 'planner', label: 'Study Planner', icon: Calendar },
      { id: 'library', label: 'Knowledge Library', icon: Library },
    ],
  },
  {
    label: 'Practice',
    items: [
      { id: 'coding', label: 'Coding Lab', icon: TerminalSquare },
      { id: 'assessments', label: 'Assessments', icon: ClipboardCheck },
      { id: 'flashcards', label: 'Flashcards', icon: Layers },
      { id: 'interviews', label: 'Mock Interviews', icon: Briefcase },
    ],
  },
  {
    label: 'Insights',
    items: [
      { id: 'analytics', label: 'Learning Analytics', icon: LineChart },
      { id: 'map', label: 'Knowledge Map', icon: GitBranch },
      { id: 'reports', label: 'Progress Reports', icon: FileBarChart2 },
    ],
  },
];

const ROUTE_META = {
  overview: { section: 'Workspace', title: 'Overview' },
  tutor: { section: 'Workspace', title: 'AI Tutor', fluid: true },
  learning: { section: 'Workspace', title: 'My Learning' },
  planner: { section: 'Workspace', title: 'Study Planner' },
  library: { section: 'Workspace', title: 'Knowledge Library' },
  coding: { section: 'Practice', title: 'Coding Lab', fluid: true },
  assessments: { section: 'Practice', title: 'Assessments' },
  flashcards: { section: 'Practice', title: 'Flashcards' },
  interviews: { section: 'Practice', title: 'Mock Interviews' },
  analytics: { section: 'Insights', title: 'Learning Analytics' },
  map: { section: 'Insights', title: 'Knowledge Map' },
  reports: { section: 'Insights', title: 'Progress Reports' },
  settings: { section: 'Account', title: 'Settings' },
  help: { section: 'Account', title: 'Help & Support' },
  admin: { section: 'Platform', title: 'Admin Console' },
};

function BrandMark() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="2" y="2" width="20" height="20" rx="5" fill="#1D2026" stroke="#2A2D34" strokeWidth="1.5" />
      <path d="M7 16V8h2.2v6.1h4.6V16H7z" fill="#F4F4F5" />
      <circle cx="16.5" cy="9.5" r="2.2" fill="#8B9CF6" />
    </svg>
  );
}

function AppShell() {
  const toast = useToast();
  const [page, setPage] = useState('landing');
  const [user, setUser] = useState(null);
  const [booting, setBooting] = useState(true);
  const [theme, setTheme] = useState(() => localStorage.getItem('lm_theme') || 'dark');
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  // Global search
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQ, setSearchQ] = useState('');
  const [searchRes, setSearchRes] = useState(null);
  const [searching, setSearching] = useState(false);

  // Notifications (real backend data)
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifData, setNotifData] = useState({ dueCards: 0, overdueTasks: [] });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('lm_theme', theme);
  }, [theme]);

  useEffect(() => {
    const boot = async () => {
      if (tokenStore.getAccess()) {
        try {
          const me = await api.me();
          setUser(me);
          setPage(me.onboarding_completed ? 'overview' : 'onboarding');
        } catch {
          tokenStore.clear();
          setPage('landing');
        }
      }
      setBooting(false);
    };
    boot();
  }, []);

  useEffect(() => {
    if (!user) return;
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setSearchOpen((v) => !v);
      } else if (e.key === 'Escape') {
        setSearchOpen(false);
        setNotifOpen(false);
        setMobileNavOpen(false);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [user]);

  const loadNotifications = async () => {
    if (!user) return;
    try {
      const [due, tasks] = await Promise.all([api.listFlashcards(true), api.listTasks()]);
      const today = new Date().toISOString().slice(0, 10);
      const overdue = tasks.filter((t) => !t.is_completed && t.due_date && t.due_date < today);
      setNotifData({ dueCards: due.length, overdueTasks: overdue });
    } catch {
      // Ignore silently on popover fetch
    }
  };

  useEffect(() => {
    if (user && page !== 'onboarding') loadNotifications();
  }, [user, page]);

  const navigate = (nextPage) => {
    setPage(nextPage);
    setMobileNavOpen(false);
    setNotifOpen(false);
  };

  const handleAuthSuccess = (u, isNewUser = false) => {
    setUser(u);
    setPage(isNewUser || !u.onboarding_completed ? 'onboarding' : 'overview');
    toast.push(isNewUser ? 'Account created. Complete setup to personalize your workspace.' : `Signed in as ${u.full_name}`, 'success');
  };

  const handleLogout = async () => {
    await api.logout();
    setUser(null);
    setPage('landing');
    toast.push('Signed out.', 'info');
  };

  const runSearch = async (e) => {
    e?.preventDefault();
    if (!searchQ.trim()) return;
    setSearching(true);
    try {
      setSearchRes(await api.search(searchQ.trim()));
    } catch {
      setSearchRes(null);
      toast.push('Search failed. Check server connection.', 'error');
    } finally {
      setSearching(false);
    }
  };

  if (booting) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'var(--bg-primary)', color: 'var(--text-secondary)', gap: 10, fontSize: 13 }}>
        <BrandMark /> Loading LearnMate AI...
      </div>
    );
  }

  if (!user) {
    if (page === 'login' || page === 'register') {
      return <AuthPage initialMode={page} onBack={() => setPage('landing')} onAuthSuccess={handleAuthSuccess} />;
    }
    return <LandingPage onNavigate={setPage} />;
  }

  if (page === 'onboarding') {
    return (
      <OnboardingPage
        user={user}
        onComplete={(updated) => {
          setUser(updated);
          setPage('overview');
          toast.push('Workspace personalized.', 'success');
        }}
      />
    );
  }

  const meta = ROUTE_META[page] || ROUTE_META.overview;
  const initials = (user.full_name || 'U').split(' ').map((p) => p[0]).join('').slice(0, 2).toUpperCase();
  const notifCount = (notifData.dueCards > 0 ? 1 : 0) + notifData.overdueTasks.length;

  return (
    <div className="shell">
      <div className={`sidebar-scrim ${mobileNavOpen ? 'open' : ''}`} onClick={() => setMobileNavOpen(false)} />

      {/* Persistent Sidebar */}
      <aside className={`sidebar ${mobileNavOpen ? 'open' : ''}`} aria-label="Main navigation">
        <div className="sidebar-brand">
          <button
            type="button"
            onClick={() => navigate('overview')}
            style={{ display: 'flex', alignItems: 'center', gap: 9, background: 'none', border: 'none', cursor: 'pointer', padding: 0 }}
          >
            <BrandMark />
            <span style={{ fontSize: 13.5, fontWeight: 600, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
              LearnMate AI
            </span>
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-icon btn-sm mobile-menu-btn"
            onClick={() => setMobileNavOpen(false)}
            aria-label="Close navigation"
          >
            <X size={15} />
          </button>
        </div>

        <nav style={{ flex: 1, overflowY: 'auto', paddingBottom: 8 }}>
          {NAV_GROUPS.map((group) => (
            <div key={group.label} className="sidebar-group">
              <div className="sidebar-group-label">{group.label}</div>
              {group.items.map(({ id, label, icon: Icon }) => (
                <button
                  key={id}
                  type="button"
                  className={`sidebar-link ${page === id ? 'active' : ''}`}
                  onClick={() => navigate(id)}
                  aria-current={page === id ? 'page' : undefined}
                >
                  <Icon size={15} strokeWidth={1.75} />
                  <span className="truncate">{label}</span>
                </button>
              ))}
            </div>
          ))}
          {user.role === 'admin' && (
            <div className="sidebar-group">
              <div className="sidebar-group-label">Platform</div>
              <button
                type="button"
                className={`sidebar-link ${page === 'admin' ? 'active' : ''}`}
                onClick={() => navigate('admin')}
              >
                <ShieldCheck size={15} strokeWidth={1.75} />
                <span>Admin Console</span>
              </button>
            </div>
          )}
        </nav>

        <div className="sidebar-footer">
          <button type="button" className={`sidebar-link ${page === 'settings' ? 'active' : ''}`} onClick={() => navigate('settings')}>
            <Settings size={15} strokeWidth={1.75} /> <span>Settings</span>
          </button>
          <button type="button" className={`sidebar-link ${page === 'help' ? 'active' : ''}`} onClick={() => navigate('help')}>
            <HelpCircle size={15} strokeWidth={1.75} /> <span>Help & Support</span>
          </button>
          <div style={{
            marginTop: 8, paddingTop: 8, borderTop: '1px solid var(--border)',
            display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, paddingLeft: 6, paddingRight: 4,
          }}>
            <button
              type="button"
              onClick={() => navigate('settings')}
              style={{ display: 'flex', alignItems: 'center', gap: 8, background: 'none', border: 'none', cursor: 'pointer', minWidth: 0, textAlign: 'left', padding: 0 }}
            >
              <div style={{
                width: 26, height: 26, borderRadius: 'var(--r-sm)', flexShrink: 0,
                background: 'var(--bg-surface)', border: '1px solid var(--border)',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: 10.5, fontWeight: 600, color: 'var(--text-primary)',
              }}>
                {initials}
              </div>
              <div style={{ minWidth: 0 }}>
                <div className="truncate" style={{ fontSize: 12.5, fontWeight: 500, color: 'var(--text-primary)' }}>{user.full_name}</div>
                <div className="truncate" style={{ fontSize: 11, color: 'var(--text-tertiary)' }}>{user.course || user.role}</div>
              </div>
            </button>
            <button type="button" className="btn btn-ghost btn-icon btn-sm" onClick={handleLogout} title="Sign out" aria-label="Sign out">
              <LogOut size={14} />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Column */}
      <div className="shell-main">
        <header className="topbar">
          <div className="row" style={{ minWidth: 0, gap: 10 }}>
            <button
              type="button"
              className="btn btn-ghost btn-icon btn-sm mobile-menu-btn"
              onClick={() => setMobileNavOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={16} />
            </button>
            <div className="row" style={{ fontSize: 13, gap: 6, minWidth: 0 }}>
              <span style={{ color: 'var(--text-tertiary)' }}>{meta.section}</span>
              <span style={{ color: 'var(--text-tertiary)' }}>/</span>
              <span className="truncate" style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{meta.title}</span>
            </div>
          </div>

          <div className="row" style={{ gap: 6 }}>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setSearchOpen(true)}
              style={{ color: 'var(--text-secondary)', gap: 8, paddingRight: 6 }}
            >
              <Search size={13} />
              <span>Search</span>
              <kbd className="mono" style={{ fontSize: 10, padding: '1px 5px', border: '1px solid var(--border)', borderRadius: 3, color: 'var(--text-tertiary)' }}>⌘K</kbd>
            </button>

            <div style={{ position: 'relative' }}>
              <button
                type="button"
                className="btn btn-ghost btn-icon btn-sm"
                onClick={() => { setNotifOpen((v) => !v); loadNotifications(); }}
                aria-label="Notifications"
              >
                <Bell size={15} />
                {notifCount > 0 && (
                  <span style={{ position: 'absolute', top: 5, right: 5, width: 6, height: 6, borderRadius: '50%', background: 'var(--accent)' }} />
                )}
              </button>
              {notifOpen && (
                <div className="popover">
                  <div className="panel-header" style={{ padding: '10px 12px' }}>
                    <span className="panel-title">Notifications</span>
                    <button type="button" className="btn btn-ghost btn-icon btn-sm" onClick={() => setNotifOpen(false)} style={{ width: 22, height: 22 }}>
                      <X size={13} />
                    </button>
                  </div>
                  <div style={{ padding: 8, display: 'flex', flexDirection: 'column', gap: 4 }}>
                    {notifData.dueCards > 0 && (
                      <button
                        type="button"
                        className="sidebar-link"
                        style={{ padding: '8px 10px' }}
                        onClick={() => navigate('flashcards')}
                      >
                        <Layers size={14} style={{ color: 'var(--accent)' }} />
                        <span>{notifData.dueCards} flashcard(s) due for spaced review</span>
                      </button>
                    )}
                    {notifData.overdueTasks.slice(0, 4).map((t) => (
                      <button
                        key={t.id}
                        type="button"
                        className="sidebar-link"
                        style={{ padding: '8px 10px' }}
                        onClick={() => navigate('planner')}
                      >
                        <Calendar size={14} style={{ color: 'var(--warning)' }} />
                        <span className="truncate">Overdue: {t.title}</span>
                      </button>
                    ))}
                    {notifCount === 0 && (
                      <div style={{ padding: '16px 10px', textAlign: 'center', fontSize: 12.5, color: 'var(--text-tertiary)' }}>
                        All caught up. No overdue tasks or pending reviews.
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>

            <button
              type="button"
              className="btn btn-ghost btn-icon btn-sm"
              onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
              title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <Sun size={15} /> : <Moon size={15} />}
            </button>

            <button
              type="button"
              onClick={() => navigate('settings')}
              title={user.full_name}
              style={{
                width: 28, height: 28, borderRadius: 'var(--r-sm)',
                background: 'var(--bg-surface)', border: '1px solid var(--border)',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: 11, fontWeight: 600, color: 'var(--text-primary)', cursor: 'pointer',
              }}
            >
              {initials}
            </button>
          </div>
        </header>

        <main className={meta.fluid ? 'page-container-fluid' : 'page-container'}>
          {page === 'overview' && <DashboardPage onNavigate={navigate} user={user} />}
          {page === 'tutor' && <AITutorPage onNavigate={navigate} />}
          {page === 'learning' && <MyLearningPage onNavigate={navigate} />}
          {page === 'planner' && <StudyPlannerPage />}
          {page === 'library' && <KnowledgeLibraryPage onNavigate={navigate} />}
          {page === 'coding' && <CodingLabPage />}
          {page === 'assessments' && <QuizCentrePage />}
          {page === 'flashcards' && <FlashcardsPage />}
          {page === 'interviews' && <PlacementPrepPage />}
          {page === 'analytics' && <AnalyticsPage />}
          {page === 'map' && <KnowledgeMapPage />}
          {page === 'reports' && <ProgressReportsPage />}
          {page === 'settings' && <ProfileSettingsPage user={user} onUserUpdated={setUser} onLogout={handleLogout} />}
          {page === 'help' && <HelpSupportPage onNavigate={navigate} />}
          {page === 'admin' && <AdminDashboardPage />}
        </main>
      </div>

      {/* Command Search Modal */}
      {searchOpen && (
        <div className="modal-backdrop" onClick={() => setSearchOpen(false)}>
          <div
            onClick={(e) => e.stopPropagation()}
            className="panel"
            style={{ width: '100%', maxWidth: 560, boxShadow: 'var(--shadow-popover)', overflow: 'hidden' }}
          >
            <form onSubmit={runSearch} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '10px 12px', borderBottom: '1px solid var(--border)' }}>
              <Search size={15} style={{ color: 'var(--text-tertiary)', flexShrink: 0 }} />
              <input
                autoFocus
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
                placeholder="Search documents, tutor conversations, assessments, flashcards..."
                style={{ flex: 1, background: 'transparent', border: 'none', outline: 'none', fontSize: 13.5, color: 'var(--text-primary)' }}
              />
              <button type="submit" className="btn btn-secondary btn-sm" disabled={searching}>
                {searching ? 'Searching...' : 'Search'}
              </button>
            </form>

            <div style={{ padding: 12, maxHeight: 380, overflowY: 'auto' }}>
              {!searchRes ? (
                <div style={{ fontSize: 12, color: 'var(--text-tertiary)', padding: '6px 4px' }}>
                  Jump to a section or press Enter to search persisted records.
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 10 }}>
                    {['overview', 'tutor', 'coding', 'library', 'assessments', 'analytics'].map((id) => (
                      <button key={id} type="button" className="btn btn-secondary btn-sm" onClick={() => { setSearchOpen(false); navigate(id); }}>
                        {ROUTE_META[id].title}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="stack" style={{ gap: 12 }}>
                  {[
                    ['Documents', searchRes.documents, 'library', (d) => d.title],
                    ['Conversations', searchRes.messages, 'tutor', (m) => m.content?.slice(0, 90)],
                    ['Assessments', searchRes.quizzes, 'assessments', (q) => q.title],
                    ['Flashcards', searchRes.flashcards, 'flashcards', (f) => f.front],
                    ['Bookmarks', searchRes.bookmarks, 'library', (b) => b.title],
                  ].map(([label, list, target, renderLabel]) => (
                    <div key={label}>
                      <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-tertiary)', textTransform: 'uppercase', letterSpacing: '0.04em', marginBottom: 4 }}>
                        {label} ({list?.length || 0})
                      </div>
                      {list?.length > 0 ? list.slice(0, 4).map((item, idx) => (
                        <button
                          key={item.id || idx}
                          type="button"
                          className="sidebar-link"
                          style={{ padding: '6px 8px' }}
                          onClick={() => { setSearchOpen(false); navigate(target); }}
                        >
                          <span className="truncate">{renderLabel(item)}</span>
                        </button>
                      )) : (
                        <div style={{ fontSize: 12, color: 'var(--text-tertiary)', padding: '2px 8px' }}>No matches</div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <AppShell />
    </ToastProvider>
  );
}
