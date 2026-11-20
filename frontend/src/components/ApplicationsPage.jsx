import React, { useState, useEffect } from 'react';
import { 
  Layers, CheckCircle2, Clock, Trash2, Edit3, Plus, 
  ExternalLink, Building, AlertCircle, RefreshCw, Calendar, Send, Bookmark
} from 'lucide-react';
import { 
  getApplications, updateApplication, deleteApplication, 
  createApplication, getApplicationStats 
} from '../services/api';

const STATUS_COLUMNS = [
  { id: 'saved', label: 'Saved Jobs', icon: Bookmark, color: 'border-purple-300 bg-purple-50 text-purple-700' },
  { id: 'applied', label: 'Applied', icon: Send, color: 'border-blue-300 bg-blue-50 text-blue-700' },
  { id: 'interviewing', label: 'Interviews Attended', icon: Calendar, color: 'border-amber-300 bg-amber-50 text-amber-700' },
  { id: 'offered', label: 'Offered', icon: CheckCircle2, color: 'border-emerald-300 bg-emerald-50 text-emerald-700' },
  { id: 'rejected', label: 'Archived', icon: Clock, color: 'border-rose-300 bg-rose-50 text-rose-700' },
];

export default function ApplicationsPage({ onNavigate }) {
  const [applications, setApplications] = useState([]);
  const [stats, setStats] = useState({ total: 0, saved: 0, applied: 0, interviewing: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Manual modal
  const [showAddModal, setShowAddModal] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newCompany, setNewCompany] = useState('');
  const [newStatus, setNewStatus] = useState('applied');
  const [newNotes, setNewNotes] = useState('');
  const [newInterviewDate, setNewInterviewDate] = useState('');
  const [newInterviewRound, setNewInterviewRound] = useState('');

  useEffect(() => {
    loadPipelineData();
  }, []);

  const loadPipelineData = async () => {
    setLoading(true);
    try {
      const data = await getApplications();
      setApplications(data || []);
      const s = await getApplicationStats();
      setStats(s);
    } catch (err) {
      setError(err.message || 'Failed to load tracked applications.');
    } finally {
      setLoading(false);
    }
  };

  const handleStatusChange = async (appId, newStatusVal) => {
    try {
      await updateApplication(appId, { status: newStatusVal });
      setApplications(prev =>
        prev.map(app => app.id === appId ? { ...app, status: newStatusVal } : app)
      );
      const s = await getApplicationStats();
      setStats(s);
    } catch (err) {
      console.error('Error updating application status:', err);
    }
  };

  const handleDelete = async (appId) => {
    try {
      await deleteApplication(appId);
      setApplications(prev => prev.filter(app => app.id !== appId));
      const s = await getApplicationStats();
      setStats(s);
    } catch (err) {
      console.error('Error deleting application:', err);
    }
  };

  const handleAddManualApplication = async (e) => {
    e.preventDefault();
    if (!newTitle || !newCompany) return;

    try {
      const created = await createApplication({
        job_id: `manual_${Date.now()}`,
        job_title: newTitle,
        company: newCompany,
        status: newStatus,
        notes: newNotes,
        interview_date: newInterviewDate || null,
        interview_round: newInterviewRound || null,
      });
      setApplications([...applications, created]);
      const s = await getApplicationStats();
      setStats(s);
      setShowAddModal(false);
      setNewTitle('');
      setNewCompany('');
      setNewNotes('');
      setNewInterviewDate('');
      setNewInterviewRound('');
    } catch (err) {
      console.error('Error creating application:', err);
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center space-x-2">
            <Layers className="h-6 w-6 text-emerald-600" />
            <span>Real Application & Interview Tracking</span>
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            Zero mock records. Tracks only opportunities you explicitly save, applications you submit, and interviews you record.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={() => setShowAddModal(true)}
            className="px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs transition shadow-sm flex items-center space-x-2"
          >
            <Plus className="h-4 w-4" />
            <span>Record Application / Interview</span>
          </button>
          <button
            onClick={() => onNavigate('jobs')}
            className="px-4 py-2.5 rounded-xl border border-slate-300 hover:bg-slate-50 text-slate-700 font-semibold text-xs transition"
          >
            Find Real Jobs
          </button>
        </div>
      </div>

      {/* Summary Metrics Bar */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-white p-4 rounded-xl border border-slate-200 text-xs">
        <div className="border-r border-slate-100 pr-3">
          <span className="text-slate-500 font-medium">Saved Bookmarks</span>
          <p className="text-lg font-bold text-purple-700">{stats.saved}</p>
        </div>
        <div className="border-r border-slate-100 pr-3">
          <span className="text-slate-500 font-medium">Applications Submitted</span>
          <p className="text-lg font-bold text-blue-700">{stats.applied}</p>
        </div>
        <div className="border-r border-slate-100 pr-3">
          <span className="text-slate-500 font-medium">Interviews Attended</span>
          <p className="text-lg font-bold text-amber-700">{stats.interviewing}</p>
        </div>
        <div>
          <span className="text-slate-500 font-medium">Total Tracked</span>
          <p className="text-lg font-bold text-slate-900">{stats.total}</p>
        </div>
      </div>

      {/* Manual Application / Interview Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-slate-200 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-slate-900 text-base">Record Candidate Activity</h3>
              <button onClick={() => setShowAddModal(false)} className="text-slate-400 hover:text-slate-600">✕</button>
            </div>
            <form onSubmit={handleAddManualApplication} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Job Title *</label>
                <input
                  type="text"
                  required
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="e.g. Senior Machine Learning Engineer"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Company Name *</label>
                <input
                  type="text"
                  required
                  value={newCompany}
                  onChange={(e) => setNewCompany(e.target.value)}
                  placeholder="e.g. Acme Tech"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Status</label>
                <select
                  value={newStatus}
                  onChange={(e) => setNewStatus(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
                >
                  <option value="saved">Saved Job (Bookmark)</option>
                  <option value="applied">Applied (Submitted)</option>
                  <option value="interviewing">Interview Attended / Scheduled</option>
                  <option value="offered">Offer Received</option>
                  <option value="rejected">Archived</option>
                </select>
              </div>

              {newStatus === 'interviewing' && (
                <div className="space-y-2 bg-amber-50 p-3 rounded-xl border border-amber-200">
                  <div>
                    <label className="block text-xs font-semibold text-amber-900 mb-1">Interview Date</label>
                    <input
                      type="date"
                      value={newInterviewDate}
                      onChange={(e) => setNewInterviewDate(e.target.value)}
                      className="w-full px-3 py-1.5 rounded-lg border border-amber-300 text-xs focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-amber-900 mb-1">Interview Round</label>
                    <input
                      type="text"
                      value={newInterviewRound}
                      onChange={(e) => setNewInterviewRound(e.target.value)}
                      placeholder="e.g. System Design, Technical Screening, HR"
                      className="w-full px-3 py-1.5 rounded-lg border border-amber-300 text-xs focus:outline-none"
                    />
                  </div>
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Notes / Job Link</label>
                <textarea
                  rows={2}
                  value={newNotes}
                  onChange={(e) => setNewNotes(e.target.value)}
                  placeholder="Referral name, job URL, or notes..."
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
                />
              </div>
              <div className="pt-2 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-lg border border-slate-200 text-xs font-medium text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700"
                >
                  Save Record
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Loading & Error */}
      {loading && (
        <div className="p-8 text-center bg-white rounded-2xl border border-slate-200">
          <RefreshCw className="h-6 w-6 text-emerald-600 animate-spin mx-auto mb-2" />
          <p className="text-sm text-slate-600">Loading candidate history...</p>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-sm flex items-center space-x-2">
          <AlertCircle className="h-5 w-5 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {/* Zero State Notice */}
      {!loading && applications.length === 0 && (
        <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center space-y-3 shadow-sm">
          <div className="h-12 w-12 rounded-2xl bg-slate-100 text-slate-400 flex items-center justify-center mx-auto">
            <Layers className="h-6 w-6" />
          </div>
          <h3 className="text-base font-bold text-slate-900">Zero Applications Tracked</h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            You have not applied to any jobs or recorded any interviews yet. All mock candidate records have been removed. As you bookmark opportunities in search or mark jobs as applied, your real lifecycle will be reflected below.
          </p>
          <button
            onClick={() => onNavigate('jobs')}
            className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold transition"
          >
            Find Real Opportunities to Apply
          </button>
        </div>
      )}

      {/* Kanban Pipeline Board */}
      {!loading && (
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          {STATUS_COLUMNS.map(col => {
            const colApps = applications.filter(a => (a.status || 'saved').toLowerCase() === col.id);
            const Icon = col.icon;

            return (
              <div
                key={col.id}
                className="bg-slate-100/70 rounded-2xl p-4 flex flex-col min-h-[420px] border border-slate-200/80"
              >
                {/* Column Header */}
                <div className="flex items-center justify-between pb-3 mb-3 border-b border-slate-200">
                  <div className="flex items-center space-x-1.5">
                    <Icon className="h-3.5 w-3.5 text-slate-500" />
                    <span className="font-bold text-xs uppercase tracking-wider text-slate-800">{col.label}</span>
                  </div>
                  <span className="text-[11px] font-bold px-2 py-0.5 rounded-full bg-white text-slate-700 shadow-2xs">
                    {colApps.length}
                  </span>
                </div>

                {/* Cards in this column */}
                <div className="space-y-3 flex-1">
                  {colApps.map(app => (
                    <div
                      key={app.id}
                      className="bg-white rounded-xl p-3.5 border border-slate-200 shadow-xs hover:border-slate-300 transition space-y-2.5"
                    >
                      <div>
                        <h4 className="text-sm font-bold text-slate-900 leading-snug">{app.job_title}</h4>
                        <p className="text-xs text-slate-500 font-medium flex items-center space-x-1 mt-0.5">
                          <Building className="h-3 w-3 text-slate-400" />
                          <span>{app.company}</span>
                        </p>
                      </div>

                      {app.interview_date && (
                        <div className="text-[11px] bg-amber-50 p-1.5 rounded border border-amber-200 text-amber-800 font-semibold flex items-center space-x-1">
                          <Calendar className="h-3 w-3" />
                          <span>Interview: {app.interview_date} ({app.interview_round || 'Round'})</span>
                        </div>
                      )}

                      {app.notes && (
                        <p className="text-xs text-slate-600 bg-slate-50 p-2 rounded-lg border border-slate-100">
                          {app.notes}
                        </p>
                      )}

                      <div className="pt-2 border-t border-slate-100 flex items-center justify-between">
                        <select
                          value={app.status}
                          onChange={(e) => handleStatusChange(app.id, e.target.value)}
                          className="text-[11px] font-semibold rounded-lg bg-slate-100 text-slate-700 px-2 py-1 border border-slate-200 focus:outline-none"
                        >
                          <option value="saved">Saved</option>
                          <option value="applied">Applied</option>
                          <option value="interviewing">Interviewing</option>
                          <option value="offered">Offered</option>
                          <option value="rejected">Archived</option>
                        </select>

                        <button
                          onClick={() => handleDelete(app.id)}
                          className="text-slate-400 hover:text-rose-600 transition p-1"
                          title="Delete application"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  ))}

                  {colApps.length === 0 && (
                    <div className="h-28 flex items-center justify-center border-2 border-dashed border-slate-200 rounded-xl text-center p-3">
                      <span className="text-xs text-slate-400">Zero entries</span>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
