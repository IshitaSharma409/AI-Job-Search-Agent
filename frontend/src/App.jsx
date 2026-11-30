import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import Dashboard from './components/Dashboard';
import ResumePage from './components/ResumePage';
import JobSearchPage from './components/JobSearchPage';
import ApplicationsPage from './components/ApplicationsPage';
import { checkHealth } from './services/api';

export default function App() {
  // Sync tab with URL hash for browser refresh and back/forward navigation support
  const getInitialTab = () => {
    const hash = window.location.hash.replace('#', '');
    if (['dashboard', 'resume', 'jobs', 'applications'].includes(hash)) {
      return hash;
    }
    return 'dashboard';
  };

  const [activeTab, setActiveTab] = useState(getInitialTab);
  const [backendStatus, setBackendStatus] = useState('Checking...');

  useEffect(() => {
    // Update hash when activeTab changes
    window.location.hash = activeTab;
  }, [activeTab]);

  useEffect(() => {
    const handleHashChange = () => {
      const hash = window.location.hash.replace('#', '');
      if (['dashboard', 'resume', 'jobs', 'applications'].includes(hash)) {
        setActiveTab(hash);
      }
    };
    window.addEventListener('hashchange', handleHashChange);
    return () => window.removeEventListener('hashchange', handleHashChange);
  }, []);

  const refreshBackendStatus = async () => {
    setBackendStatus('Checking...');
    try {
      const res = await checkHealth();
      setBackendStatus(res.status === 'healthy' ? 'Connected (Healthy)' : 'Connected');
    } catch (err) {
      setBackendStatus('Offline (http://localhost:8000)');
    }
  };

  useEffect(() => {
    refreshBackendStatus();
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col text-slate-900 font-sans">
      {/* Top Navbar with Navigation and Status */}
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        backendStatus={backendStatus}
        onRefreshStatus={refreshBackendStatus}
      />

      {/* Main Container */}
      <main className="flex-1 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 w-full">
        {activeTab === 'dashboard' && <Dashboard onNavigate={setActiveTab} />}
        {activeTab === 'resume' && <ResumePage onNavigate={setActiveTab} />}
        {activeTab === 'jobs' && <JobSearchPage onNavigate={setActiveTab} />}
        {activeTab === 'applications' && <ApplicationsPage onNavigate={setActiveTab} />}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-6 mt-auto">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between text-xs text-slate-500 gap-3">
          <div className="flex items-center space-x-2">
            <span className="font-semibold text-slate-700">AI Job Search Agent</span>
            <span>&middot;</span>
            <span>FastAPI + PostgreSQL + React 18</span>
          </div>
          <div className="flex items-center space-x-4">
            <button 
              onClick={() => setActiveTab('dashboard')} 
              className="hover:text-slate-900 transition"
            >
              Dashboard
            </button>
            <button 
              onClick={() => setActiveTab('resume')} 
              className="hover:text-slate-900 transition"
            >
              Resume
            </button>
            <button 
              onClick={() => setActiveTab('jobs')} 
              className="hover:text-slate-900 transition"
            >
              Search Jobs
            </button>
            <button 
              onClick={() => setActiveTab('applications')} 
              className="hover:text-slate-900 transition"
            >
              Applications
            </button>
            <a 
              href="http://localhost:8000/docs" 
              target="_blank" 
              rel="noopener noreferrer"
              className="hover:text-emerald-600 font-medium transition"
            >
              API Docs (Swagger)
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
