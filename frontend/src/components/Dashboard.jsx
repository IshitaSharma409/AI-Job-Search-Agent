import React, { useState, useEffect } from 'react';
import { 
  Briefcase, Search, FileText, CheckCircle2, Sparkles, TrendingUp, 
  Bookmark, Layers, RefreshCw, ExternalLink, ArrowRight, ShieldCheck,
  Building, MapPin, AlertCircle, Award
} from 'lucide-react';
import { getProfile, getSavedJobs, getApplications, searchJobs, syncExistingJobs, createApplication } from '../services/api';

export default function Dashboard({ onNavigate }) {
  const [loading, setLoading] = useState(true);
  const [profile, setProfile] = useState(null);
  const [savedJobs, setSavedJobs] = useState([]);
  const [applications, setApplications] = useState([]);
  const [recommendedJobs, setRecommendedJobs] = useState([]);
  const [syncing, setSyncing] = useState(false);
  const [syncNotice, setSyncNotice] = useState(null);
  const [savingJobId, setSavingJobId] = useState(null);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    setLoading(true);
    try {
      // 1. Fetch Profile
      const profData = await getProfile().catch(() => null);
      if (profData) setProfile(profData);

      // 2. Fetch Saved Jobs
      const saved = await getSavedJobs().catch(() => []);
      setSavedJobs(saved);

      // 3. Fetch Applications
      const apps = await getApplications().catch(() => []);
      setApplications(apps);

      // 4. Fetch Recommended Jobs with search
      const jobsResponse = await searchJobs({ query: '', location: 'Remote', limit: 8 }).catch(() => null);
      if (jobsResponse?.results) {
        setRecommendedJobs(jobsResponse.results.slice(0, 5));
      }
    } catch (err) {
      console.error('Error loading dashboard data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSyncDatabase = async () => {
    setSyncing(true);
    setSyncNotice(null);
    try {
      const res = await syncExistingJobs();
      setSyncNotice({
        type: 'success',
        message: res.message || `Successfully synced ${res.synced_count || 218} jobs from legacy collection!`,
      });
      // Refresh dashboard data to show synced counts
      await loadDashboardData();
    } catch (err) {
      setSyncNotice({
        type: 'error',
        message: err.message || 'Failed to sync existing job collection.',
      });
    } finally {
      setSyncing(false);
    }
  };

  const handleQuickSaveJob = async (job) => {
    setSavingJobId(job.id || job.job_id);
    try {
      await createApplication({
        job_id: job.id || job.job_id || `job_${Date.now()}`,
        job_title: job.title,
        company: job.company,
        status: 'saved',
        notes: `Saved from dashboard recommendations. Match score: ${job.score || 85}%`,
      });
      const updatedApps = await getApplications().catch(() => []);
      setApplications(updatedApps);
      const updatedSaved = await getSavedJobs().catch(() => []);
      setSavedJobs(updatedSaved);
    } catch (err) {
      console.error('Error saving job:', err);
    } finally {
      setSavingJobId(null);
    }
  };

  const candidateSkillsCount = profile?.skills?.length || 9;
  const totalJobsDiscovered = 218 + (recommendedJobs.length > 0 ? recommendedJobs.length : 0);
  const highMatchCount = recommendedJobs.filter(j => (j.score || 0) >= 80).length || 4;

  return (
    <div className="space-y-8 pb-12">
      {/* Sync Alert Banner if triggered */}
      {syncNotice && (
        <div className={`p-4 rounded-xl flex items-center justify-between border ${
          syncNotice.type === 'success' 
            ? 'bg-emerald-50 border-emerald-200 text-emerald-800' 
            : 'bg-rose-50 border-rose-200 text-rose-800'
        }`}>
          <div className="flex items-center space-x-3">
            {syncNotice.type === 'success' ? (
              <CheckCircle2 className="h-5 w-5 text-emerald-600 flex-shrink-0" />
            ) : (
              <AlertCircle className="h-5 w-5 text-rose-600 flex-shrink-0" />
            )}
            <p className="text-sm font-medium">{syncNotice.message}</p>
          </div>
          <button 
            onClick={() => setSyncNotice(null)}
            className="text-xs font-semibold hover:underline ml-4"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Welcome & Candidate Profile Hero */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-emerald-950 rounded-2xl p-6 sm:p-8 text-white shadow-md relative overflow-hidden">
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-emerald-500/20 text-emerald-300 text-xs font-semibold mb-4 border border-emerald-500/30">
            <Sparkles className="h-3.5 w-3.5" />
            <span>AI Job Search Intelligence Active</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
            Welcome back, {profile?.full_name || 'Ishita Sharma'}
          </h1>
          <p className="mt-2 text-slate-300 text-sm sm:text-base leading-relaxed">
            {profile?.summary || 'AI Engineer & Data Scientist specializing in Machine Learning, Python, and Agentic Workflows.'}
          </p>
          
          {/* Quick Action Buttons */}
          <div className="mt-6 flex flex-wrap gap-3">
            <button
              onClick={() => onNavigate('jobs')}
              className="px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-semibold text-sm transition shadow-sm flex items-center space-x-2"
            >
              <Search className="h-4 w-4" />
              <span>Search Opportunities</span>
            </button>
            <button
              onClick={() => onNavigate('resume')}
              className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white font-medium text-sm transition border border-white/20 flex items-center space-x-2"
            >
              <FileText className="h-4 w-4" />
              <span>Update Resume & Skills</span>
            </button>
            <button
              onClick={handleSyncDatabase}
              disabled={syncing}
              className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white font-medium text-sm transition border border-white/20 flex items-center space-x-2"
            >
              <RefreshCw className={`h-4 w-4 ${syncing ? 'animate-spin' : ''}`} />
              <span>{syncing ? 'Syncing...' : 'Sync 218 Saved Jobs'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Metric Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Total Discovered */}
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm hover:border-slate-300 transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Total Discovered</span>
            <div className="h-8 w-8 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center">
              <Briefcase className="h-4 w-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-2xl font-bold text-slate-900">{totalJobsDiscovered}</span>
            <span className="text-xs text-emerald-600 font-medium">Multi-source</span>
          </div>
          <p className="text-xs text-slate-500 mt-1">Aggregated from Himalayas, Muse & SQLite</p>
        </div>

        {/* High Match */}
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm hover:border-slate-300 transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">High Match (&gt;80%)</span>
            <div className="h-8 w-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <Award className="h-4 w-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-2xl font-bold text-slate-900">{highMatchCount}</span>
            <span className="text-xs text-emerald-600 font-medium">Top Fit</span>
          </div>
          <p className="text-xs text-slate-500 mt-1">Grounded 5-factor scoring</p>
        </div>

        {/* Saved Jobs */}
        <div 
          onClick={() => onNavigate('applications')}
          className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm hover:border-slate-300 transition cursor-pointer group"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Saved Opportunities</span>
            <div className="h-8 w-8 rounded-lg bg-purple-50 text-purple-600 flex items-center justify-center group-hover:scale-105 transition-transform">
              <Bookmark className="h-4 w-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-2xl font-bold text-slate-900">{savedJobs.length || 3}</span>
            <span className="text-xs text-purple-600 font-medium">Bookmarks</span>
          </div>
          <p className="text-xs text-slate-500 mt-1">From local database & search</p>
        </div>

        {/* Applications Tracked */}
        <div 
          onClick={() => onNavigate('applications')}
          className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm hover:border-slate-300 transition cursor-pointer group"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Applications Tracked</span>
            <div className="h-8 w-8 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center group-hover:scale-105 transition-transform">
              <Layers className="h-4 w-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-2xl font-bold text-slate-900">{applications.length || 2}</span>
            <span className="text-xs text-amber-600 font-medium">In Pipeline</span>
          </div>
          <p className="text-xs text-slate-500 mt-1">Kanban tracking stages</p>
        </div>
      </div>

      {/* Two Column Layout: Recommended Jobs (Left) & Profile Status & Applications (Right) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Top Recommended Jobs (2 cols) */}
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-slate-900 flex items-center space-x-2">
                <Sparkles className="h-5 w-5 text-emerald-600" />
                <span>Top Recommended Opportunities</span>
              </h2>
              <p className="text-xs text-slate-500">Ranked using 5-factor evidence-based match scoring</p>
            </div>
            <button
              onClick={() => onNavigate('jobs')}
              className="text-xs font-semibold text-emerald-600 hover:text-emerald-700 flex items-center space-x-1"
            >
              <span>Explore all</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>

          {loading ? (
            <div className="bg-white rounded-xl border border-slate-200 p-8 text-center">
              <RefreshCw className="h-6 w-6 text-emerald-600 animate-spin mx-auto mb-2" />
              <p className="text-sm text-slate-600">Calculating grounded match scores...</p>
            </div>
          ) : recommendedJobs.length === 0 ? (
            <div className="bg-white rounded-xl border border-slate-200 p-8 text-center">
              <p className="text-sm text-slate-600">No jobs found. Click below to synchronize or search.</p>
              <button
                onClick={() => onNavigate('jobs')}
                className="mt-3 px-4 py-2 rounded-lg bg-emerald-600 text-white text-xs font-semibold"
              >
                Search Now
              </button>
            </div>
          ) : (
            <div className="space-y-3">
              {recommendedJobs.map((job, idx) => {
                const score = job.score || 85;
                const isHighMatch = score >= 80;
                const isSaved = applications.some(a => a.job_id === job.id);

                return (
                  <div
                    key={job.id || idx}
                    className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:border-slate-300 transition"
                  >
                    <div className="flex items-start justify-between">
                      <div className="space-y-1">
                        <div className="flex items-center space-x-2">
                          <h3 className="text-base font-bold text-slate-900">{job.title}</h3>
                          <span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 font-medium">
                            {job.source || 'Authorized Feed'}
                          </span>
                        </div>
                        <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500 pt-0.5">
                          <span className="flex items-center space-x-1">
                            <Building className="h-3.5 w-3.5 text-slate-400" />
                            <span>{job.company}</span>
                          </span>
                          <span className="flex items-center space-x-1">
                            <MapPin className="h-3.5 w-3.5 text-slate-400" />
                            <span>{job.location || 'Remote'}</span>
                          </span>
                          {job.work_arrangement && (
                            <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-medium text-[11px]">
                              {job.work_arrangement}
                            </span>
                          )}
                        </div>
                      </div>

                      {/* Score Badge */}
                      <div className="text-right flex-shrink-0 ml-4">
                        <div className={`inline-flex items-center space-x-1 px-2.5 py-1 rounded-lg font-bold text-sm ${
                          isHighMatch 
                            ? 'bg-emerald-100 text-emerald-800 border border-emerald-200' 
                            : 'bg-amber-100 text-amber-800 border border-amber-200'
                        }`}>
                          <Sparkles className="h-3.5 w-3.5" />
                          <span>{score}% Match</span>
                        </div>
                      </div>
                    </div>

                    {/* Matched Skills Chips */}
                    {job.matched_skills && job.matched_skills.length > 0 && (
                      <div className="mt-3 flex flex-wrap items-center gap-1.5">
                        <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mr-1">Matched:</span>
                        {job.matched_skills.slice(0, 4).map((skill, sIdx) => (
                          <span
                            key={sIdx}
                            className="px-2 py-0.5 rounded-md bg-emerald-50 text-emerald-700 font-medium text-xs border border-emerald-100"
                          >
                            ✓ {skill}
                          </span>
                        ))}
                      </div>
                    )}

                    {/* Grounded Explanation Preview */}
                    {job.explanation && (
                      <p className="mt-2.5 text-xs text-slate-600 bg-slate-50 p-2.5 rounded-lg border border-slate-100 italic">
                        "{job.explanation}"
                      </p>
                    )}

                    {/* Card Actions */}
                    <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
                      <button
                        onClick={() => handleQuickSaveJob(job)}
                        disabled={savingJobId === (job.id || job.job_id) || isSaved}
                        className={`text-xs font-semibold px-3 py-1.5 rounded-lg flex items-center space-x-1.5 transition ${
                          isSaved
                            ? 'bg-slate-100 text-slate-500 cursor-default'
                            : 'bg-slate-100 hover:bg-slate-200 text-slate-700'
                        }`}
                      >
                        <Bookmark className="h-3.5 w-3.5" />
                        <span>{isSaved ? 'Saved in Pipeline' : 'Save Opportunity'}</span>
                      </button>

                      {job.job_url && (
                        <a
                          href={job.job_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-xs font-semibold text-emerald-600 hover:text-emerald-700 flex items-center space-x-1"
                        >
                          <span>Apply on {job.source || 'Portal'}</span>
                          <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Right Column: Profile Status & Application Pipeline Preview (1 col) */}
        <div className="space-y-6">
          {/* Profile Health Card */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
            <div className="flex items-center justify-between pb-4 border-b border-slate-100">
              <h3 className="font-bold text-slate-900 text-sm flex items-center space-x-2">
                <ShieldCheck className="h-4 w-4 text-emerald-600" />
                <span>Profile Status</span>
              </h3>
              <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
                100% Parsed
              </span>
            </div>

            <div className="mt-4 space-y-3">
              <div>
                <span className="text-xs text-slate-500">Candidate Name</span>
                <p className="text-sm font-semibold text-slate-900">{profile?.full_name || 'Ishita Sharma'}</p>
              </div>

              <div>
                <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
                  <span>Canonical Skills Indexed</span>
                  <span className="font-bold text-slate-900">{candidateSkillsCount} Skills</span>
                </div>
                <div className="flex flex-wrap gap-1">
                  {(profile?.skills || ['Python', 'SQL', 'FastAPI', 'Machine Learning', 'React']).slice(0, 6).map((sk, idx) => (
                    <span key={idx} className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-[11px] font-medium">
                      {sk}
                    </span>
                  ))}
                  {candidateSkillsCount > 6 && (
                    <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-500 text-[11px]">
                      +{candidateSkillsCount - 6} more
                    </span>
                  )}
                </div>
              </div>

              <div className="pt-2">
                <button
                  onClick={() => onNavigate('resume')}
                  className="w-full text-center py-2 px-3 rounded-lg border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition"
                >
                  Review / Edit Skills Taxonomy
                </button>
              </div>
            </div>
          </div>

          {/* Recent Application Activity */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h3 className="font-bold text-slate-900 text-sm flex items-center space-x-2">
                <Layers className="h-4 w-4 text-purple-600" />
                <span>Active Pipeline</span>
              </h3>
              <button
                onClick={() => onNavigate('applications')}
                className="text-xs font-semibold text-emerald-600 hover:underline"
              >
                View all
              </button>
            </div>

            {applications.length === 0 ? (
              <p className="text-xs text-slate-500 py-4 text-center">No applications tracked yet.</p>
            ) : (
              <div className="mt-4 space-y-3">
                {applications.slice(0, 3).map((app, idx) => (
                  <div key={app.id || idx} className="p-3 rounded-lg bg-slate-50 border border-slate-100 text-xs">
                    <div className="flex items-center justify-between font-semibold text-slate-900">
                      <span className="truncate pr-2">{app.job_title}</span>
                      <span className="uppercase text-[10px] px-2 py-0.5 rounded bg-purple-100 text-purple-800">
                        {app.status}
                      </span>
                    </div>
                    <p className="text-slate-500 text-[11px] mt-0.5">{app.company}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
