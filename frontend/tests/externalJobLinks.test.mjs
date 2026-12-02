import test from 'node:test';
import assert from 'node:assert/strict';
import {
  isValidJobTitle,
  cleanRoleTitle,
  buildKeywordsString,
  deriveSearchTermsFromProfile,
  buildPlatformSearchUrl,
} from '../src/utils/externalJobLinks.js';

test('isValidJobTitle rejects bare skills and placeholders', () => {
  assert.equal(isValidJobTitle('Python', ['Python']), false);
  assert.equal(isValidJobTitle('SQL', ['SQL']), false);
  assert.equal(isValidJobTitle('Technical Experience', []), false);
  assert.equal(isValidJobTitle('Machine Learning Engineer', ['Python']), true);
  assert.equal(isValidJobTitle('Data Analyst Intern (Fictional)', ['Python']), true);
});

test('deriveSearchTermsFromProfile uses selected resume role without inventing defaults', () => {
  const missingRoleProfile = {
    has_profile: true,
    full_name: 'Aarav',
    skills: ['Python', 'FastAPI', 'PostgreSQL'],
    desired_roles: ['Python'],
    experience: [],
    location: 'Bengaluru, India',
  };

  const terms = deriveSearchTermsFromProfile(missingRoleProfile);
  assert.equal(terms.role, '');
  assert.equal(terms.location, 'Bengaluru');
  assert.ok(terms.keywords.includes('Python'));
  assert.ok(terms.validationMessage);
});

test('deriveSearchTermsFromProfile handles missing resume cleanly', () => {
  const emptyTerms = deriveSearchTermsFromProfile(null);
  assert.equal(emptyTerms.hasResume, false);
  assert.equal(emptyTerms.role, '');
  assert.equal(emptyTerms.keywords, '');
  assert.equal(emptyTerms.canLaunch, false);
  assert.equal(buildPlatformSearchUrl('linkedin', emptyTerms.keywords, emptyTerms.location), '');
});

test('buildPlatformSearchUrl URL-encodes special characters for all 4 platforms', () => {
  const kw = 'C++ Developer / AI & ML';
  const loc = 'Bengaluru / Remote, India';

  for (const pid of ['linkedin', 'naukri', 'indeed', 'glassdoor']) {
    const url = buildPlatformSearchUrl(pid, kw, loc);
    assert.ok(url.startsWith('https://'));
    assert.ok(!url.includes(' '), `URL for ${pid} must not contain raw spaces`);
    assert.ok(url.includes('C%2B%2B'), `URL for ${pid} must encode C++`);
  }
  assert.ok(buildPlatformSearchUrl('indeed', 'Python Developer', 'India').startsWith('https://in.indeed.com/jobs'));
});

test('buildKeywordsString preserves role and deduplicates skills', () => {
  assert.equal(
    buildKeywordsString('Python Backend Developer', ['Python', 'FastAPI', 'SQL']),
    'Python Backend Developer FastAPI SQL'
  );
});
