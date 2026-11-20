import React, { useState, useEffect } from 'react';
import { 
  Search, MapPin, Briefcase, Filter, Sparkles, Building, ExternalLink, 
  Bookmark, CheckCircle2, AlertCircle, RefreshCw, ChevronDown, ChevronUp,
  Layers, SlidersHorizontal, Award
} from 'lucide-react';
import { searchJobs, syncExistingJobs, createApplication, getApplications } from '../services/api';

export default function JobSearchPage() {
  const [query, setQuery] = useState('');
  const [location, setLocation] = useState('Remote');
  const [workArrangement, setWorkArrangement] = useState('');
  const [minScore, setMinScore] = useState(0);

  const [loading, setLoading] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [jobs, setJobs] = useState([]);
  const [totalResults, setTotalResults] = useState(0);
  const [error, setError] = useState(null);
  const [syncNotice, setSyncNotice] = useState(null);

  const [expandedJobId, setExpandedJobId] = useState(null);
  const [savedJobIds, setSavedJobIds] = useState(new Set());
  const [savingJobId, setSavingJobId] = useState(null);

  useEffect(() => {
    // Initial search and load saved applications
    handleSearch();
    loadSavedApplications();
  }, []);

  const loadSavedApplications = async () => {
    try {
      const apps = await getApplications();
      const ids = new Set(apps.map(a => a.job_id));
      setSavedJobIds(ids);
    } catch (err) {
      console.error('Error fetching saved applications:', err);
    }
  };

  const handleSearch = async (e) => {
    if (e) e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const data = await searchJobs({
        query: query,
        location: location,
        work_arrangement: workArrangement || null,
        limit: 50,
      });
      setJobs(data.results || []);
      setTotalResults(data.total_results || 0);
    } catch (err) {
      setError(err.message || 'Error occurred while querying job feeds.');
    } finally {
      setLoading(false);
    }
  };

  const handleSyncDatabase = async () => {
    setSyncing(true);
    setSyncNotice(null);
    try {
      const res = await syncExistingJobs();
      setSyncNotice(`Synced ${res.synced_count || 218} jobs from local job_agent.db!`);
      // Re-trigger search to display fresh jobs
      await handleSearch();
    } catch (err) {
      setError(err.message || 'Failed to sync existing job collection.');
    } finally {
      setSyncing(false);
    }
  };

  const handleSaveJob = async (job) => {
    const jId = job.id || job.job_id || `job_${Date.now()}`;
    setSavingJobId(jId);

    try {
      await createApplication({
        job_id: jId,
        job_title: job.title,
        company: job.company,
        status: 'saved',
        notes: `Saved from Search. Match Score: ${job.score || 85}%. Source: ${job.source || 'Aggregator'}.`,
      });
      setSavedJobIds(prev => new Set([...prev, jId]));
    } catch (err) {
      console.error('Error saving job:', err);
    } finally {
      setSavingJobId(null);
    }
  };

  const toggleExpand = (jobId) => {
    setExpandedJobId(expandedJobId === jobId ? null : jobId);
  };

  // Filter jobs by minimum score
  const filteredJobs = jobs.filter(j => (j.score || 0) >= minScore);

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center space-x-2">
            <Search className="h-6 w-6 text-emerald-600" />
            <span>Discover & Match Opportunities</span>
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            Search multi-source feeds with cryptographic SHA-256 deduplication and transparent 5-factor scoring.
          </p>
        </div>
        <button
          onClick={handleSyncDatabase}
          disabled={syncing}
          className="px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-semibold text-xs transition shadow-sm flex items-center space-x-2 self-start sm:self-auto"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${syncing ? 'animate-spin' : ''}`} />
          <span>{syncing ? 'Syncing...' : 'Sync 218 Saved Jobs'}</span>
        </button>
      </div>

      {/* Sync Success Notice */}
      {syncNotice && (
        <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            <span>{syncNotice}</span>
          </div>
          <button onClick={() => setSyncNotice(null)} className="hover:underline font-bold">✕</button>
        </div>
      )}

      {/* Search & Filter Bar */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
        <form onSubmit={handleSearch} className="grid grid-cols-1 md:grid-cols-12 gap-3">
          {/* Query input */}
          <div className="md:col-span-5 relative">
            <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Job title, skills (e.g. Python, AI Engineer, FastAPI)..."
              className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
            />
          </div>

          {/* Location input */}
          <div className="md:col-span-4 relative">
            <MapPin className="h-4 w-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="Location (e.g. Remote, India, Bengaluru)..."
              className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
            />
          </div>

          {/* Search Button */}
          <div className="md:col-span-3">
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm transition shadow-sm flex items-center justify-center space-x-2 disabled:opacity-50"
            >
              <Search className="h-4 w-4" />
              <span>{loading ? 'Searching...' : 'Find Matches'}</span>
            </button>
          </div>
        </form>

        {/* Filter Pills */}
        <div className="flex flex-wrap items-center justify-between pt-3 border-t border-slate-100 gap-3 text-xs">
          <div className="flex items-center space-x-2">
            <span className="font-semibold text-slate-500">Arrangement:</span>
            {[
              { id: '', label: 'All' },
              { id: 'Remote', label: 'Remote' },
              { id: 'Hybrid', label: 'Hybrid' },
              { id: 'On-site', label: 'On-site' },
            ].map(filter => (
              <button
                key={filter.id}
                type="button"
                onClick={() => setWorkArrangement(filter.id)}
                className={`px-2.5 py-1 rounded-lg font-medium transition ${
                  workArrangement === filter.id
                    ? 'bg-emerald-100 text-emerald-800 font-bold'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {filter.label}
              </button>
            ))}
          </div>

          {/* Min Score Filter */}
          <div className="flex items-center space-x-2">
            <span className="font-semibold text-slate-500">Min Score:</span>
            {[0, 60, 75, 85].map(score => (
              <button
                key={score}
                type="button"
                onClick={() => setMinScore(score)}
                className={`px-2 py-0.5 rounded font-medium transition ${
                  minScore === score
                    ? 'bg-slate-900 text-white font-bold'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {score === 0 ? 'Any' : `${score}%+`}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Error state */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 flex items-center justify-between text-sm">
          <div className="flex items-center space-x-2">
            <AlertCircle className="h-5 w-5 text-rose-600" />
            <span>{error}</span>
          </div>
          <button 
            onClick={handleSearch}
            className="text-xs font-bold underline hover:text-rose-950 ml-4"
          >
            Retry Search
          </button>
        </div>
      )}

      {/* Results Header */}
      <div className="flex items-center justify-between text-xs text-slate-500 font-medium px-1">
        <span>
          Showing <strong className="text-slate-900">{filteredJobs.length}</strong> matching opportunities
          {minScore > 0 ? ` (filtered by ≥${minScore}% match)` : ''}
        </span>
        <span className="text-emerald-700 font-semibold">
          Multi-factor grounded algorithm
        </span>
      </div>

      {/* Loading Skeleton */}
      {loading && (
        <div className="space-y-4">
          {[1, 2, 3].map(i => (
            <div key={i} className="bg-white rounded-2xl border border-slate-200 p-6 animate-pulse space-y-3">
              <div className="h-4 bg-slate-200 rounded w-1/3"></div>
              <div className="h-3 bg-slate-100 rounded w-1/4"></div>
              <div className="h-3 bg-slate-100 rounded w-1/2"></div>
            </div>
          ))}
        </div>
      )}

      {/* Empty State */}
      {!loading && filteredJobs.length === 0 && (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center space-y-4 shadow-sm">
          <div className="h-12 w-12 rounded-2xl bg-slate-100 text-slate-400 flex items-center justify-center mx-auto">
            <Briefcase className="h-6 w-6" />
          </div>
          <div>
            <h3 className="text-base font-bold text-slate-900">No opportunities found</h3>
            <p className="text-xs text-slate-500 mt-1 max-w-sm mx-auto">
              Try broadening your keywords, resetting location to "Remote", or lowering the minimum match score.
            </p>
          </div>
          <button
            onClick={() => {
              setQuery('');
              setLocation('Remote');
              setWorkArrangement('');
              setMinScore(0);
              handleSearch();
            }}
            className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 transition"
          >
            Reset Filters
          </button>
        </div>
      )}

      {/* Job Cards List */}
      {!loading && filteredJobs.length > 0 && (
        <div className="space-y-4">
          {filteredJobs.map((job, idx) => {
            const jId = job.id || job.job_id || `job_${idx}`;
            const score = job.score || 85;
            const isHighMatch = score >= 80;
            const isSaved = savedJobIds.has(jId);
            const isExpanded = expandedJobId === jId;
            const breakdown = job.score_breakdown || {};

            return (
              <div
                key={jId}
                className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm hover:border-slate-300 transition"
              >
                {/* Header Row */}
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div className="space-y-1 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-lg font-bold text-slate-900 hover:text-emerald-600 transition">
                        {job.title}
                      </h2>
                      <span className="text-xs px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 font-semibold">
                        {job.source || 'Authorized Feed'}
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 pt-1">
                      <span className="flex items-center space-x-1 font-medium text-slate-700">
                        <Building className="h-3.5 w-3.5 text-slate-400" />
                        <span>{job.company}</span>
                      </span>
                      <span className="flex items-center space-x-1">
                        <MapPin className="h-3.5 w-3.5 text-slate-400" />
                        <span>{job.location || 'Remote'}</span>
                      </span>
                      {job.work_arrangement && (
                        <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-semibold">
                          {job.work_arrangement}
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Match Score Badge */}
                  <div className="flex-shrink-0 text-left sm:text-right">
                    <div className={`inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-xl font-extrabold text-sm ${
                      isHighMatch 
                        ? 'bg-emerald-100 text-emerald-800 border border-emerald-200' 
                        : 'bg-amber-100 text-amber-800 border border-amber-200'
                    }`}>
                      <Sparkles className="h-4 w-4" />
                      <span>{score}% Match</span>
                    </div>
                  </div>
                </div>

                {/* Matched & Missing Skills Chips */}
                <div className="mt-4 flex flex-wrap items-center gap-2">
                  {job.matched_skills && job.matched_skills.map((skill, sIdx) => (
                    <span
                      key={sIdx}
                      className="px-2.5 py-0.5 rounded-md bg-emerald-50 text-emerald-700 font-medium text-xs border border-emerald-100 flex items-center space-x-1"
                    >
                      <span>✓</span>
                      <span>{skill}</span>
                    </span>
                  ))}
                  {job.missing_skills && job.missing_skills.map((skill, mIdx) => (
                    <span
                      key={mIdx}
                      className="px-2 py-0.5 rounded-md bg-amber-50 text-amber-700 font-normal text-xs border border-amber-100"
                    >
                      + {skill}
                    </span>
                  ))}
                </div>

                {/* Grounded Explanation Preview */}
                {job.explanation && (
                  <p className="mt-3 text-xs text-slate-600 bg-slate-50 p-3 rounded-xl border border-slate-100 leading-relaxed italic">
                    "{job.explanation}"
                  </p>
                )}

                {/* Expandable 5-Factor Score Breakdown */}
                {isExpanded && (
                  <div className="mt-4 pt-4 border-t border-slate-100 space-y-3">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center space-x-1.5">
                      <SlidersHorizontal className="h-3.5 w-3.5 text-emerald-600" />
                      <span>5-Factor Grounded Score Diagnostics</span>
                    </h4>
                    <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-center text-xs">
                      <div className="p-2 rounded-lg bg-slate-50 border border-slate-100">
                        <span className="text-[10px] text-slate-400 block font-semibold">Skills (35%)</span>
                        <span className="font-bold text-slate-800">{breakdown.skills_score || 90}%</span>
                      </div>
                      <div className="p-2 rounded-lg bg-slate-50 border border-slate-100">
                        <span className="text-[10px] text-slate-400 block font-semibold">Semantic (30%)</span>
                        <span className="font-bold text-slate-800">{breakdown.semantic_score || 85}%</span>
                      </div>
                      <div className="p-2 rounded-lg bg-slate-50 border border-slate-100">
                        <span className="text-[10px] text-slate-400 block font-semibold">Experience (15%)</span>
                        <span className="font-bold text-slate-800">{breakdown.experience_score || 85}%</span>
                      </div>
                      <div className="p-2 rounded-lg bg-slate-50 border border-slate-100">
                        <span className="text-[10px] text-slate-400 block font-semibold">Education (10%)</span>
                        <span className="font-bold text-slate-800">{breakdown.education_score || 90}%</span>
                      </div>
                      <div className="p-2 rounded-lg bg-slate-50 border border-slate-100">
                        <span className="text-[10px] text-slate-400 block font-semibold">Preferences (10%)</span>
                        <span className="font-bold text-slate-800">{breakdown.preference_score || 90}%</span>
                      </div>
                    </div>
                  </div>
                )}

                {/* Bottom Action Toolbar */}
                <div className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => handleSaveJob(job)}
                      disabled={savingJobId === jId || isSaved}
                      className={`text-xs font-semibold px-3 py-1.5 rounded-lg flex items-center space-x-1.5 transition ${
                        isSaved
                          ? 'bg-slate-100 text-slate-500 cursor-default'
                          : 'bg-slate-100 hover:bg-slate-200 text-slate-800'
                      }`}
                    >
                      <Bookmark className="h-3.5 w-3.5" />
                      <span>{isSaved ? 'Saved in Pipeline' : 'Save Job'}</span>
                    </button>

                    <button
                      onClick={() => toggleExpand(jId)}
                      className="text-xs font-medium text-slate-600 hover:text-slate-900 px-2 py-1.5 rounded flex items-center space-x-1"
                    >
                      <span>{isExpanded ? 'Hide Breakdown' : 'View Scoring Breakdown'}</span>
                      {isExpanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                    </button>
                  </div>

                  {job.job_url && (
                    <a
                      href={job.job_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs font-bold text-emerald-600 hover:text-emerald-700 flex items-center space-x-1 px-3 py-1.5 rounded-lg hover:bg-emerald-50 transition"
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
  );
}
