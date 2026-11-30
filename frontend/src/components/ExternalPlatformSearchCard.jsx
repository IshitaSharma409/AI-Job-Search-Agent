import React, { useState, useEffect } from 'react';
import { 
  ExternalLink, Search, Sparkles, MapPin, Briefcase, 
  FileText, Copy, Check, AlertCircle, ShieldCheck, ArrowRight,
  Globe, Info
} from 'lucide-react';
import { 
  SUPPORTED_EXTERNAL_PLATFORMS, 
  deriveSearchTermsFromProfile, 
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
  const [locationInput, setLocationInput] = useState('Remote');
  const [selectedSkills, setSelectedSkills] = useState([]);
  const [copied, setCopied] = useState(false);

  // Sync terms when profile or platform changes
  useEffect(() => {
    const terms = deriveSearchTermsFromProfile(profile);
    setRoleInput(terms.role);
    setLocationInput(terms.location || 'Remote');
    setSelectedSkills(terms.skills || []);
  }, [profile, platformId]);

  // Compute live search keywords & generated URL
  const searchKeywords = `${roleInput.trim()} ${selectedSkills.slice(0, 3).join(' ')}`.trim();
  const generatedUrl = buildPlatformSearchUrl(platform.id, searchKeywords, locationInput);

  const handleOpenSearch = () => {
    // Open in a new browser tab safely upon explicit user action
    window.open(generatedUrl, '_blank', 'noopener,noreferrer');
  };

  const handleCopyUrl = async () => {
    try {
      await navigator.clipboard.writeText(generatedUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy URL:', err);
    }
  };

  const toggleSkill = (skill) => {
    if (selectedSkills.includes(skill)) {
      setSelectedSkills(selectedSkills.filter(s => s !== skill));
    } else {
      setSelectedSkills([...selectedSkills, skill]);
    }
  };

  const setLocationQuickPill = (loc) => {
    setLocationInput(loc);
  };

  const hasResume = Boolean(profile && (profile.has_profile || (profile.skills && profile.skills.length > 0)));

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
                Direct Portal
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              {platform.description}
            </p>
          </div>
        </div>

        {/* Primary Action Button */}
        <button
          onClick={handleOpenSearch}
          className={`px-5 py-2.5 rounded-xl font-bold text-sm transition shadow-sm flex items-center space-x-2 flex-shrink-0 ${platform.accentClass}`}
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
                  Extracted for <strong className="text-slate-900">{profile.full_name || 'Candidate'}</strong> from <em>{activeResume?.filename || 'Uploaded Resume'}</em> ({profile.skills?.length || 0} skills indexed).
                </p>
              </div>
            </div>
            {onNavigate && (
              <button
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
                  To automatically use your target role, canonical skills, and preferred location, upload or select a resume. You can also customize search terms manually below.
                </p>
              </div>
            </div>
            {onNavigate && (
              <button
                onClick={() => onNavigate('resume')}
                className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs transition flex-shrink-0"
              >
                Upload Resume
              </button>
            )}
          </div>
        )}

        {/* Search Parameter Inputs & Skill Chips */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Target Role / Job Title */}
          <div className="space-y-1.5">
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center space-x-1.5">
              <Briefcase className="h-3.5 w-3.5 text-slate-400" />
              <span>Target Job Title / Role</span>
            </label>
            <input
              type="text"
              value={roleInput}
              onChange={(e) => setRoleInput(e.target.value)}
              placeholder="e.g. Data Analyst, AI Engineer, Python Developer"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
            />
            <p className="text-[11px] text-slate-500">
              Derived from resume experience or desired roles.
            </p>
          </div>

          {/* Location with Quick Selection Pills */}
          <div className="space-y-1.5">
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center space-x-1.5">
              <MapPin className="h-3.5 w-3.5 text-slate-400" />
              <span>Target Location</span>
            </label>
            <input
              type="text"
              value={locationInput}
              onChange={(e) => setLocationInput(e.target.value)}
              placeholder="e.g. Remote, India, Bengaluru, Delhi"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
            />
            <div className="flex flex-wrap items-center gap-1.5 pt-1">
              {['Remote', 'India', 'Bengaluru', 'Delhi NCR', 'Hyderabad'].map((loc) => (
                <button
                  key={loc}
                  type="button"
                  onClick={() => setLocationQuickPill(loc)}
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
        {selectedSkills.length > 0 && (
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center space-x-1.5">
                <Sparkles className="h-3.5 w-3.5 text-emerald-600" />
                <span>Skills Included in Query ({selectedSkills.length})</span>
              </span>
              <span className="text-[11px] text-slate-400">Click to toggle skills on/off</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {selectedSkills.map((skill) => (
                <button
                  key={skill}
                  type="button"
                  onClick={() => toggleSkill(skill)}
                  className="px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-800 text-xs font-semibold border border-emerald-200 hover:bg-emerald-100 transition flex items-center space-x-1"
                >
                  <span>✓ {skill}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Generated Query & URL Preview */}
        <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-600 flex items-center space-x-1.5">
              <Globe className="h-3.5 w-3.5 text-slate-400" />
              <span>Full Generated {platform.name} Search URL</span>
            </span>
            <button
              onClick={handleCopyUrl}
              className="text-xs font-semibold text-slate-600 hover:text-slate-900 flex items-center space-x-1 transition"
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

          <div className="p-2.5 rounded-lg bg-white border border-slate-200 text-xs text-slate-600 font-mono break-all select-all">
            {generatedUrl}
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2">
            <div className="text-xs text-slate-500">
              Query Keywords: <strong className="text-slate-800 font-semibold">{searchKeywords || 'Any'}</strong>
              <span className="mx-2">&middot;</span>
              Location: <strong className="text-slate-800 font-semibold">{locationInput || 'Any'}</strong>
            </div>

            <button
              onClick={handleOpenSearch}
              className={`px-4 py-2 rounded-xl text-xs font-bold transition shadow-xs flex items-center justify-center space-x-1.5 self-start sm:self-auto ${platform.accentClass}`}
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
            <p className="font-semibold text-slate-800">Direct Application & Safe Browsing</p>
            <p className="text-[11px] text-slate-500 leading-relaxed">
              {platform.complianceNotice} You review and submit applications directly on their official website. This application never asks for your portal password, automates form submissions, or accesses private accounts.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
