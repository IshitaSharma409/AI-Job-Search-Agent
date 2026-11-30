/**
 * Platform-specific external job search URL builder and parameter derivation.
 * Supports: LinkedIn, Naukri, Indeed, Glassdoor.
 */

export const SUPPORTED_EXTERNAL_PLATFORMS = [
  {
    id: 'linkedin',
    name: 'LinkedIn',
    color: 'blue',
    iconColor: '#0a66c2',
    accentClass: 'bg-blue-600 hover:bg-blue-700 text-white',
    badgeClass: 'bg-blue-50 text-blue-700 border-blue-200',
    description: 'Professional networking platform. Connect directly with recruiters and hiring managers.',
    complianceNotice: 'Search and apply directly on LinkedIn Jobs. No credentials required or collected.',
  },
  {
    id: 'naukri',
    name: 'Naukri',
    color: 'indigo',
    iconColor: '#4a90e2',
    accentClass: 'bg-indigo-600 hover:bg-indigo-700 text-white',
    badgeClass: 'bg-indigo-50 text-indigo-700 border-indigo-200',
    description: 'Premier Indian employment portal featuring tech vacancies, enterprise roles, and remote jobs.',
    complianceNotice: 'Search and apply directly on Naukri.com. Review company requirements on their official listing.',
  },
  {
    id: 'indeed',
    name: 'Indeed',
    color: 'sky',
    iconColor: '#2164f3',
    accentClass: 'bg-sky-600 hover:bg-sky-700 text-white',
    badgeClass: 'bg-sky-50 text-sky-700 border-sky-200',
    description: 'Worldwide employment search engine indexing vacancies across company portals and direct boards.',
    complianceNotice: 'Search and apply directly on Indeed. No automated submission is performed.',
  },
  {
    id: 'glassdoor',
    name: 'Glassdoor',
    color: 'emerald',
    iconColor: '#0caa41',
    accentClass: 'bg-emerald-600 hover:bg-emerald-700 text-white',
    badgeClass: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    description: 'Job search combined with verified company ratings, salaries, and interview reviews.',
    complianceNotice: 'Search and apply directly on Glassdoor. Compare salary benchmarks and workplace insights.',
  },
];

/**
 * Clean role title from resume experience or desired roles.
 */
export function cleanRoleTitle(rawTitle) {
  if (!rawTitle || typeof rawTitle !== 'string') return 'Data Analyst';
  // Remove parenthetical notes e.g. (Fictional), (Contract)
  let cleaned = rawTitle.replace(/\(.*?\)/g, '').trim();
  cleaned = cleaned.replace(/\s+/g, ' ');
  return cleaned || 'Data Analyst';
}

/**
 * Derive search terms from candidate profile.
 */
export function deriveSearchTermsFromProfile(profile, overrides = {}) {
  const hasResume = Boolean(profile && (profile.has_profile || (profile.skills && profile.skills.length > 0)));

  // Role derivation
  let role = overrides.role;
  if (!role || !role.trim()) {
    if (profile?.experience && profile.experience.length > 0) {
      role = cleanRoleTitle(profile.experience[0].title);
    } else if (profile?.desired_roles && profile.desired_roles.length > 0) {
      role = profile.desired_roles[0];
    } else {
      role = 'Data Analyst';
    }
  }

  // Skills derivation (take top 3-4 canonical skills)
  let skills = overrides.skills;
  if (!skills) {
    const rawSkills = profile?.skills || [];
    skills = rawSkills.slice(0, 4);
  }

  // Location derivation
  let location = overrides.location;
  if (!location || !location.trim()) {
    if (profile?.location) {
      const loc = profile.location;
      if (loc.toLowerCase().includes('remote')) {
        location = 'Remote';
      } else if (loc.toLowerCase().includes('india')) {
        const parts = loc.split(',');
        location = parts[0].trim() || 'India';
      } else {
        location = loc.split(',')[0].trim();
      }
    } else if (profile?.preferred_locations && profile.preferred_locations.length > 0) {
      location = profile.preferred_locations[0];
    } else {
      location = 'Remote';
    }
  }

  const skillStr = skills.slice(0, 3).join(' ');
  const keywords = `${role} ${skillStr}`.trim();

  return {
    hasResume,
    candidateName: profile?.full_name || null,
    resumeId: profile?.resume_id || null,
    role: role.trim(),
    skills,
    location: location.trim(),
    keywords,
  };
}

/**
 * Build URL-encoded platform search URL.
 */
export function buildPlatformSearchUrl(platformId, keywords, location = '') {
  const encK = encodeURIComponent((keywords || '').trim());
  const encL = encodeURIComponent((location || '').trim());
  const pid = (platformId || '').toLowerCase().trim();

  switch (pid) {
    case 'linkedin':
      return location && location.trim()
        ? `https://www.linkedin.com/jobs/search/?keywords=${encK}&location=${encL}`
        : `https://www.linkedin.com/jobs/search/?keywords=${encK}`;

    case 'naukri': {
      const locParam = location && location.trim() ? encL : 'india';
      return `https://www.naukri.com/search?k=${encK}&l=${locParam}`;
    }

    case 'indeed': {
      const locLower = (location || '').toLowerCase();
      const isIndia = locLower.includes('india') || locLower.includes('bengaluru') || locLower.includes('delhi') || locLower.includes('mumbai') || locLower.includes('shimla');
      const base = isIndia ? 'https://in.indeed.com/jobs' : 'https://www.indeed.com/jobs';
      return location && location.trim()
        ? `${base}?q=${encK}&l=${encL}`
        : `${base}?q=${encK}`;
    }

    case 'glassdoor':
      return location && location.trim()
        ? `https://www.glassdoor.com/Job/jobs.htm?sc.keyword=${encK}&locKeyword=${encL}`
        : `https://www.glassdoor.com/Job/jobs.htm?sc.keyword=${encK}`;

    default:
      return `https://www.google.com/search?q=${encodeURIComponent(`${keywords} ${location} jobs`)}`;
  }
}
