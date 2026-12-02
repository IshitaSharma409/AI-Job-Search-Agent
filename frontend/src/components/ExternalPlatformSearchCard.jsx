import React, { useState, useEffect } from 'react';
import {
  ExternalLink, Sparkles, MapPin, Briefcase,
  Copy, Check, AlertCircle, ShieldCheck, ArrowRight,
  Globe, Search, RotateCcw
} from 'lucide-react';
import {
  SUPPORTED_EXTERNAL_PLATFORMS,
  deriveSearchTermsFromProfile,
  buildKeywordsString,
  buildPlatformSearchUrl
} from '../utils/externalJobLinks';

export default function ExternalPlatformSearchCard({
  platformId = 'linkedin',
  profile,
  activeResume,
  onNavigate
}) {
  const platform = SUPPORTED_EXTERNAL_PLATFORMS.find(p => p.id === platformId) || SUPPORTED_EXTERNAL_PLATFORMS[0];

  const [roleInput, setRoleInput] = useState('');
  const [keywordsInput, setKeywordsInput] = useState('');
  const [keywordsEditedManually, setKeywordsEditedManually] = useState(false);
  const [locationInput, setLocationInput] = useState('');
  const [availableSkills, setAvailableSkills] = useState([]);
  const [selectedSkills, setSelectedSkills] = useState([]);
  const [copied, setCopied] = useState(false);
  const [launchError, setLaunchError] = useState(null);

  // Sync terms from the currently selected resume/profile
  useEffect(() => {
    const terms = deriveSearchTermsFromProfile(profile);
    const allProfSkills = Array.isArray(profile?.skills) ? profile.skills : [];
    setRoleInput(terms.role || '');
    setLocationInput(terms.location || '');
    setAvailableSkills(allProfSkills.slice(0, 8));
    setSelectedSkills(terms.skills || []);
    setKeywordsInput(terms.keywords || '');
    setKeywordsEditedManually(false);
    setLaunchError(null);
  }, [profile, platformId]);

  const handleRoleChange = (val) => {
    setRoleInput(val);
    setLaunchError(null);
    if (!keywordsEditedManually) {
      setKeywordsInput(buildKeywordsString(val, selectedSkills));
    }
  };

  const handleKeywordsChange = (val) => {
    setKeywordsInput(val);
    setKeywordsEditedManually(true);
    setLaunchError(null);
  };

  const handleResetKeywords = () => {
    setKeywordsInput(buildKeywordsString(roleInput, selectedSkills));
    setKeywordsEditedManually(false);
    setLaunchError(null);
  };

  const toggleSkill = (skill) => {
    const nextSkills = selectedSkills.includes(skill)
      ? selectedSkills.filter(s => s !== skill)
      : [...selectedSkills, skill];
    setSelectedSkills(nextSkills);
    setLaunchError(null);
    if (!keywordsEditedManually) {
      setKeywordsInput(buildKeywordsString(roleInput, nextSkills));
    }
  };

  // Use the exact values currently shown in the UI
  const effectiveTitle = roleInput.trim();
  const effectiveKeywords = (keywordsInput.trim() || effectiveTitle).trim();
  const effectiveLocation = locationInput.trim();
  const canLaunch = Boolean(effectiveKeywords);
  const generatedUrl = canLaunch ? buildPlatformSearchUrl(platform.id, effectiveKeywords, effectiveLocation) : '';

  const handleOpenSearch = () => {
    if (!canLaunch || !generatedUrl) {
      setLaunchError(`Please enter a job title or search keywords before searching on ${platform.name}.`);
      return;
    }
    setLaunchError(null);
    window.open(generatedUrl, '_blank', 'noopener,noreferrer');
  };

  const handleCopyUrl = async () => {
    if (!generatedUrl) {
      setLaunchError('Enter a job title or keywords to generate a valid URL.');
      return;
    }
    try {
      await navigator.clipboard.writeText(generatedUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy URL:', err);
    }
  };

  const hasResume = Boolean(
    profile && (
      profile.has_profile ||
      profile.full_name ||
      (profile.skills && profile.skills.length > 0)
    )
  );
  const derivedStatus = deriveSearchTermsFromProfile(profile);

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden transition">
      {/* Platform Banner Header */}
      <div className="p-6 border-b border-slate-100 bg-gradient-to-r from-slate-50 via-white to-slate-50 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div className="flex items-center space-x-3.5">
          <div className={`h-12 w-12 rounded-xl flex items-center justify-center font-black text-lg shadow-2xs ${platform.badgeClass} border`}>
            {platform.name.charAt(0)}
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h3 className="text-xl font-bold text-slate-900">{platform.name} Job Search</h3>
              <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider border ${platform.badgeClass}`}>
                External Portal
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              {platform.description}
            </p>
          </div>
        </div>

        {/* Primary Action Button */}
        <button
          type="button"
          onClick={handleOpenSearch}
          disabled={!canLaunch}
          className={`px-5 py-2.5 rounded-xl font-bold text-sm transition shadow-sm flex items-center space-x-2 flex-shrink-0 disabled:opacity-50 disabled:cursor-not-allowed ${platform.accentClass}`}
        >
          <span>Search on {platform.name}</span>
          <ExternalLink className="h-4 w-4" />
        </button>
      </div>

      <div className="p-6 space-y-6">
        {/* Resume Derivation Context Bar */}
        {hasResume ? (
          <div className="p-4 rounded-xl bg-emerald-50/70 border border-emerald-200 text-emerald-900 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs">
            <div className="flex items-start space-x-2.5">
              <Sparkles className="h-4 w-4 text-emerald-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-bold text-slate-900">
                  Search terms derived from active resume
                </p>
                <p className="text-emerald-800 mt-0.5">
                  Using <strong className="text-slate-900">{profile.full_name || 'Selected Candidate'}</strong> from <em>{activeResume?.filename || 'Uploaded Resume'}</em> ({profile.skills?.length || 0} skills indexed).
                </p>
                {derivedStatus.validationMessage && !effectiveTitle && (
                  <p className="text-amber-800 font-medium mt-1">
                    {derivedStatus.validationMessage}
                  </p>
                )}
              </div>
            </div>
            {onNavigate && (
              <button
                type="button"
                onClick={() => onNavigate('resume')}
                className="text-xs font-semibold text-emerald-700 hover:text-emerald-900 underline flex items-center space-x-1 flex-shrink-0"
              >
                <span>Switch Resume</span>
                <ArrowRight className="h-3 w-3" />
              </button>
            )}
          </div>
        ) : (
          <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs">
            <div className="flex items-start space-x-2.5">
              <AlertCircle className="h-4 w-4 text-amber-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-bold text-amber-950">No resume selected</p>
                <p className="text-amber-800 mt-0.5">
                  Upload or select a resume to auto-fill your job title, skills, and location—or enter your target job title, keywords, and location below.
                </p>
              </div>
            </div>
            {onNavigate && (
              <button
                type="button"
                onClick={() => onNavigate('resume')}
                className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs transition flex-shrink-0"
              >
                Upload Resume
              </button>
            )}
          </div>
        )}

        {/* Validation Alert if Missing Search Terms */}
        {(launchError || !canLaunch) && (
          <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center space-x-2">
            <AlertCircle className="h-4 w-4 text-rose-600 flex-shrink-0" />
            <span>
              {launchError || 'Enter a target job title or search keywords below before opening an external search.'}
            </span>
          </div>
        )}

        {/* Editable Search Parameters: Title, Keywords, Location */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Target Job Title / Role */}
          <div className="space-y-1.5">
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center space-x-1.5">
              <Briefcase className="h-3.5 w-3.5 text-slate-400" />
              <span>Job Title</span>
            </label>
            <input
              type="text"
              value={roleInput}
              onChange={(e) => handleRoleChange(e.target.value)}
              placeholder="e.g. Data Analyst, AI Engineer"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
            />
            <p className="text-[11px] text-slate-500">
              Derived from explicit resume roles (optional if keywords are entered).
            </p>
          </div>

          {/* Editable Search Keywords */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center space-x-1.5">
                <Search className="h-3.5 w-3.5 text-slate-400" />
                <span>Search Keywords</span>
              </label>
              {keywordsEditedManually && (
                <button
                  type="button"
                  onClick={handleResetKeywords}
                  className="text-[11px] text-emerald-700 hover:underline flex items-center space-x-1 font-medium"
                >
                  <RotateCcw className="h-3 w-3" />
                  <span>Sync</span>
                </button>
              )}
            </div>
            <input
              type="text"
              value={keywordsInput}
              onChange={(e) => handleKeywordsChange(e.target.value)}
              placeholder="e.g. Data Analyst Python SQL"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
            />
            <p className="text-[11px] text-slate-500">
              Exact keywords sent to {platform.name}. Edit freely before launching.
            </p>
          </div>

          {/* Location with Quick Selection Pills */}
          <div className="space-y-1.5">
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center space-x-1.5">
              <MapPin className="h-3.5 w-3.5 text-slate-400" />
              <span>Location</span>
            </label>
            <input
              type="text"
              value={locationInput}
              onChange={(e) => setLocationInput(e.target.value)}
              placeholder="e.g. Remote, India, Bengaluru"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
            />
            <div className="flex flex-wrap items-center gap-1.5 pt-1">
              {['Remote', 'India', 'Bengaluru', 'Delhi NCR', 'Hyderabad'].map((loc) => (
                <button
                  key={loc}
                  type="button"
                  onClick={() => setLocationInput(loc)}
                  className={`text-[11px] px-2 py-0.5 rounded-md border transition ${
                    locationInput.toLowerCase() === loc.toLowerCase()
                      ? 'bg-slate-900 text-white border-slate-900 font-semibold'
                      : 'bg-slate-100 text-slate-600 border-slate-200 hover:bg-slate-200'
                  }`}
                >
                  {loc}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Selected Canonical Skills Included */}
        {availableSkills.length > 0 && (
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center space-x-1.5">
                <Sparkles className="h-3.5 w-3.5 text-emerald-600" />
                <span>Resume Skills ({selectedSkills.length} selected)</span>
              </span>
              <span className="text-[11px] text-slate-400">Click to include/remove skills from keywords</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {availableSkills.map((skill) => {
                const isSelected = selectedSkills.includes(skill);
                return (
                  <button
                    key={skill}
                    type="button"
                    onClick={() => toggleSkill(skill)}
                    className={`px-2.5 py-1 rounded-lg text-xs font-semibold border transition flex items-center space-x-1 ${
                      isSelected
                        ? 'bg-emerald-50 text-emerald-800 border-emerald-200 hover:bg-emerald-100'
                        : 'bg-slate-100 text-slate-500 border-slate-200 hover:bg-slate-200'
                    }`}
                  >
                    <span>{isSelected ? '✓' : '+'} {skill}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Exact Pre-Launch Preview & Generated URL */}
        <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-600 flex items-center space-x-1.5">
              <Globe className="h-3.5 w-3.5 text-slate-400" />
              <span>Exact {platform.name} Search Preview</span>
            </span>
            <button
              type="button"
              onClick={handleCopyUrl}
              disabled={!generatedUrl}
              className="text-xs font-semibold text-slate-600 hover:text-slate-900 flex items-center space-x-1 transition disabled:opacity-40"
            >
              {copied ? (
                <>
                  <Check className="h-3.5 w-3.5 text-emerald-600" />
                  <span className="text-emerald-700">Copied!</span>
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" />
                  <span>Copy URL</span>
                </>
              )}
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs">
            <div className="p-2 rounded-lg bg-white border border-slate-200">
              <span className="text-[10px] font-bold uppercase text-slate-400 block">Title</span>
              <span className="font-semibold text-slate-800">{effectiveTitle || 'Not specified'}</span>
            </div>
            <div className="p-2 rounded-lg bg-white border border-slate-200">
              <span className="text-[10px] font-bold uppercase text-slate-400 block">Keywords</span>
              <span className="font-semibold text-slate-800">{effectiveKeywords || 'Missing'}</span>
            </div>
            <div className="p-2 rounded-lg bg-white border border-slate-200">
              <span className="text-[10px] font-bold uppercase text-slate-400 block">Location</span>
              <span className="font-semibold text-slate-800">{effectiveLocation || 'Any'}</span>
            </div>
          </div>

          <div className="p-2.5 rounded-lg bg-white border border-slate-200 text-xs text-slate-600 font-mono break-all select-all">
            {generatedUrl || 'Enter a job title or keywords to build the external search URL.'}
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-1">
            <div className="text-xs text-slate-500">
              Opens only when you click Launch. Listings are reviewed on {platform.name}.
            </div>

            <button
              type="button"
              onClick={handleOpenSearch}
              disabled={!canLaunch}
              className={`px-4 py-2 rounded-xl text-xs font-bold transition shadow-xs flex items-center justify-center space-x-1.5 self-start sm:self-auto disabled:opacity-50 disabled:cursor-not-allowed ${platform.accentClass}`}
            >
              <span>Launch {platform.name} Search</span>
              <ExternalLink className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        {/* Compliance & Safety Disclosure */}
        <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-slate-600 text-xs flex items-start space-x-2.5">
          <ShieldCheck className="h-4 w-4 text-emerald-600 flex-shrink-0 mt-0.5" />
          <div className="space-y-0.5">
            <p className="font-semibold text-slate-800">External Platform Search &amp; Direct Application</p>
            <p className="text-[11px] text-slate-500 leading-relaxed">
              {platform.complianceNotice} This application never fetches or scores external portal results behind the scenes, never asks for portal credentials, and never submits applications automatically.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
