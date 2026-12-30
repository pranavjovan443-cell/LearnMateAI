import React, { useState } from 'react';
import { ArrowLeft } from 'lucide-react';
import { api, extractError } from '../services/api';

export function AuthPage({ initialMode = 'login', onAuthSuccess, onBack }) {
  const [mode, setMode] = useState(initialMode); // login | register | forgot | reset
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [course, setCourse] = useState('Computer Science');
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setInfo('');
    setLoading(true);
    try {
      if (mode === 'login') {
        const res = await api.login({ email, password });
        onAuthSuccess(res.user);
      } else if (mode === 'register') {
        const res = await api.register({ email, password, full_name: fullName, course });
        onAuthSuccess(res.user, true);
      } else if (mode === 'forgot') {
        const res = await api.forgotPassword(email);
        if (res.dev_reset_token) {
          setInfo(`${res.message} Local dev reset token pre-filled below.`);
          setResetToken(res.dev_reset_token);
          setMode('reset');
        } else {
          setInfo(res.message);
        }
      } else if (mode === 'reset') {
        await api.resetPassword(resetToken, newPassword);
        setInfo('Password updated. Sign in with your new password.');
        setMode('login');
      }
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  const quickFill = (role) => {
    setMode('login');
    setError('');
    setEmail(role === 'admin' ? 'admin@learnmate.ai' : 'student@example.com');
    setPassword(role === 'admin' ? 'admin12345' : 'password123');
  };

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: 24 }}>
      <div style={{ width: '100%', maxWidth: 400 }}>
        <button type="button" className="btn btn-ghost btn-sm" onClick={onBack} style={{ marginBottom: 16 }}>
          <ArrowLeft size={14} /> Back
        </button>

        <div className="panel" style={{ padding: 24 }}>
          <div style={{ marginBottom: 20 }}>
            <h1 style={{ fontSize: 18, fontWeight: 600, letterSpacing: '-0.02em' }}>
              {mode === 'login' && 'Sign in to LearnMate AI'}
              {mode === 'register' && 'Create your account'}
              {mode === 'forgot' && 'Reset your password'}
              {mode === 'reset' && 'Choose a new password'}
            </h1>
            <p style={{ fontSize: 12.5, color: 'var(--text-secondary)', marginTop: 4 }}>
              {mode === 'login' && 'Continue to your learning workspace.'}
              {mode === 'register' && 'Your default curriculum is provisioned on signup.'}
              {mode === 'forgot' && 'Enter your email to generate a reset token.'}
              {mode === 'reset' && 'Existing active sessions will be revoked.'}
            </p>
          </div>

          {(mode === 'login' || mode === 'register') && (
            <div className="segmented" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', marginBottom: 16 }}>
              <button type="button" className={mode === 'login' ? 'active' : ''} onClick={() => { setMode('login'); setError(''); }}>Sign in</button>
              <button type="button" className={mode === 'register' ? 'active' : ''} onClick={() => { setMode('register'); setError(''); }}>Register</button>
            </div>
          )}

          {error && <div className="banner banner-error" style={{ marginBottom: 14 }}>{error}</div>}
          {info && <div className="banner banner-success" style={{ marginBottom: 14 }}>{info}</div>}

          <form onSubmit={handleSubmit} className="stack" style={{ gap: 12 }}>
            {mode === 'register' && (
              <>
                <div>
                  <label className="field-label">Full name</label>
                  <input className="input" required value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Alex Rivera" />
                </div>
                <div>
                  <label className="field-label">Course / program</label>
                  <input className="input" value={course} onChange={(e) => setCourse(e.target.value)} placeholder="Computer Science" />
                </div>
              </>
            )}

            {(mode === 'login' || mode === 'register' || mode === 'forgot') && (
              <div>
                <label className="field-label">Email</label>
                <input className="input" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="student@example.com" />
              </div>
            )}

            {(mode === 'login' || mode === 'register') && (
              <div>
                <div className="row-between" style={{ marginBottom: 6 }}>
                  <label className="field-label" style={{ marginBottom: 0 }}>Password</label>
                  {mode === 'login' && (
                    <button type="button" onClick={() => setMode('forgot')} style={{ background: 'none', border: 'none', fontSize: 12, color: 'var(--text-secondary)', cursor: 'pointer' }}>
                      Forgot?
                    </button>
                  )}
                </div>
                <input className="input" type="password" required minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Minimum 6 characters" />
              </div>
            )}

            {mode === 'reset' && (
              <>
                <div>
                  <label className="field-label">Reset token</label>
                  <input className="input mono" required value={resetToken} onChange={(e) => setResetToken(e.target.value)} />
                </div>
                <div>
                  <label className="field-label">New password</label>
                  <input className="input" type="password" required minLength={6} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
                </div>
              </>
            )}

            <button type="submit" className="btn btn-primary" disabled={loading} style={{ width: '100%', height: 36, marginTop: 4 }}>
              {loading ? 'Please wait...' : mode === 'login' ? 'Sign in' : mode === 'register' ? 'Create account' : mode === 'forgot' ? 'Request reset token' : 'Update password'}
            </button>
          </form>

          {(mode === 'forgot' || mode === 'reset') && (
            <button type="button" className="btn btn-ghost btn-sm" style={{ marginTop: 12, width: '100%' }} onClick={() => setMode('login')}>
              Return to sign in
            </button>
          )}

          <div style={{ marginTop: 18, paddingTop: 14, borderTop: '1px solid var(--border)' }}>
            <div style={{ fontSize: 11.5, color: 'var(--text-tertiary)', marginBottom: 8 }}>Local seeded accounts</div>
            <div className="grid-2" style={{ gap: 8 }}>
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => quickFill('student')}>Student demo</button>
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => quickFill('admin')}>Admin demo</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
