import React, { useState } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import Sidebar from './components/Navigation/Sidebar';
import Vault from './components/Vault/Dashboard';
import Chat from './components/Chat/SecureChat';
import Settings from './components/Settings/ConfigPanel';
import LandingPage from './components/Landing/LandingPage';
import { AuthProvider, useAuth } from './context/AuthContext';

const MainApp = () => {
  const [activeTab, setActiveTab] = useState('vault');
  const { user } = useAuth();

  if (!user) return <Navigate to="/" replace />;

  const renderContent = () => {
    switch (activeTab) {
      case 'vault': return <Vault />;
      case 'chat': return <Chat />;
      case 'settings': return <Settings />;
      default: return <Vault />;
    }
  };

  return (
    <div className="app-container">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />
      <main className="main-content">
        <header style={{ marginBottom: '2rem' }}>
          <h1 style={{ fontSize: '2rem', fontWeight: 800 }}>
            {activeTab.charAt(0).toUpperCase() + activeTab.slice(1)}
          </h1>
          <p style={{ color: 'var(--text-muted)' }}>
            PrivaTrace | Secure PII Redaction Platform
          </p>
        </header>
        {renderContent()}
      </main>
    </div>
  );
};

const App = () => (
  <AuthProvider>
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/app" element={<MainApp />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </AuthProvider>
);

export default App;
