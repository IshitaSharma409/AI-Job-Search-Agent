/**
 * Platform-specific external job search URL builder and parameter derivation.
 * Supports: LinkedIn, Naukri, Indeed, Glassdoor.
 * Never invents unrelated job titles or converts bare skills into job titles.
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
    complianceNotice: 'External results on LinkedIn are not fetched or scored inside this app. You review listings and apply directly on LinkedIn.',
  },
  {
    id: 'naukri',
    name: 'Naukri',
    color: 'indigo',
    iconColor: '#4a90e2',
    accentClass: 'bg-indigo-600 hover:bg-indigo-700 text-white',
    badgeClass: 'bg-indigo-50 text-indigo-700 border-indigo-200',
    description: 'Premier Indian employment portal featuring tech vacancies, enterprise roles, and remote jobs.',
    complianceNotice: 'External results on Naukri are not fetched or scored inside this app. You review listings and apply directly on Naukri.com.',
  },
  {
    id: 'indeed',
    name: 'Indeed',
    color: 'sky',
    iconColor: '#2164f3',
    accentClass: 'bg-sky-600 hover:bg-sky-700 text-white',
    badgeClass: 'bg-sky-50 text-sky-700 border-sky-200',
    description: 'Worldwide employment search engine indexing vacancies across company portals and direct boards.',
    complianceNotice: 'External results on Indeed are not fetched or scored inside this app. You review listings and apply directly on Indeed.',
  },
  {
    id: 'glassdoor',
    name: 'Glassdoor',
    color: 'emerald',
    iconColor: '#0caa41',
    accentClass: 'bg-emerald-600 hover:bg-emerald-700 text-white',
    badgeClass: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    description: 'Job search combined with verified company ratings, salaries, and interview reviews.',
    complianceNotice: 'External results on Glassdoor are not fetched or scored inside this app. You review listings and apply directly on Glassdoor.',
  },
];

const ROLE_NOUN_REGEX = /\b(engineer|developer|analyst|scientist|intern|architect|specialist|consultant|manager|lead|researcher|designer|administrator|programmer|associate|coordinator|executive|technician)\b/i;

const PLACEHOLDER_TITLES = new Set([
  '',
  'technical experience',
  'not detected',
  'candidate',
  'untitled',
  'recent',
  'organization / lab',
]);

const KNOWN_BARE_SKILLS = new Set([
  'python', 'sql', 'mysql', 'postgresql', 'sqlite', 'excel', 'pandas', 'numpy',
  'react', 'javascript', 'typescript', 'fastapi', 'flask', 'django', 'docker',
  'kubernetes', 'aws', 'azure', 'gcp', 'git', 'github', 'linux', 'tensorflow',
  'pytorch', 'keras', 'scikit-learn', 'langchain', 'langgraph', 'chromadb',
  'power bi', 'tableau', 'matplotlib', 'seaborn', 'statistics', 'nlp', 'opencv',
  'machine learning', 'deep learning', 'data analysis', 'generative ai',
]);

/**
 * Validate whether a string is a genuine job title rather than a bare skill or placeholder.
 */
export function isValidJobTitle(candidate, skills = []) {
  if (!candidate || typeof candidate !== 'string') return false;
  const cleaned = candidate.replace(/\(.*?\)/g, '').replace(/\s+/g, ' ').trim();
  if (!cleaned || cleaned.length < 3 || cleaned.length > 70) return false;
  const lower = cleaned.toLowerCase();
  if (PLACEHOLDER_TITLES.has(lower)) return false;

  const skillSet = new Set(KNOWN_BARE_SKILLS);
  for (const sk of (skills || [])) {
    if (sk) skillSet.add(String(sk).trim().toLowerCase());
  }
  if (skillSet.has(lower) && !ROLE_NOUN_REGEX.test(cleaned)) {
    return false;
  }
  return ROLE_NOUN_REGEX.test(cleaned);
}

/**
 * Clean role title from resume experience or desired roles.
 * Returns '' if invalid or absent (never invents an unrelated title).
 */
export function cleanRoleTitle(rawTitle, skills = []) {
  if (!rawTitle || typeof rawTitle !== 'string') return '';
  const cleaned = rawTitle.replace(/\(.*?\)/g, '').replace(/\s+/g, ' ').trim();
  return isValidJobTitle(cleaned, skills) ? cleaned : '';
}

/**
 * Combine role and selected skills into a clean deduplicated keyword string.
 */
export function buildKeywordsString(role = '', skills = []) {
  const parts = [];
  const seen = new Set();
  const cleanRole = (role || '').trim();
  if (cleanRole) {
    parts.push(cleanRole);
    for (const w of cleanRole.toLowerCase().split(/\s+/)) {
      if (w) seen.add(w);
    }
  }
  for (const sk of (skills || [])) {
    const cleanSk = String(sk || '').trim();
    if (!cleanSk) continue;
    const lowerSk = cleanSk.toLowerCase();
    if (cleanRole.toLowerCase().includes(lowerSk)) continue;
    if (!seen.has(lowerSk)) {
      parts.push(cleanSk);
      seen.add(lowerSk);
    }
  }
  return parts.join(' ').trim();
}

/**
 * Derive search terms from the currently selected candidate profile.
 */
