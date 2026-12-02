import React, { useState, useEffect } from 'react';
import { 
  UploadCloud, FileText, CheckCircle2, AlertCircle, RefreshCw, 
  Plus, X, Save, ShieldCheck, GraduationCap, Briefcase, Sparkles,
  ArrowRight, Trash2, Check, User, Mail, Phone, MapPin, Edit3
} from 'lucide-react';
import { 
  uploadResume, getProfile, updateProfile, 
  listResumes, getActiveResume, selectActiveResume, deleteResume 
} from '../services/api';

export default function ResumePage({ onNavigate }) {
  const [profile, setProfile] = useState(null);
  const [resumesList, setResumesList] = useState([]);
  const [activeResumeInfo, setActiveResumeInfo] = useState(null);

  const [fullName, setFullName] = useState('');
  const [isEditingName, setIsEditingName] = useState(false);
  const [skills, setSkills] = useState([]);
  const [summary, setSummary] = useState('');
  const [desiredRolesInput, setDesiredRolesInput] = useState('');
  const [locationInput, setLocationInput] = useState('');
  const [newSkillInput, setNewSkillInput] = useState('');
  
  const [uploading, setUploading] = useState(false);
  const [uploadSuccess, setUploadSuccess] = useState(null);
  const [uploadError, setUploadError] = useState(null);
  const [isLowTextWarning, setIsLowTextWarning] = useState(false);

  const [savingProfile, setSavingProfile] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(null);
  const [saveError, setSaveError] = useState(null);
  const [switchingResumeId, setSwitchingResumeId] = useState(null);
  const [deletingResumeId, setDeletingResumeId] = useState(null);

  useEffect(() => {
    loadAllResumeData();
  }, []);

  const loadAllResumeData = async () => {
    try {
      // 1. Load active candidate profile
      const profData = await getProfile().catch(() => null);
      if (profData && profData.has_profile) {
        setProfile(profData);
        setFullName(profData.full_name || '');
        setSkills(profData.skills || []);
        setSummary(profData.summary || '');
        setDesiredRolesInput((profData.desired_roles || []).join(', '));
        setLocationInput(profData.location || (profData.preferences?.preferred_locations?.[0] || ''));
      } else {
        setProfile(null);
        setFullName('');
        setSkills([]);
        setSummary('');
        setDesiredRolesInput('');
        setLocationInput('');
      }

      // 2. Load list of uploaded resumes
      const list = await listResumes().catch(() => []);
      setResumesList(Array.isArray(list) ? list : []);

      // 3. Load active resume details
      const activeData = await getActiveResume().catch(() => null);
      if (activeData?.has_active && activeData?.resume) {
        setActiveResumeInfo(activeData.resume);
      } else {
        setActiveResumeInfo(null);
      }
    } catch (err) {
      console.error('Error fetching resume and profile data:', err);
    }
  };

  const handleFileUpload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setUploadError(null);
    setUploadSuccess(null);
    setIsLowTextWarning(false);

    // Client-side extension validation
    const validExtensions = ['.pdf', '.docx', '.doc'];
    const fileName = file.name.toLowerCase();
    const isValid = validExtensions.some(ext => fileName.endsWith(ext));

    if (!isValid) {
      setUploadError('Unsupported file type. Please upload a PDF or DOCX resume.');
      setUploading(false);
      return;
    }

    try {
      const result = await uploadResume(file);
      
      const candidateDisplayName = result.full_name && result.full_name !== 'Not detected'
        ? result.full_name 
        : 'Candidate';

      setUploadSuccess(
        `Resume "${result.filename}" uploaded and parsed successfully! Extracted ${result.skills_count} canonical skills for ${candidateDisplayName}.`
      );

      if (result.is_low_text) {
        setIsLowTextWarning(true);
      }

      // Refresh data
      await loadAllResumeData();
    } catch (err) {
      setUploadError(err.message || 'Failed to upload or parse resume.');
    } finally {
      setUploading(false);
      // Reset input element so user can re-upload if needed
      event.target.value = '';
    }
  };

  const handleSelectResume = async (resumeId) => {
    setSwitchingResumeId(resumeId);
    setSaveSuccess(null);
    setSaveError(null);
    try {
      await selectActiveResume(resumeId);
      await loadAllResumeData();
      setSaveSuccess('Switched active resume and updated candidate profile context.');
    } catch (err) {
      setSaveError(err.message || 'Failed to switch active resume.');
    } finally {
      setSwitchingResumeId(null);
    }
  };

  const handleDeleteResume = async (resumeId) => {
    if (!window.confirm('Are you sure you want to delete this resume?')) return;
    setDeletingResumeId(resumeId);
    try {
      await deleteResume(resumeId);
      await loadAllResumeData();
      setSaveSuccess('Resume deleted.');
    } catch (err) {
      setSaveError(err.message || 'Failed to delete resume.');
    } finally {
      setDeletingResumeId(null);
    }
  };

  const handleFindJobsForResume = async (resumeId) => {
    if (resumeId && activeResumeInfo?.id !== resumeId) {
      try {
        await selectActiveResume(resumeId);
      } catch (err) {
        console.error('Error selecting resume before search:', err);
      }
    }
    if (onNavigate) {
      onNavigate('jobs');
    }
  };

  const handleAddSkill = (e) => {
    e.preventDefault();
    const trimmed = newSkillInput.trim();
    if (!trimmed) return;
    if (skills.some(s => s.toLowerCase() === trimmed.toLowerCase())) {
      setNewSkillInput('');
      return;
    }
    setSkills([...skills, trimmed]);
    setNewSkillInput('');
  };

  const handleRemoveSkill = (skillToRemove) => {
    setSkills(skills.filter(s => s !== skillToRemove));
  };

  const handleSaveProfile = async () => {
    setSavingProfile(true);
    setSaveError(null);
    setSaveSuccess(null);

    try {
      const parsedDesiredRoles = desiredRolesInput
        .split(',')
        .map(r => r.trim())
        .filter(Boolean);
      const cleanLoc = locationInput.trim();
      await updateProfile({
        full_name: fullName.trim() || undefined,
        summary: summary,
        location: cleanLoc || undefined,
        skills: skills,
        desired_roles: parsedDesiredRoles,
        preferred_locations: cleanLoc ? [cleanLoc] : [],
        work_arrangement: profile?.preferences?.work_arrangement || 'Remote',
      });
      setIsEditingName(false);
      setSaveSuccess('Candidate profile and skills taxonomy updated successfully!');
      await loadAllResumeData();
    } catch (err) {
      setSaveError(err.message || 'Failed to save profile corrections.');
    } finally {
      setSavingProfile(false);
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center space-x-2">
            <FileText className="h-6 w-6 text-emerald-600" />
            <span>Resume & Skills Management</span>
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            Upload PDF or DOCX resumes. Each resume maintains its own extracted candidate profile, skills taxonomy, and grounded job match context.
          </p>
        </div>
        {profile?.has_profile && (
          <button
            onClick={() => handleFindJobsForResume(activeResumeInfo?.id)}
            className="px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm transition shadow-sm flex items-center space-x-2 self-start sm:self-auto"
          >
            <Sparkles className="h-4 w-4" />
            <span>Find Jobs for This Resume</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* Upload Zone */}
      <div className="bg-white rounded-2xl border-2 border-dashed border-slate-300 p-8 text-center hover:border-emerald-500 transition relative">
        <input
          type="file"
          id="resume-file-input"
          accept=".pdf,.docx,.doc"
          onChange={handleFileUpload}
          disabled={uploading}
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer disabled:cursor-not-allowed"
        />
        <div className="flex flex-col items-center justify-center space-y-3">
          <div className="h-14 w-14 rounded-2xl bg-emerald-50 text-emerald-600 flex items-center justify-center shadow-sm">
            {uploading ? (
              <RefreshCw className="h-7 w-7 animate-spin" />
            ) : (
              <UploadCloud className="h-7 w-7" />
            )}
          </div>
          <div>
            <p className="text-base font-semibold text-slate-900">
              {uploading ? 'Parsing resume and extracting skills...' : 'Click or drag resume here to upload'}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Supports PDF and DOCX up to 10MB. Content is securely parsed into your candidate profile.
            </p>
          </div>
        </div>
      </div>

      {/* Low Text Detected Warning */}
      {isLowTextWarning && (
        <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 flex items-start space-x-3 text-sm">
          <AlertCircle className="h-5 w-5 text-amber-600 flex-shrink-0 mt-0.5" />
          <div className="flex-1">
            <p className="font-semibold">Low Text Content Detected</p>
            <p className="mt-0.5 text-xs text-amber-800 leading-relaxed">
              This document contains very little or no readable text. It may be a scanned image or photo without an OCR layer. 
              The system cannot extract candidate details or skills automatically from image-only documents. 
              Please upload a text-based PDF or DOCX file, or edit your profile fields manually below.
            </p>
          </div>
        </div>
      )}

      {/* Upload Status Alerts */}
      {uploadSuccess && (
        <div className="p-5 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-900 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-sm shadow-2xs">
          <div className="flex items-start space-x-3">
            <CheckCircle2 className="h-5 w-5 text-emerald-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-bold text-slate-900">Upload & Parsing Complete</p>
              <p className="text-xs text-emerald-800 mt-0.5">{uploadSuccess}</p>
            </div>
          </div>
          <button
            onClick={() => handleFindJobsForResume(activeResumeInfo?.id)}
            className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs transition shadow-sm flex items-center space-x-2 flex-shrink-0"
          >
            <Sparkles className="h-3.5 w-3.5" />
            <span>Find Jobs for This Resume</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {uploadError && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 flex items-start space-x-3 text-sm">
          <AlertCircle className="h-5 w-5 text-rose-600 flex-shrink-0 mt-0.5" />
          <div className="flex-1">
            <p className="font-semibold">Parsing Error</p>
            <p className="text-xs mt-0.5">{uploadError}</p>
          </div>
        </div>
      )}

      {/* Multiple Resumes Manager */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between pb-3 border-b border-slate-100">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center space-x-2">
              <FileText className="h-4 w-4 text-emerald-600" />
              <span>Uploaded Resumes ({resumesList.length})</span>
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Manage multiple resumes and switch between active candidate profiles for job matching.
            </p>
          </div>
        </div>

        {resumesList.length === 0 ? (
          <div className="text-center py-6 text-slate-500 text-sm">
            <p>No resumes uploaded yet. Upload your resume above to create your candidate profile.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {resumesList.map((res) => {
              const isActive = res.is_active;
              return (
                <div
                  key={res.id}
                  className={`p-4 rounded-xl border transition flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 ${
                    isActive 
                      ? 'bg-emerald-50/60 border-emerald-300 ring-1 ring-emerald-300/50' 
                      : 'bg-slate-50/50 border-slate-200 hover:border-slate-300'
                  }`}
                >
                  <div className="flex items-start space-x-3 min-w-0">
                    <div className={`p-2.5 rounded-lg flex-shrink-0 ${
                      isActive ? 'bg-emerald-600 text-white' : 'bg-slate-200 text-slate-600'
                    }`}>
                      <FileText className="h-5 w-5" />
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center space-x-2 flex-wrap">
                        <p className="text-sm font-bold text-slate-900 truncate">
                          {res.filename}
                        </p>
                        {isActive && (
                          <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold uppercase tracking-wider border border-emerald-200">
                            Active Profile
                          </span>
                        )}
                      </div>
                      <div className="flex items-center space-x-3 text-xs text-slate-500 mt-1 flex-wrap gap-y-1">
                        <span>Candidate: <strong className="text-slate-700">{res.candidate_name || 'Candidate'}</strong></span>
                        <span>&middot;</span>
                        <span>{res.skills_count} Canonical Skills</span>
                        <span>&middot;</span>
                        <span>Uploaded {new Date(res.uploaded_at).toLocaleDateString()}</span>
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center space-x-2 self-end sm:self-auto flex-shrink-0">
                    {!isActive ? (
                      <button
                        onClick={() => handleSelectResume(res.id)}
                        disabled={switchingResumeId === res.id}
                        className="px-3 py-1.5 rounded-lg bg-white hover:bg-slate-100 text-slate-700 border border-slate-300 text-xs font-semibold transition"
                      >
                        {switchingResumeId === res.id ? 'Activating...' : 'Make Active'}
                      </button>
                    ) : (
                      <button
                        onClick={() => handleFindJobsForResume(res.id)}
                        className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center space-x-1 transition shadow-xs"
                      >
                        <Sparkles className="h-3.5 w-3.5" />
                        <span>Find Jobs</span>
                      </button>
                    )}
                    <button
                      onClick={() => handleDeleteResume(res.id)}
                      disabled={deletingResumeId === res.id}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition"
                      title="Delete resume"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Profile Review and Skill Taxonomy Section */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-slate-100 gap-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900 flex items-center space-x-2">
              <ShieldCheck className="h-5 w-5 text-emerald-600" />
              <span>Active Candidate Profile</span>
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Grounding profile used for 5-factor matching and personalized job ranking.
            </p>
          </div>
          {profile?.has_profile && (
            <div className="flex items-center space-x-2">
              <button
                onClick={handleSaveProfile}
                disabled={savingProfile}
                className="px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-semibold text-xs transition shadow-sm flex items-center space-x-2 disabled:opacity-50"
              >
                <Save className={`h-3.5 w-3.5 ${savingProfile ? 'animate-spin' : ''}`} />
                <span>{savingProfile ? 'Saving...' : 'Save Profile Corrections'}</span>
              </button>
              <button
                onClick={() => handleFindJobsForResume(activeResumeInfo?.id)}
                className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs transition shadow-sm flex items-center space-x-1.5"
              >
                <Sparkles className="h-3.5 w-3.5" />
                <span>Find Jobs</span>
              </button>
            </div>
          )}
        </div>

        {/* Save Status Alerts */}
        {saveSuccess && (
          <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center space-x-2 font-medium">
            <CheckCircle2 className="h-4 w-4 text-emerald-600 flex-shrink-0" />
            <span>{saveSuccess}</span>
          </div>
        )}
        {saveError && (
          <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center space-x-2 font-medium">
            <AlertCircle className="h-4 w-4 text-rose-600 flex-shrink-0" />
            <span>{saveError}</span>
          </div>
        )}

        {!profile?.has_profile ? (
          <div className="text-center py-10 space-y-3">
            <User className="h-12 w-12 text-slate-300 mx-auto" />
            <div>
              <p className="text-base font-semibold text-slate-800">No candidate profile yet</p>
              <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
                Please upload a resume in PDF or DOCX format above to extract your candidate name, skills taxonomy, and experience.
              </p>
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            {/* Candidate Identity Bar */}
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
              <div className="flex items-center space-x-3 w-full sm:w-auto">
                <div className="h-10 w-10 rounded-full bg-emerald-100 text-emerald-800 font-bold flex items-center justify-center text-sm flex-shrink-0">
                  {fullName ? fullName.charAt(0).toUpperCase() : 'C'}
                </div>
                <div className="flex-1 min-w-0">
                  <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Candidate Name</span>
                  {isEditingName ? (
                    <div className="flex items-center space-x-2 mt-1">
                      <input
                        type="text"
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Enter candidate name..."
                        className="px-2.5 py-1 text-sm font-semibold rounded-lg border border-slate-300 focus:outline-none focus:ring-1 focus:ring-emerald-500"
                      />
                      <button
                        onClick={() => setIsEditingName(false)}
                        className="px-2 py-1 text-xs bg-slate-200 hover:bg-slate-300 rounded font-medium text-slate-700"
                      >
                        Done
                      </button>
                    </div>
                  ) : (
                    <div className="flex items-center space-x-2">
                      <span className="text-base font-extrabold text-slate-900">
                        {fullName || 'Candidate (Name not detected)'}
                      </span>
                      <button
                        onClick={() => setIsEditingName(true)}
                        className="text-slate-400 hover:text-slate-700 p-1"
                        title="Edit candidate name"
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  )}
                </div>
              </div>

              {/* Contact meta */}
              <div className="flex items-center space-x-4 text-xs text-slate-600 flex-wrap gap-y-1">
                {profile?.email && (
                  <span className="flex items-center space-x-1">
                    <Mail className="h-3.5 w-3.5 text-slate-400" />
                    <span>{profile.email}</span>
                  </span>
                )}
                {profile?.phone && (
                  <span className="flex items-center space-x-1">
                    <Phone className="h-3.5 w-3.5 text-slate-400" />
                    <span>{profile.phone}</span>
                  </span>
                )}
                {profile?.location && (
                  <span className="flex items-center space-x-1">
                    <MapPin className="h-3.5 w-3.5 text-slate-400" />
                    <span>{profile.location}</span>
                  </span>
                )}
              </div>
            </div>

            {/* Target Job Roles & Location */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <label className="block text-xs font-bold uppercase tracking-wider text-slate-700">
                  Target Job Titles (comma-separated)
                </label>
                <input
                  type="text"
                  value={desiredRolesInput}
                  onChange={(e) => setDesiredRolesInput(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                  placeholder="e.g. Data Analyst, Machine Learning Engineer"
                />
              </div>
              <div className="space-y-2">
                <label className="block text-xs font-bold uppercase tracking-wider text-slate-700">
                  Preferred Location
                </label>
                <input
                  type="text"
                  value={locationInput}
                  onChange={(e) => setLocationInput(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                  placeholder="e.g. Shimla, India, Remote"
                />
              </div>
            </div>

            {/* Professional Summary */}
            <div className="space-y-2">
              <label className="block text-xs font-bold uppercase tracking-wider text-slate-700">
                Professional Summary
              </label>
              <textarea
                rows={3}
                value={summary}
                onChange={(e) => setSummary(e.target.value)}
                className="w-full rounded-xl border border-slate-300 p-3 text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                placeholder="Candidate summary..."
              />
            </div>

            {/* Canonical Skills Taxonomy */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <label className="block text-xs font-bold uppercase tracking-wider text-slate-700">
                  Canonical Skills ({skills.length})
                </label>
                <span className="text-xs text-slate-400">Grounded 5-factor matching uses these skills</span>
              </div>

              {/* Add Skill Form */}
              <form onSubmit={handleAddSkill} className="flex space-x-2">
                <input
                  type="text"
                  value={newSkillInput}
                  onChange={(e) => setNewSkillInput(e.target.value)}
                  placeholder="Add skill (e.g., Python, SQL, Excel, Docker)..."
                  className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                />
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold flex items-center space-x-1.5 transition"
                >
                  <Plus className="h-3.5 w-3.5" />
                  <span>Add</span>
                </button>
              </form>

              {/* Skill Badges */}
              <div className="flex flex-wrap gap-2 pt-2">
                {skills.map((skill, index) => (
                  <span
                    key={index}
                    className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-emerald-50 text-emerald-800 text-xs font-semibold border border-emerald-200 shadow-2xs"
                  >
                    <span>{skill}</span>
                    <button
                      type="button"
                      onClick={() => handleRemoveSkill(skill)}
                      className="text-emerald-500 hover:text-emerald-900 ml-1 rounded-full p-0.5 hover:bg-emerald-100 transition"
                      title="Remove skill"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </span>
                ))}
              </div>
            </div>

            {/* Education & Experience Details */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-4 border-t border-slate-100">
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                <div className="flex items-center space-x-2 text-xs font-bold uppercase text-slate-600 mb-2">
                  <GraduationCap className="h-4 w-4 text-emerald-600" />
                  <span>Education</span>
                </div>
                {profile?.education && profile.education.length > 0 ? (
                  profile.education.map((edu, idx) => (
                    <div key={idx} className="space-y-1">
                      <p className="text-sm font-bold text-slate-900">{edu.degree || 'Degree Program'}</p>
                      <p className="text-xs text-slate-600">{edu.institution || 'Educational Institution'}</p>
                      {edu.year && <p className="text-[11px] text-slate-400">Graduation Year: {edu.year}</p>}
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-slate-500 italic">No specific education details extracted.</p>
                )}
              </div>

              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                <div className="flex items-center space-x-2 text-xs font-bold uppercase text-slate-600 mb-2">
                  <Briefcase className="h-4 w-4 text-blue-600" />
                  <span>Experience Highlights</span>
                </div>
                {profile?.experience && profile.experience.length > 0 ? (
                  profile.experience.map((exp, idx) => (
                    <div key={idx} className="space-y-1">
                      <p className="text-sm font-bold text-slate-900">{exp.title || 'Technical Role'}</p>
                      <p className="text-xs text-slate-600">{exp.company || 'Organization'}</p>
                      {exp.duration && <p className="text-[11px] text-slate-400">Duration: {exp.duration}</p>}
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-slate-500 italic">No specific work experience details extracted.</p>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}