import axios from 'axios';

const rawApiBaseUrl = import.meta.env.VITE_API_BASE_URL || '';
const apiBaseUrl = rawApiBaseUrl.replace(/\/api\/?$/, '');

const agentApi = axios.create({
  baseURL: `${apiBaseUrl}/api/agent`,
  headers: {
    'Content-Type': 'application/json',
  },
});

export default agentApi;
