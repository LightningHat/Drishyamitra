/**
 * Runtime configuration.
 * REACT_APP_API_URL overrides the backend URL. In a production build served by nginx
 * (docker-compose) the API is proxied on the same origin, so the default is ''.
 */
const defaultApi = process.env.NODE_ENV === 'production' ? '' : 'http://localhost:5000';

const config = {
    apiUrl: (process.env.REACT_APP_API_URL ?? defaultApi).replace(/\/$/, ''),
    appTitle: 'Drishyamitra AI',
    environment: process.env.NODE_ENV || 'development',
};

export default config;
