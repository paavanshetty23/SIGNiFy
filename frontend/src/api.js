import axios from 'axios';

const API_BASE_URL = '/api';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const processVideo = async (file = null, youtubeUrl = null) => {
  if (file) {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await api.post('/process-video', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  } else if (youtubeUrl) {
    const formData = new FormData();
    formData.append('youtube_url', youtubeUrl);
    
    const response = await api.post('/process-video', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }
  
  throw new Error('Either file or YouTube URL must be provided');
};

export const processVideoGlb = async (file = null, youtubeUrl = null) => {
  const formData = new FormData();

  if (file) {
    formData.append('file', file);
  } else if (youtubeUrl) {
    formData.append('youtube_url', youtubeUrl);
  } else {
    throw new Error('Either file or YouTube URL must be provided');
  }

  const response = await api.post('/process-video-glb', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const getJobStatus = async (jobId) => {
  const response = await api.get(`/job-status/${jobId}`);
  return response.data;
};

export const getResult = async (jobId) => {
  const response = await api.get(`/result/${jobId}`);
  return response.data;
};

export const downloadResult = (jobId) => {
  return `${API_BASE_URL}/download/${jobId}`;
};

export const downloadGlb = (jobId) => {
  return `${API_BASE_URL}/download-glb/${jobId}`;
};

export const previewGlb = (jobId, cacheBuster = null) => {
  // Optionally append a cache-busting query parameter. Prefer a deterministic
  // generated timestamp when available (result.generated_at) to keep URLs
  // stable across reloads for the same job, but allow fresh preview when null.
  let url = `${API_BASE_URL}/preview-glb/${jobId}`;
  const ts = cacheBuster ? encodeURIComponent(cacheBuster) : Date.now();
  return `${url}?_=${ts}`;
};

export const downloadTranscript = (jobId) => {
  return `${API_BASE_URL}/download-transcript/${jobId}`;
};
