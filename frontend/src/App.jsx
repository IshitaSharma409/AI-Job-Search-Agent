import React, { useState, useEffect } from 'react';
import { checkHealth } from './services/api';
import { Briefcase, FileText, Search, CheckCircle2, ShieldCheck, Sparkles } from 'lucide-react';

export default function App() {
  const [backendStatus, setBackendStatus] = useState('Checking...');
  const [activeTab, setActiveTab] = useState('dashboard');

  useEffect(() => {
    checkHealth()
      .then((data) => setBackendStatus(data.status || 'Connected'))
      .catch(() => setBackendStatus('Backend starting on http://localhost:8000'));
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      {/* Top Navbar */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="h-10 w-10 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-500 flex items-center justify-center text-white shadow-md">
              <Briefcase className="h-5 w-5" />
            </div>
            <div>
              <span className="font-bold text-lg text-slate-900 tracking-tight">AI Job Search Agent</span>
              <span className="ml-2 text-xs font-semibold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">Phase 2 Setup</span>
            </div>
          </div>
          <nav className="flex space-x-1">
            <button
              onClick={() => setActiveTab('dashboard')}
              className={`px-3 py-2 rounded-lg text-sm font-medium transition ${activeTab === 'dashboard' ? 'bg-slate-100 text-slate-900' : 'text-slate-600 hover:text-slate-900'}`}
            >
              Dashboard
            </button>
            <button
              onClick={() => setActiveTab('resume')}
              className={`px-3 py-2 rounded-lg text-sm font-medium transition ${activeTab === 'resume' ? 'bg-slate-100 text-slate-900' : 'text-slate-600 hover:text-slate-900'}`}
            >
              Resume
            </button>
            <button
              onClick={() => setActiveTab('jobs')}
              className={`px-3 py-2 rounded-lg text-sm font-medium transition ${activeTab === 'jobs' ? 'bg-slate-100 text-slate-900' : 'text-slate-600 hover:text-slate-900'}`}
            >
              Search Jobs
            </button>
          </nav>
        </div>
      </header>

      {/* Main Content Hero */}
      <main className="flex-1 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 w-full">
        <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm mb-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-slate-900">Welcome to AI Job Search Agent</h1>
              <p className="text-slate-600 mt-1">Multi-source job discovery with explainable resume matching.</p>
            </div>
            <div className="flex items-center space-x-2 text-xs font-medium bg-slate-100 px-3 py-1.5 rounded-full text-slate-700">
              <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse"></span>
              <span>Backend status: {backendStatus}</span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-8">
            <div className="p-5 rounded-xl border border-slate-100 bg-slate-50">
              <div className="h-8 w-8 rounded-lg bg-emerald-100 text-emerald-700 flex items-center justify-center mb-3">
                <FileText className="h-4 w-4" />
              </div>
              <h3 className="font-semibold text-slate-900">1. Upload & Review Resume</h3>
              <p className="text-xs text-slate-600 mt-1">Extract technical skills and career history with PyMuPDF & LLM understanding.</p>
            </div>
            <div className="p-5 rounded-xl border border-slate-100 bg-slate-50">
              <div className="h-8 w-8 rounded-lg bg-blue-100 text-blue-700 flex items-center justify-center mb-3">
                <Search className="h-4 w-4" />
              </div>
              <h3 className="font-semibold text-slate-900">2. Multi-Source Discovery</h3>
              <p className="text-xs text-slate-600 mt-1">Aggregate verified jobs across authorized providers without duplicate listings.</p>
            </div>
            <div className="p-5 rounded-xl border border-slate-100 bg-slate-50">
              <div className="h-8 w-8 rounded-lg bg-purple-100 text-purple-700 flex items-center justify-center mb-3">
                <Sparkles className="h-4 w-4" />
              </div>
              <h3 className="font-semibold text-slate-900">3. Explainable Ranking</h3>
              <p className="text-xs text-slate-600 mt-1">Transparent multi-factor scores with grounded, non-hallucinated explanations.</p>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-500">
        AI Job Search Agent &middot; Built with FastAPI, PostgreSQL, and React
      </footer>
    </div>
  );
}
