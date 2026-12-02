import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    let message = 'An unexpected error occurred';
    if (error.response?.data) {
      const data = error.response.data;
      if (typeof data.detail === 'string') {
        message = data.detail;
      } else if (data.detail?.message) {
        message = data.detail.message;
      } else if (data.message) {
        message = data.message;
      }
    } else if (error.message) {
      message = error.message;
    }
    const enhancedError = new Error(message);
    enhancedError.originalError = error;
    enhancedError.status = error.response?.status;
    enhancedError.data = error.response?.data;
    console.error('API Error:', message);
    return Promise.reject(enhancedError);
  }
);

// Health & System
export const checkHealth = async () => {
  const response = await apiClient.get('/health');
  return response.data;
};

// Candidate Profile Endpoints
export const getProfile = async () => {
  const response = await apiClient.get('/profiles/current');
  return response.data;
};

export const updateProfile = async (profileData) => {
  const response = await apiClient.put('/profiles/current', profileData);
  return response.data;
};

// Resume Upload & Extraction Endpoints
export const uploadResume = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  const response = await apiClient.post('/resumes/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const listResumes = async () => {
  const response = await apiClient.get('/resumes/');
  return response.data;
};

export const getActiveResume = async () => {
  const response = await apiClient.get('/resumes/active');
  return response.data;
};

export const selectActiveResume = async (resumeId) => {
  const response = await apiClient.post(`/resumes/${resumeId}/select`);
  return response.data;
};

export const deleteResume = async (resumeId) => {
  const response = await apiClient.delete(`/resumes/${resumeId}`);
  return response.data;
};

// Multi-Source Platform Metadata & Job Search Endpoints
export const getSourcePlatforms = async () => {
  const response = await apiClient.get('/jobs/sources');
  return response.data;
};

export const searchJobs = async (params = {}) => {
  const payload = {
    query: params.query || '',
    title: params.title ?? null,
    keywords: params.keywords ?? null,
    location: params.location ?? '',
    work_arrangement: params.work_arrangement || null,
    limit: params.limit || 50,
    sources: params.sources && params.sources.length > 0 ? params.sources : null,
    resume_id: params.resume_id || null,
  };
  const response = await apiClient.post('/jobs/search', payload);
  return response.data;
};

export const getSavedJobs = async () => {
  const response = await apiClient.get('/jobs/saved');
  return response.data;
};

export const syncExistingJobs = async () => {
  const response = await apiClient.post('/jobs/sync/existing');
  return response.data;
};

export const getJobDetail = async (jobId) => {
  const response = await apiClient.get(`/jobs/${jobId}`);
  return response.data;
};

export const getExternalJobLinks = async (params = {}) => {
  const response = await apiClient.get('/jobs/external-links', { params });
  return response.data;
};

// Real Application & Interview Tracking Endpoints
export const getApplications = async (statusFilter = null) => {
  const params = statusFilter ? { status_filter: statusFilter } : {};
  const response = await apiClient.get('/applications/', { params });
  return response.data;
};

export const getApplicationStats = async () => {
  const response = await apiClient.get('/applications/stats');
  return response.data;
};

export const createApplication = async (applicationData) => {
  const response = await apiClient.post('/applications/', applicationData);
  return response.data;
};

export const updateApplication = async (applicationId, updateData) => {
  const response = await apiClient.patch(`/applications/${applicationId}`, updateData);
  return response.data;
};

export const deleteApplication = async (applicationId) => {
  const response = await apiClient.delete(`/applications/${applicationId}`);
  return response.data;
};

export default apiClient;
