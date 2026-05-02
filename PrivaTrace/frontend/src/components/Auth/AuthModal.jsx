import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { X, Mail, Lock, UserPlus, LogIn, AlertCircle } from 'lucide-react';

const C = {
  primary:  '#8b5cf6',
  secondary:'#3b82f6',
  bg:       '#0f172a',
  card:     'rgba(30,41,59,0.95)',
  border:   'rgba(255,255,255,0.08)',
  muted:    '#94a3b8',
  text:     '#f8fafc',
  error:    '#ef4444'
};

const AuthModal = ({ isOpen, onClose, onAuthSuccess }) => {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login, signup } = useAuth();

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (isLogin) {
        await login(email, password);
      } else {
        await signup(email, password);
      }
      onAuthSuccess?.();
      onClose();
    } catch (err) {
      setError(err.message.replace('Firebase: ', ''));
    } finally {
      setLoading(false);
    }
  };

  const inputStyle = {
    width: '100%',
    background: 'rgba(15,23,42,0.6)',
    border: `1px solid ${C.border}`,
    borderRadius: '12px',
    padding: '0.8rem 1rem 0.8rem 2.8rem',
    color: C.text,
    fontSize: '0.95rem',
    outline: 'none',
    transition: 'border-color 0.2s',
    marginBottom: '1rem'
  };

  const iconStyle = {
    position: 'absolute',
    left: '1rem',
    top: '0.85rem',
    color: C.muted
  };

  return (
    <div style={{
      position: 'fixed', inset: 0, zIndex: 1000,
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'rgba(0,0,0,0.7)', backdropFilter: 'blur(8px)', padding: '1rem'
    }} onClick={onClose}>
      
      <div style={{
        background: C.card, border: `1px solid ${C.border}`, borderRadius: '24px',
        width: '100%', maxWidth: '420px', padding: '2.5rem', position: 'relative',
        boxShadow: '0 25px 50px -12px rgba(0,0,0,0.5)',
        animation: 'modalSlideUp 0.3s ease-out'
      }} onClick={e => e.stopPropagation()}>
        
        <button onClick={onClose} style={{
          position: 'absolute', top: '1.2rem', right: '1.2rem',
          background: 'transparent', border: 'none', color: C.muted,
          cursor: 'pointer', padding: '0.5rem'
        }}>
          <X size={20} />
        </button>

        <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
          <h2 style={{ fontSize: '1.8rem', fontWeight: 800, marginBottom: '0.5rem' }}>
            {isLogin ? 'Welcome Back' : 'Secure Your Data'}
          </h2>
          <p style={{ color: C.muted, fontSize: '0.9rem' }}>
            {isLogin ? 'Sign in to access your sovereign dashboard' : 'Create an account to start redacting locally'}
          </p>
        </div>

        {error && (
          <div style={{
            background: 'rgba(239,68,68,0.1)', border: `1px solid ${C.error}33`,
            borderRadius: '12px', padding: '0.8rem 1rem', marginBottom: '1.5rem',
            display: 'flex', alignItems: 'center', gap: '0.7rem', color: C.error, fontSize: '0.88rem'
          }}>
            <AlertCircle size={18} /> {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div style={{ position: 'relative' }}>
            <Mail size={18} style={iconStyle} />
            <input 
              type="email" placeholder="Email address" required 
              value={email} onChange={e => setEmail(e.target.value)}
              style={inputStyle}
              onFocus={e => e.target.style.borderColor = C.primary}
              onBlur={e => e.target.style.borderColor = C.border}
            />
          </div>

          <div style={{ position: 'relative' }}>
            <Lock size={18} style={iconStyle} />
            <input 
              type="password" placeholder="Password" required 
              value={password} onChange={e => setPassword(e.target.value)}
              style={inputStyle}
              onFocus={e => e.target.style.borderColor = C.primary}
              onBlur={e => e.target.style.borderColor = C.border}
            />
          </div>

          <button type="submit" disabled={loading} style={{
            width: '100%', background: `linear-gradient(135deg, ${C.primary}, ${C.secondary})`,
            color: '#fff', border: 'none', padding: '0.9rem', borderRadius: '12px',
            fontWeight: 700, fontSize: '1rem', cursor: loading ? 'not-allowed' : 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.6rem',
            marginTop: '0.5rem', opacity: loading ? 0.7 : 1, transition: 'transform 0.2s'
          }}
            onMouseEnter={e => !loading && (e.currentTarget.style.transform = 'translateY(-2px)')}
            onMouseLeave={e => !loading && (e.currentTarget.style.transform = '')}
          >
            {loading ? 'Processing...' : isLogin ? (
              <><LogIn size={18} /> Sign In</>
            ) : (
              <><UserPlus size={18} /> Create Account</>
            )}
          </button>
        </form>

        <div style={{ textAlign: 'center', marginTop: '1.8rem', fontSize: '0.9rem' }}>
          <span style={{ color: C.muted }}>
            {isLogin ? "Don't have an account? " : "Already have an account? "}
          </span>
          <button onClick={() => setIsLogin(!isLogin)} style={{
            background: 'transparent', border: 'none', color: C.primary,
            fontWeight: 600, cursor: 'pointer', padding: '0.2rem'
          }}>
            {isLogin ? 'Sign Up' : 'Log In'}
          </button>
        </div>
      </div>

      <style>{`
        @keyframes modalSlideUp {
          from { opacity: 0; transform: translateY(20px) scale(0.95); }
          to { opacity: 1; transform: translateY(0) scale(1); }
        }
      `}</style>
    </div>
  );
};

export default AuthModal;