export function deriveSearchTermsFromProfile(profile, overrides = {}) {
  const hasResume = Boolean(
    profile && (
      profile.has_profile ||
      profile.full_name ||
      (profile.skills && profile.skills.length > 0) ||
      (profile.experience && profile.experience.length > 0) ||
      (profile.desired_roles && profile.desired_roles.length > 0)
    )
  );

  const profileSkills = Array.isArray(profile?.skills) ? profile.skills : [];

  // 1. Role derivation (never convert skills into titles, never invent unrelated roles)
  let role = '';
  if (overrides.role !== undefined) {
    role = String(overrides.role || '').trim();
  } else if (hasResume) {
    const desiredList = Array.isArray(profile?.desired_roles) ? profile.desired_roles : [];
    for (const candidate of desiredList) {
      const cleaned = cleanRoleTitle(candidate, profileSkills);
      if (cleaned) {
        role = cleaned;
        break;
      }
    }
    if (!role && Array.isArray(profile?.experience)) {
      for (const exp of profile.experience) {
        const cleaned = cleanRoleTitle(exp?.title, profileSkills);
        if (cleaned) {
          role = cleaned;
          break;
        }
      }
    }
  }

  // 2. Skills derivation
  const skills = overrides.skills !== undefined
    ? (overrides.skills || []).map(s => String(s).trim()).filter(Boolean)
    : profileSkills.slice(0, 4);

  // 3. Location derivation
  let location = '';
  if (overrides.location !== undefined) {
    location = String(overrides.location || '').trim();
  } else if (profile?.location) {
    const loc = String(profile.location).trim();
    if (loc.toLowerCase().includes('remote')) {
      location = 'Remote';
    } else if (loc.toLowerCase().includes('india')) {
      const parts = loc.split(',');
      location = parts[0].trim() || 'India';
    } else {
      location = loc.split(',')[0].trim();
    }
  } else if (profile?.preferred_locations && profile.preferred_locations.length > 0) {
    location = String(profile.preferred_locations[0]).trim();
  } else if (profile?.preferences?.preferred_locations && profile.preferences.preferred_locations.length > 0) {
    location = String(profile.preferences.preferred_locations[0]).trim();
  } else if (String(profile?.preferences?.work_arrangement || profile?.work_arrangement || '').toLowerCase() === 'remote') {
    location = 'Remote';
  }

  // 4. Keywords derivation
  const keywords = overrides.keywords !== undefined
    ? String(overrides.keywords || '').trim()
    : buildKeywordsString(role, overrides.skills !== undefined ? skills : skills.slice(0, 3));

  const hasValidSearchTerms = Boolean(role || keywords);
  let validationMessage = null;
  if (!hasResume && !hasValidSearchTerms) {
    validationMessage = 'No resume selected. Upload a resume or enter a job title or search keywords before launching.';
  } else if (!hasValidSearchTerms) {
    validationMessage = 'No clear target job title or search keywords found in this resume. Enter a job title or keywords before searching.';
  } else if (!role && keywords) {
    validationMessage = 'No explicit job title was detected in this resume. Using extracted skills as keywords—you can add a job title above.';
  }

  return {
    hasResume,
    hasValidSearchTerms,
    canLaunch: hasValidSearchTerms,
    validationMessage,
    candidateName: profile?.full_name || null,
    resumeId: profile?.resume_id || null,
    role,
    skills,
    location,
    keywords,
  };
}

/**
 * Build URL-encoded platform search URL.
 * Returns '' when keywords are empty so broken searches are never launched.
 */
export function buildPlatformSearchUrl(platformId, keywords, location = '') {
  const cleanKeywords = (keywords || '').trim();
  if (!cleanKeywords) return '';

  const cleanLocation = (location || '').trim();
  const encK = encodeURIComponent(cleanKeywords);
  const encL = encodeURIComponent(cleanLocation);
  const pid = (platformId || '').toLowerCase().trim();

  switch (pid) {
    case 'linkedin':
      return cleanLocation
        ? `https://www.linkedin.com/jobs/search/?keywords=${encK}&location=${encL}`
        : `https://www.linkedin.com/jobs/search/?keywords=${encK}`;

    case 'naukri':
      return cleanLocation
        ? `https://www.naukri.com/search?k=${encK}&l=${encL}`
        : `https://www.naukri.com/search?k=${encK}`;

    case 'indeed': {
      const locLower = cleanLocation.toLowerCase();
      const isIndia = ['india', 'bengaluru', 'bangalore', 'delhi', 'mumbai', 'shimla', 'hyderabad', 'pune', 'chennai', 'noida', 'gurgaon']
        .some(city => locLower.includes(city));
      const base = isIndia ? 'https://in.indeed.com/jobs' : 'https://www.indeed.com/jobs';
      return cleanLocation
        ? `${base}?q=${encK}&l=${encL}`
        : `${base}?q=${encK}`;
    }

    case 'glassdoor':
      return cleanLocation
        ? `https://www.glassdoor.com/Job/jobs.htm?sc.keyword=${encK}&locKeyword=${encL}`
        : `https://www.glassdoor.com/Job/jobs.htm?sc.keyword=${encK}`;

    default:
      return `https://www.google.com/search?q=${encodeURIComponent(`${cleanKeywords} ${cleanLocation} jobs`.trim())}`;
  }
}
