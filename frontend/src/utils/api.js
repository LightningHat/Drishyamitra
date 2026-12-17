import axios from 'axios';
import config from './config';

const TOKEN_KEY = 'token';
const REFRESH_KEY = 'refresh_token';
const USER_KEY = 'user';

export const auth = {
    getToken: () => localStorage.getItem(TOKEN_KEY),
    getUser: () => {
        try {
            return JSON.parse(localStorage.getItem(USER_KEY));
        } catch {
            return null;
        }
    },
    save: ({ access_token, refresh_token, user }) => {
        if (access_token) localStorage.setItem(TOKEN_KEY, access_token);
        if (refresh_token) localStorage.setItem(REFRESH_KEY, refresh_token);
        if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
    },
    clear: () => {
        [TOKEN_KEY, REFRESH_KEY, USER_KEY].forEach((k) => localStorage.removeItem(k));
    },
};

const api = axios.create({ baseURL: `${config.apiUrl}/api` });

api.interceptors.request.use((req) => {
    const token = auth.getToken();
    if (token && !req.headers.Authorization) req.headers.Authorization = `Bearer ${token}`;
    return req;
});

// On an expired access token, use the refresh token once and replay the request.
let refreshing = null;
api.interceptors.response.use(
    (res) => res,
    async (error) => {
        const { response, config: original } = error;
        const refreshToken = localStorage.getItem(REFRESH_KEY);
        const isAuthCall = original?.url?.startsWith('/auth/');
        if (response?.status === 401 && refreshToken && !original._retry && !isAuthCall) {
            original._retry = true;
            try {
                refreshing =
                    refreshing ||
                    axios.post(`${config.apiUrl}/api/auth/refresh`, null, {
                        headers: { Authorization: `Bearer ${refreshToken}` },
                    });
                const { data } = await refreshing;
                auth.save({ access_token: data.access_token });
                original.headers.Authorization = `Bearer ${data.access_token}`;
                return api(original);
            } catch (e) {
                auth.clear();
                window.dispatchEvent(new Event('auth:logout'));
            } finally {
                refreshing = null;
            }
        } else if (response?.status === 401 && !isAuthCall) {
            auth.clear();
            window.dispatchEvent(new Event('auth:logout'));
        }
        return Promise.reject(error);
    }
);

/** Human-readable message from an axios error. */
export const errorMessage = (err, fallback = 'Something went wrong') =>
    err?.response?.data?.error || err?.response?.data?.message || (err?.request && !err?.response ? 'Cannot reach the server' : null) || fallback;

/** URL for <img src>: the JWT goes in the query string because <img> cannot send headers. */
export const photoUrl = (photoId, { download = false } = {}) =>
    `${config.apiUrl}/api/photos/${photoId}/file?jwt=${encodeURIComponent(auth.getToken() || '')}${download ? '&download=1' : ''}`;

export const faceThumbUrl = (faceId) =>
    `${config.apiUrl}/api/faces/${faceId}/thumbnail?jwt=${encodeURIComponent(auth.getToken() || '')}`;

export default api;
