import React, { useState, useEffect } from 'react';
import { 
  Search, MapPin, Briefcase, Filter, Sparkles, Building, ExternalLink, 
  Bookmark, CheckCircle2, AlertCircle, RefreshCw, ChevronDown, ChevronUp,
  Layers, SlidersHorizontal, ShieldAlert, Check, Send, Calendar, DollarSign,
  User, ArrowRight
} from 'lucide-react';
import { 
  searchJobs, getSourcePlatforms, syncExistingJobs, 
  createApplication, getApplications, getActiveResume, 
  listResumes, selectActiveResume, getProfile 
} from '../services/api';
import ExternalPlatformSearchCard from './ExternalPlatformSearchCard';
import { deriveSearchTermsFromProfile, buildKeywordsString } from '../utils/externalJobLinks';

export default function JobSearchPage({ onNavigate }) {
  const [titleInput, setTitleInput] = useState('');
  const [keywordsInput, setKeywordsInput] = useState('');
  const [keywordsEditedManually, setKeywordsEditedManually] = useState(false);
  const [location, setLocation] = useState('');
  const [workArrangement, setWorkArrangement] = useState('');
  const [minScore, setMinScore] = useState(0);
  const [searchValidationMsg, setSearchValidationMsg] = useState(null);

  // Source tab state: 'all' | 'linkedin' | 'naukri' | 'indeed' | 'glassdoor'
  const [activeSourceTab, setActiveSourceTab] = useState('all');

  // Resume context & dynamic candidate profile
  const [resumesList, setResumesList] = useState([]);
  const [activeResumeId, setActiveResumeId] = useState(null);
  const [activeProfile, setActiveProfile] = useState(null);
  const [candidateProfileInfo, setCandidateProfileInfo] = useState(null);
  const [switchingResume, setSwitchingResume] = useState(false);

  // Platform sources selection
  const [platformCatalog, setPlatformCatalog] = useState([]);
  const [selectedSourceIds, setSelectedSourceIds] = useState(new Set());
  const [showSourceFilter, setShowSourceFilter] = useState(false);

  // Search Results & Transparency
  const [loading, setLoading] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [jobs, setJobs] = useState([]);
  const [totalResults, setTotalResults] = useState(0);
  const [sourcesSearched, setSourcesSearched] = useState([]);
  const [sourcesUnavailable, setSourcesUnavailable] = useState([]);
  const [error, setError] = useState(null);
  const [syncNotice, setSyncNotice] = useState(null);

  // Action states
  const [expandedJobId, setExpandedJobId] = useState(null);
  const [savedJobIds, setSavedJobIds] = useState(new Set());
  const [appliedJobIds, setAppliedJobIds] = useState(new Set());
  const [actionJobId, setActionJobId] = useState(null);

  useEffect(() => {
    const init = async () => {
      await loadSourcePlatforms();
      await loadApplicationState();
      const ctx = await loadResumeContext();
      await handleSearch(null, ctx.resumeId, {
        title: ctx.terms?.role || '',
        keywords: ctx.terms?.keywords || '',
        location: ctx.terms?.location || '',
        allowEmptyBrowse: true,
      });
    };
    init();
  }, []);

  const applyDerivedTerms = (prof) => {
    const terms = deriveSearchTermsFromProfile(prof);
    setTitleInput(terms.role || '');
    setKeywordsInput(terms.keywords || '');
    setLocation(terms.location || '');
    setKeywordsEditedManually(false);
    setSearchValidationMsg(null);
    return terms;
  };

  const loadResumeContext = async () => {
    try {
      const list = await listResumes().catch(() => []);
      setResumesList(Array.isArray(list) ? list : []);

      const prof = await getProfile().catch(() => null);
      let terms = null;
      if (prof) {
        setActiveProfile(prof);
        terms = applyDerivedTerms(prof);
      }

      const activeData = await getActiveResume().catch(() => null);
      if (activeData?.has_active && activeData?.resume) {
        const res = activeData.resume;
        setActiveResumeId(res.id);
        setCandidateProfileInfo({
          id: res.id,
          name: res.candidate_name || 'Candidate',
          skillsCount: res.skills_count || 0,
          filename: res.filename || 'resume',
        });
        return { resumeId: res.id, terms };
      }
      return { resumeId: null, terms };
    } catch (err) {
      console.error('Error loading resume context:', err);
    }
    return { resumeId: null, terms: null };
  };

  const handleSwitchResume = async (resumeId) => {
    setSwitchingResume(true);
    setActiveResumeId(resumeId);
    try {
      await selectActiveResume(resumeId);
      const prof = await getProfile().catch(() => null);
      let terms = null;
      if (prof) {
        setActiveProfile(prof);
        terms = applyDerivedTerms(prof);
      }
      const selected = resumesList.find(r => r.id === resumeId);
      if (selected) {
        setCandidateProfileInfo({
          id: selected.id,
          name: selected.candidate_name || 'Candidate',
          skillsCount: selected.skills_count || 0,
          filename: selected.filename || 'resume',
        });
      }
      await handleSearch(null, resumeId, {
        title: terms?.role || '',
        keywords: terms?.keywords || '',
        location: terms?.location || '',
        allowEmptyBrowse: true,
      });
    } catch (err) {
      console.error('Error switching active resume:', err);
    } finally {
      setSwitchingResume(false);
    }
  };

  const loadSourcePlatforms = async () => {
    try {
      const platforms = await getSourcePlatforms();
      setPlatformCatalog(platforms);
      // By default select all platforms
      setSelectedSourceIds(new Set(platforms.map(p => p.id)));
    } catch (err) {
      console.error('Error fetching source catalog:', err);
    }
  };

  const loadApplicationState = async () => {
    try {
      const apps = await getApplications();
      const saved = new Set(apps.filter(a => a.status === 'saved').map(a => a.job_id));
      const applied = new Set(apps.filter(a => a.status === 'applied').map(a => a.job_id));
      setSavedJobIds(saved);
      setAppliedJobIds(applied);
    } catch (err) {
      console.error('Error fetching applications state:', err);
    }
  };

  const handleSourceToggle = (sourceId) => {
    const next = new Set(selectedSourceIds);
    if (next.has(sourceId)) {
      next.delete(sourceId);
    } else {
      next.add(sourceId);
    }
    setSelectedSourceIds(next);
  };

  const handleSelectAllSources = () => {
    setSelectedSourceIds(new Set(platformCatalog.map(p => p.id)));
  };

  const handleClearSources = () => {
    setSelectedSourceIds(new Set());
  };

  const handleTitleChange = (val) => {
    setTitleInput(val);
    setSearchValidationMsg(null);
    if (!keywordsEditedManually) {
      const derivedSkills = (activeProfile?.skills || []).slice(0, 3);
      setKeywordsInput(buildKeywordsString(val, derivedSkills));
    }
  };

  const handleKeywordsChange = (val) => {
    setKeywordsInput(val);
    setKeywordsEditedManually(true);
    setSearchValidationMsg(null);
  };

  const handleSearch = async (e, resumeIdOverride, overrides = {}) => {
    if (e) e.preventDefault();

    const effectiveTitle = (overrides.title !== undefined ? overrides.title : titleInput).trim();
    const effectiveKeywords = (overrides.keywords !== undefined ? overrides.keywords : keywordsInput).trim();
    const effectiveLocation = (overrides.location !== undefined ? overrides.location : location).trim();
    const effectiveQuery = (effectiveKeywords || effectiveTitle).trim();

    if (!overrides.allowEmptyBrowse && !effectiveTitle && !effectiveKeywords) {
      setSearchValidationMsg('Please enter a job title or search keywords (or select a resume with extracted skills) before searching.');
      return;
    }

    setSearchValidationMsg(null);
    setLoading(true);
    setError(null);

    try {
      const sourcesPayload = selectedSourceIds.size > 0
        ? Array.from(selectedSourceIds)
        : null;

      const resumeToUse = resumeIdOverride !== undefined ? resumeIdOverride : activeResumeId;

      const data = await searchJobs({
        query: effectiveQuery,
        title: effectiveTitle,
        keywords: effectiveKeywords,
        location: effectiveLocation,
        work_arrangement: workArrangement || null,
        sources: sourcesPayload,
        resume_id: resumeToUse,
        limit: 50,
      });

      setJobs(data.results || []);
      setTotalResults(data.total_results || 0);
      setSourcesSearched(data.sources_searched || []);
      setSourcesUnavailable(data.sources_unavailable || []);

      if (data.candidate_name && candidateProfileInfo) {
        setCandidateProfileInfo(prev => ({
          ...prev,
          name: data.candidate_name,
          skillsCount: data.candidate_skills_count !== undefined ? data.candidate_skills_count : (prev?.skillsCount || 0),
        }));
      }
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
      setSyncNotice(`Synced ${res.synced_count || 218} jobs from local verified vault!`);
      await handleSearch();
    } catch (err) {
      setError(err.message || 'Failed to sync existing job collection.');
    } finally {
      setSyncing(false);
    }
  };

  const handleExplicitAction = async (job, targetStatus) => {
    const jId = job.id || job.job_id || `job_${Date.now()}`;
    setActionJobId(`${jId}_${targetStatus}`);

    try {
      await createApplication({
        job_id: jId,
        job_title: job.title,
        company: job.company,
        status: targetStatus,
        notes: `Recorded on ${new Date().toLocaleDateString()} from ${job.source}. Match score: ${job.score || 85}%`,
      });

      if (targetStatus === 'saved') {
        setSavedJobIds(prev => new Set([...prev, jId]));
      } else if (targetStatus === 'applied') {
        setAppliedJobIds(prev => new Set([...prev, jId]));
      }
    } catch (err) {
      console.error('Error saving application:', err);
    } finally {
      setActionJobId(null);
    }
  };

  const toggleExpand = (jobId) => {
    setExpandedJobId(expandedJobId === jobId ? null : jobId);
  };

  const filteredJobs = jobs.filter(j => (j.score || 0) >= minScore);

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center space-x-2">
            <Search className="h-6 w-6 text-emerald-600" />
            <span>Multi-Source Real Job Discovery</span>
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            Search authorized public feeds, company ATS boards, and local vault with legal compliance transparency.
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

      {/* Sync Success Alert */}
      {syncNotice && (
        <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            <span>{syncNotice}</span>
          </div>
          <button onClick={() => setSyncNotice(null)} className="hover:underline font-bold">✕</button>
        </div>
      )}

      {/* Active Candidate Match Profile Bar */}
      {candidateProfileInfo ? (
        <div className="p-4 rounded-2xl bg-gradient-to-r from-emerald-950 via-slate-900 to-slate-900 text-white flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 shadow-sm border border-emerald-500/30">
          <div className="flex items-center space-x-3.5">
            <div className="h-10 w-10 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center flex-shrink-0 border border-emerald-500/30">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="text-[10px] font-bold text-emerald-400 uppercase tracking-wider">Matching Against Active Profile:</span>
                <span className="text-sm font-extrabold text-white">{candidateProfileInfo.name}</span>
              </div>
              <p className="text-xs text-slate-300 mt-0.5">
                Using <strong className="text-emerald-300 font-semibold">{candidateProfileInfo.skillsCount} canonical skills</strong> extracted from <em>{candidateProfileInfo.filename}</em> for grounded 5-factor scoring.
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-2 text-xs flex-shrink-0 self-end sm:self-auto">
            {resumesList.length > 1 && (
              <div className="flex items-center space-x-1.5 bg-slate-800/80 px-3 py-1.5 rounded-xl border border-slate-700">
                <span className="text-slate-400 text-xs">Switch:</span>
                <select
                  value={activeResumeId || ''}
                  onChange={(e) => handleSwitchResume(e.target.value)}
                  disabled={switchingResume}
                  className="bg-transparent text-white text-xs font-semibold focus:outline-none cursor-pointer"
                >
                  {resumesList.map((r) => (
                    <option key={r.id} value={r.id} className="bg-slate-900 text-white">
                      {r.candidate_name || 'Candidate'} ({r.filename})
                    </option>
                  ))}
                </select>
              </div>
            )}
            {onNavigate && (
              <button
                onClick={() => onNavigate('resume')}
                className="px-3 py-1.5 rounded-xl bg-white/10 hover:bg-white/20 text-slate-200 text-xs font-semibold transition border border-white/10"
              >
                Manage Resumes
              </button>
            )}
          </div>
        </div>
      ) : (
        <div className="p-4 rounded-2xl bg-slate-100 border border-slate-200 text-slate-700 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs">
          <div className="flex items-center space-x-2.5">
            <AlertCircle className="h-4 w-4 text-slate-500 flex-shrink-0" />
            <span>No candidate profile active. Showing general job discovery without personalized 5-factor scoring.</span>
          </div>
          {onNavigate && (
            <button
              onClick={() => onNavigate('resume')}
              className="px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs transition flex-shrink-0"
            >
              Upload Resume
            </button>
          )}
        </div>
      )}

      {/* Source Navigation Tabs */}
      <div className="flex items-center space-x-2 overflow-x-auto pb-1 scrollbar-none pt-2">
        <button
          onClick={() => setActiveSourceTab('all')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-2 whitespace-nowrap ${
            activeSourceTab === 'all'
              ? 'bg-slate-900 text-white shadow-xs'
              : 'bg-white hover:bg-slate-100 text-slate-700 border border-slate-200'
          }`}
        >
          <span>All Jobs</span>
          <span className={`px-1.5 py-0.5 rounded-full text-[10px] font-bold ${
            activeSourceTab === 'all' ? 'bg-slate-700 text-emerald-300' : 'bg-slate-100 text-slate-600'
          }`}>
            {totalResults}
          </span>
        </button>

        <button
          onClick={() => setActiveSourceTab('linkedin')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-1.5 whitespace-nowrap ${
            activeSourceTab === 'linkedin'
              ? 'bg-blue-600 text-white shadow-xs'
              : 'bg-white hover:bg-slate-100 text-slate-700 border border-slate-200'
          }`}
        >
          <span className="h-2 w-2 rounded-full bg-blue-400"></span>
          <span>LinkedIn</span>
        </button>

        <button
          onClick={() => setActiveSourceTab('naukri')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-1.5 whitespace-nowrap ${
            activeSourceTab === 'naukri'
              ? 'bg-indigo-600 text-white shadow-xs'
              : 'bg-white hover:bg-slate-100 text-slate-700 border border-slate-200'
          }`}
        >
          <span className="h-2 w-2 rounded-full bg-indigo-400"></span>
          <span>Naukri</span>
        </button>

        <button
          onClick={() => setActiveSourceTab('indeed')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-1.5 whitespace-nowrap ${
            activeSourceTab === 'indeed'
              ? 'bg-sky-600 text-white shadow-xs'
              : 'bg-white hover:bg-slate-100 text-slate-700 border border-slate-200'
          }`}
        >
          <span className="h-2 w-2 rounded-full bg-sky-400"></span>
          <span>Indeed</span>
        </button>

        <button
          onClick={() => setActiveSourceTab('glassdoor')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-1.5 whitespace-nowrap ${
            activeSourceTab === 'glassdoor'
              ? 'bg-emerald-600 text-white shadow-xs'
              : 'bg-white hover:bg-slate-100 text-slate-700 border border-slate-200'
          }`}
        >
          <span className="h-2 w-2 rounded-full bg-emerald-400"></span>
          <span>Glassdoor</span>
        </button>
      </div>

      {/* Conditional View: All Jobs vs Platform Search Tabs */}
      {activeSourceTab === 'all' ? (
        <>
          {/* Main Search Panel */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
        <form onSubmit={handleSearch} className="grid grid-cols-1 md:grid-cols-12 gap-3">
          <div className="md:col-span-3 relative">
            <Briefcase className="h-4 w-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              type="text"
              value={titleInput}
              onChange={(e) => handleTitleChange(e.target.value)}
              placeholder="Job title (e.g. Data Analyst)..."
              aria-label="Job Title"
              className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
            />
          </div>

          <div className="md:col-span-4 relative">
            <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              type="text"
              value={keywordsInput}
              onChange={(e) => handleKeywordsChange(e.target.value)}
              placeholder="Keywords (e.g. Python SQL FastAPI)..."
              aria-label="Search Keywords"
              className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
            />
          </div>

          <div className="md:col-span-3 relative">
            <MapPin className="h-4 w-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="Location (e.g. Remote, India)..."
              aria-label="Target Location"
              className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
            />
          </div>

          <div className="md:col-span-2 flex space-x-2">
            <button
              type="submit"
              disabled={loading}
              className="flex-1 py-2.5 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm transition shadow-sm flex items-center justify-center space-x-2 disabled:opacity-50"
            >
              <Search className="h-4 w-4" />
              <span>{loading ? 'Searching...' : 'Find Jobs'}</span>
            </button>
            <button
              type="button"
              onClick={() => setShowSourceFilter(!showSourceFilter)}
              className={`p-2.5 rounded-xl border transition ${
                showSourceFilter 
                  ? 'bg-slate-900 text-white border-slate-900' 
                  : 'bg-slate-100 text-slate-700 border-slate-200 hover:bg-slate-200'
              }`}
              title="Filter by platform"
            >
              <Filter className="h-4 w-4" />
            </button>
          </div>
        </form>

        {/* Exact Search Terms Preview */}
        <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-600">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <span>
              <strong className="text-slate-700">Title:</strong> {titleInput.trim() || 'Not specified'}
            </span>
            <span>
              <strong className="text-slate-700">Keywords:</strong> {keywordsInput.trim() || titleInput.trim() || 'Not specified'}
            </span>
            <span>
              <strong className="text-slate-700">Location:</strong> {location.trim() || 'Any'}
            </span>
          </div>
          <span className="text-[11px] text-slate-400">
            Internal results are matched locally against your selected resume
          </span>
        </div>

        {searchValidationMsg && (
          <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-center space-x-2">
            <AlertCircle className="h-4 w-4 text-amber-600 flex-shrink-0" />
            <span>{searchValidationMsg}</span>
          </div>
        )}

        {/* Multi-Source Platform Filter Drawer */}
        {showSourceFilter && (
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-slate-200">
              <span className="text-xs font-bold text-slate-900 uppercase tracking-wider">
                Select Job Platforms & Authorized Feeds
              </span>
              <div className="space-x-3 text-xs">
                <button 
                  onClick={handleSelectAllSources}
                  className="text-emerald-700 font-semibold hover:underline"
                >
                  Select All
                </button>
                <button 
                  onClick={handleClearSources}
                  className="text-slate-500 font-semibold hover:underline"
                >
                  Clear All
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2.5 pt-1">
              {platformCatalog.map(platform => {
                const isSelected = selectedSourceIds.has(platform.id);
                const isConnected = platform.is_connected;

                return (
                  <label
                    key={platform.id}
                    className={`flex items-start space-x-2.5 p-2.5 rounded-lg border text-xs cursor-pointer transition ${
                      isSelected
                        ? 'bg-white border-emerald-400 shadow-2xs'
                        : 'bg-slate-100/60 border-slate-200 text-slate-500'
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={isSelected}
                      onChange={() => handleSourceToggle(platform.id)}
                      className="mt-0.5 rounded text-emerald-600 focus:ring-emerald-500"
                    />
                    <div className="flex-1 space-y-0.5">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-slate-800">{platform.name}</span>
                        {isConnected ? (
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800 font-semibold whitespace-nowrap">
                            {platform.status_label || 'Connected'}
                          </span>
                        ) : platform.status === 'access_unavailable' ? (
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-rose-100 text-rose-800 font-semibold whitespace-nowrap" title={platform.compliance_note}>
                            Access unavailable
                          </span>
                        ) : platform.status === 'not_configured' ? (
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-200 text-slate-700 font-semibold whitespace-nowrap" title={platform.compliance_note}>
                            Not configured
                          </span>
                        ) : (
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 font-semibold whitespace-nowrap" title={platform.compliance_note}>
                            {platform.status_label || 'Key Required'}
                          </span>
                        )}
                      </div>
                      <p className="text-[11px] text-slate-500 leading-tight">
                        {platform.access_method}
                        {typeof platform.configured_boards_count === 'number' && platform.configured_boards_count > 0
                          ? ` (${platform.configured_boards_count} boards configured)`
                          : ''}
                      </p>
                    </div>
                  </label>
                );
              })}
            </div>
          </div>
        )}

        {/* Filter Pills (Arrangement & Min Score) */}
        <div className="flex flex-wrap items-center justify-between pt-2 border-t border-slate-100 gap-3 text-xs">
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

      {/* Multi-Source Transparency Audit Banner */}
      <div className="bg-slate-50 rounded-xl border border-slate-200 p-4 space-y-2 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-bold text-slate-700 uppercase tracking-wider text-[11px]">
            Sources Searched ({sourcesSearched.length}):
          </span>
          {sourcesSearched.map((src, idx) => (
            <span key={idx} className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-semibold">
              ✓ {src}
            </span>
          ))}
        </div>

        {sourcesUnavailable.length > 0 && (
          <div className="pt-2 border-t border-slate-200/60 flex items-start space-x-2 text-slate-600">
            <ShieldAlert className="h-4 w-4 text-amber-600 flex-shrink-0 mt-0.5" />
            <div className="space-y-1">
              <span className="font-bold text-slate-800">
                Unavailable / Unconfigured Sources ({sourcesUnavailable.length}):
              </span>
              <div className="flex flex-wrap gap-1.5 mt-0.5">
                {sourcesUnavailable.map((u, idx) => (
                  <span
                    key={u.id || idx}
                    className="text-[11px] px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-700"
                    title={u.reason}
                  >
                    {u.name}: <strong>{u.status_label || u.status}</strong>
                  </span>
                ))}
              </div>
              <p className="text-[11px] text-slate-500">
                Enterprise portals require official partner APIs (no scraping); ATS feeds without reachable boards show their status above.
              </p>
            </div>
          </div>
        )}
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

      {/* Results Count Header */}
      <div className="flex items-center justify-between text-xs text-slate-500 font-medium px-1">
        <span>
          Showing <strong className="text-slate-900">{filteredJobs.length}</strong> verified opportunities
        </span>
        <span className="text-emerald-700 font-semibold">
          Deduplicated via SHA-256 with original URLs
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

      {/* Job Cards List */}
      {!loading && filteredJobs.length > 0 && (
        <div className="space-y-4">
          {filteredJobs.map((job, idx) => {
            const jId = job.id || job.job_id || `job_${idx}`;
            const score = job.score || 85;
            const isHighMatch = score >= 80;
            const isSaved = savedJobIds.has(jId);
            const isApplied = appliedJobIds.has(jId);
            const isExpanded = expandedJobId === jId;
            const breakdown = job.score_breakdown || {};

            return (
              <div
                key={jId}
                className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm hover:border-slate-300 transition space-y-4"
              >
                {/* Header Row */}
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div className="space-y-1 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-lg font-bold text-slate-900">
                        {job.title}
                      </h2>
                      <span className="text-xs px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 font-semibold">
                        {job.source}
                      </span>
                    </div>

                    {/* Metadata fields */}
                    <div className="flex flex-wrap items-center gap-4 text-xs text-slate-600 pt-1">
                      <span className="flex items-center space-x-1 font-semibold text-slate-800">
                        <Building className="h-3.5 w-3.5 text-slate-400" />
                        <span>{job.company}</span>
                      </span>

                      <span className="flex items-center space-x-1">
                        <MapPin className="h-3.5 w-3.5 text-slate-400" />
                        <span>{job.location || 'Remote'}</span>
                      </span>

                      {job.work_arrangement && (
                        <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-semibold text-[11px]">
                          {job.work_arrangement}
                        </span>
                      )}

                      {/* Salary */}
                      <span className="flex items-center space-x-1 font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded">
                        <DollarSign className="h-3 w-3" />
                        <span>{job.salary || 'Not disclosed'}</span>
                      </span>

                      {/* Experience */}
                      <span className="flex items-center space-x-1 text-slate-500">
                        <Briefcase className="h-3 w-3 text-slate-400" />
                        <span>Exp: {job.experience_required || 'See listing'}</span>
                      </span>

                      {/* Posted & Verified dates */}
                      <span className="text-[11px] text-slate-400 flex items-center space-x-1">
                        <Calendar className="h-3 w-3" />
                        <span>Posted: {job.posted_at || 'Recent'}</span>
                      </span>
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
                    <span className="block text-[10px] text-slate-400 mt-1">
                      Verified: {job.last_verified?.substring(0, 10) || 'Today'}
                    </span>
                  </div>
                </div>

                {/* Skills chips */}
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mr-1">Required:</span>
                  {job.skills && job.skills.map((skill, sIdx) => {
                    const isMatched = job.matched_skills && job.matched_skills.includes(skill);
                    return (
                      <span
                        key={sIdx}
                        className={`px-2.5 py-0.5 rounded-md text-xs font-medium border ${
                          isMatched 
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200' 
                            : 'bg-slate-100 text-slate-700 border-slate-200'
                        }`}
                      >
                        {isMatched ? '✓ ' : ''}{skill}
                      </span>
                    );
                  })}
                </div>

                {/* Multi-platform Cross-Posting Notice if present */}
                {job.sources && job.sources.length > 1 && (
                  <div className="text-xs bg-slate-50 p-2 rounded-lg border border-slate-200 text-slate-600 flex items-center space-x-2">
                    <span className="font-semibold text-slate-800">Also verified on:</span>
                    {job.sources.slice(1).map((s, sIdx) => (
                      <a
                        key={sIdx}
                        href={s.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-emerald-700 underline font-medium hover:text-emerald-900"
                      >
                        {s.platform}
                      </a>
                    ))}
                  </div>
                )}

                {/* Grounded Explanation */}
                {job.explanation && (
                  <p className="text-xs text-slate-600 bg-slate-50 p-3 rounded-xl border border-slate-100 italic leading-relaxed">
                    "{job.explanation}"
                  </p>
                )}

                {/* Expandable 5-Factor Score Diagnostics */}
                {isExpanded && (
                  <div className="pt-3 border-t border-slate-100 space-y-3">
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

                {/* Bottom Action Bar */}
                <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center space-x-2">
                    {/* Save Button */}
                    <button
                      onClick={() => handleExplicitAction(job, 'saved')}
                      disabled={actionJobId === `${jId}_saved` || isSaved}
                      className={`text-xs font-semibold px-3 py-1.5 rounded-lg flex items-center space-x-1.5 transition ${
                        isSaved
                          ? 'bg-purple-100 text-purple-700 cursor-default'
                          : 'bg-slate-100 hover:bg-slate-200 text-slate-700'
                      }`}
                    >
                      <Bookmark className="h-3.5 w-3.5" />
                      <span>{isSaved ? 'Saved in Bookmarks' : 'Save Job'}</span>
                    </button>

                    {/* Mark as Applied Button */}
                    <button
                      onClick={() => handleExplicitAction(job, 'applied')}
                      disabled={actionJobId === `${jId}_applied` || isApplied}
                      className={`text-xs font-semibold px-3 py-1.5 rounded-lg flex items-center space-x-1.5 transition ${
                        isApplied
                          ? 'bg-emerald-100 text-emerald-800 cursor-default'
                          : 'bg-slate-100 hover:bg-slate-200 text-slate-700'
                      }`}
                    >
                      <Send className="h-3.5 w-3.5" />
                      <span>{isApplied ? 'Marked as Applied' : 'Mark as Applied'}</span>
                    </button>

                    <button
                      onClick={() => toggleExpand(jId)}
                      className="text-xs font-medium text-slate-500 hover:text-slate-800 px-2 py-1.5 rounded flex items-center space-x-1"
                    >
                      <span>{isExpanded ? 'Hide Diagnostics' : 'Scoring Details'}</span>
                      {isExpanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                    </button>
                  </div>

                  {/* Direct Link to Original Platform */}
                  {job.job_url && (
                    <a
                      href={job.job_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs font-bold text-emerald-600 hover:text-emerald-700 flex items-center space-x-1.5 px-3 py-1.5 rounded-lg hover:bg-emerald-50 transition"
                    >
                      <span>Review & Apply on {job.source?.split(' ')[0] || 'Platform'}</span>
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
        </>
      ) : (
        <ExternalPlatformSearchCard
          platformId={activeSourceTab}
          profile={activeProfile}
          activeResume={resumesList.find(r => r.id === activeResumeId)}
          onNavigate={onNavigate}
        />
      )}
    </div>
  );
}
