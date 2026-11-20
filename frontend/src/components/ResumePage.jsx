import React, { useState, useEffect } from 'react';
import { 
  UploadCloud, FileText, CheckCircle2, AlertCircle, RefreshCw, 
  Plus, X, Save, ShieldCheck, GraduationCap, Briefcase, Sparkles 
} from 'lucide-react';
import { uploadResume, getProfile, updateProfile } from '../services/api';

export default function ResumePage() {
  const [profile, setProfile] = useState(null);
  const [skills, setSkills] = useState([]);
  const [summary, setSummary] = useState('');
  const [newSkillInput, setNewSkillInput] = useState('');
  
  const [uploading, setUploading] = useState(false);
  const [uploadSuccess, setUploadSuccess] = useState(null);
  const [uploadError, setUploadError] = useState(null);

  const [savingProfile, setSavingProfile] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(null);
  const [saveError, setSaveError] = useState(null);

  useEffect(() => {
    loadCandidateProfile();
  }, []);

  const loadCandidateProfile = async () => {
    try {
      const data = await getProfile();
      if (data) {
        setProfile(data);
        setSkills(data.skills || []);
        setSummary(data.summary || '');
      }
    } catch (err) {
      console.error('Error fetching candidate profile:', err);
    }
  };

  const handleFileUpload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setUploadError(null);
    setUploadSuccess(null);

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
      setUploadSuccess(`Resume "${result.filename}" uploaded and parsed successfully! Extracted ${result.skills_count} canonical skills.`);
      
      // Update local state with newly extracted skills
      if (result.skills_detected) {
        setSkills(result.skills_detected);
      }
      if (result.summary) {
        setSummary(result.summary);
      }
      if (result.full_name && profile) {
        setProfile({ ...profile, full_name: result.full_name });
      }
    } catch (err) {
      setUploadError(err.message || 'Failed to upload or parse resume.');
    } finally {
      setUploading(false);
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
      await updateProfile({
        summary: summary,
        skills: skills,
        desired_roles: ['AI Engineer', 'Python Backend Developer', 'Data Scientist'],
        preferred_locations: ['Remote', 'India'],
        work_arrangement: 'Remote',
      });
      setSaveSuccess('Candidate profile and skills taxonomy updated successfully!');
    } catch (err) {
      setSaveError(err.message || 'Failed to save profile corrections.');
    } finally {
      setSavingProfile(false);
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-12">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 flex items-center space-x-2">
          <FileText className="h-6 w-6 text-emerald-600" />
          <span>Resume & Skills Management</span>
        </h1>
        <p className="text-sm text-slate-600 mt-1">
          Upload your resume in PDF or DOCX format. Review, augment, and save your extracted canonical skills taxonomy.
        </p>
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
              {uploading ? 'Parsing resume with PyMuPDF & AI...' : 'Click or drag resume here to upload'}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Supports PDF and DOCX up to 10MB. Text and skills are extracted securely.
            </p>
          </div>
        </div>
      </div>

      {/* Upload Status Alerts */}
      {uploadSuccess && (
        <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 flex items-start space-x-3 text-sm">
          <CheckCircle2 className="h-5 w-5 text-emerald-600 flex-shrink-0 mt-0.5" />
          <div className="flex-1">
            <p className="font-semibold">Upload Complete</p>
            <p>{uploadSuccess}</p>
          </div>
        </div>
      )}

      {uploadError && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 flex items-start space-x-3 text-sm">
          <AlertCircle className="h-5 w-5 text-rose-600 flex-shrink-0 mt-0.5" />
          <div className="flex-1">
            <p className="font-semibold">Parsing Error</p>
            <p>{uploadError}</p>
          </div>
        </div>
      )}

      {/* Profile Review and Skill Taxonomy Section */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-slate-100 gap-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900 flex items-center space-x-2">
              <ShieldCheck className="h-5 w-5 text-emerald-600" />
              <span>Extracted Candidate Profile</span>
            </h2>
            <p className="text-xs text-slate-500">
              Candidate name: <span className="font-semibold text-slate-800">{profile?.full_name || 'Ishita Sharma'}</span>
            </p>
          </div>
          <button
            onClick={handleSaveProfile}
            disabled={savingProfile}
            className="px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm transition shadow-sm flex items-center justify-center space-x-2 disabled:opacity-50"
          >
            <Save className={`h-4 w-4 ${savingProfile ? 'animate-spin' : ''}`} />
            <span>{savingProfile ? 'Saving...' : 'Save Profile Corrections'}</span>
          </button>
        </div>

        {/* Save Status Alerts */}
        {saveSuccess && (
          <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center space-x-2 font-medium">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            <span>{saveSuccess}</span>
          </div>
        )}
        {saveError && (
          <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center space-x-2 font-medium">
            <AlertCircle className="h-4 w-4 text-rose-600" />
            <span>{saveError}</span>
          </div>
        )}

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
            placeholder="AI Engineer & Backend Developer..."
          />
        </div>

        {/* Canonical Skills Taxonomy */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700">
              Canonical Skills ({skills.length})
            </label>
            <span className="text-xs text-slate-400">Used for grounded 5-factor matching</span>
          </div>

          {/* Add Skill Form */}
          <form onSubmit={handleAddSkill} className="flex space-x-2">
            <input
              type="text"
              value={newSkillInput}
              onChange={(e) => setNewSkillInput(e.target.value)}
              placeholder="Add skill (e.g., Docker, PyTorch, Kubernetes)..."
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

        {/* Education & Experience Preview Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-4 border-t border-slate-100">
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
            <div className="flex items-center space-x-2 text-xs font-bold uppercase text-slate-600 mb-2">
              <GraduationCap className="h-4 w-4 text-emerald-600" />
              <span>Education</span>
            </div>
            <p className="text-sm font-semibold text-slate-900">B.Tech / M.Sc in Computer Science / Data Science</p>
            <p className="text-xs text-slate-500 mt-0.5">Graduation Year: 2024</p>
          </div>

          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
            <div className="flex items-center space-x-2 text-xs font-bold uppercase text-slate-600 mb-2">
              <Briefcase className="h-4 w-4 text-blue-600" />
              <span>Experience Highlights</span>
            </div>
            <p className="text-sm font-semibold text-slate-900">AI & Data Science (1+ Years)</p>
            <p className="text-xs text-slate-500 mt-0.5">Machine Learning, Agentic Workflows & FastAPI</p>
          </div>
        </div>
      </div>
    </div>
  );
}
