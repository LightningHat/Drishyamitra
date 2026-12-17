import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import api, { auth } from '../utils/api';

const AppContext = createContext(null);

export const AppProvider = ({ children }) => {
    const [user, setUser] = useState(auth.getUser());
    const [token, setToken] = useState(auth.getToken());
    // Bumped whenever photos/people change so every page can refetch.
    const [dataVersion, setDataVersion] = useState(0);

    const login = useCallback(async (username, password) => {
        const { data } = await api.post('/auth/login', { username, password });
        auth.save(data);
        setUser(data.user);
        setToken(data.access_token);
        return data.user;
    }, []);

    const logout = useCallback(() => {
        auth.clear();
        setUser(null);
        setToken(null);
    }, []);

    const refreshData = useCallback(() => setDataVersion((v) => v + 1), []);

    useEffect(() => {
        const onLogout = () => {
            setUser(null);
            setToken(null);
        };
        window.addEventListener('auth:logout', onLogout);
        return () => window.removeEventListener('auth:logout', onLogout);
    }, []);

    return (
        <AppContext.Provider value={{ user, token, isAuthenticated: !!token, login, logout, dataVersion, refreshData }}>
            {children}
        </AppContext.Provider>
    );
};

export const useApp = () => useContext(AppContext);
