import React, { Suspense, lazy } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import Layout from './components/Layout';
import { AppProvider, useApp } from './Context/AppContext';
import Home from './pages/Home';
import Auth from './pages/Auth';

// Code splitting: app pages load on demand
const Gallery = lazy(() => import('./pages/Gallery'));
const People = lazy(() => import('./pages/People'));
const PersonDetail = lazy(() => import('./pages/PersonDetail'));
const Chatbot = lazy(() => import('./pages/Chatbot'));
const History = lazy(() => import('./pages/History'));

const Loader = () => (
    <div className="h-full min-h-[50vh] flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600" />
    </div>
);

const Protected = ({ children }) => {
    const { isAuthenticated } = useApp();
    if (!isAuthenticated) return <Navigate to="/login" replace />;
    return (
        <Layout>
            <Suspense fallback={<Loader />}>{children}</Suspense>
        </Layout>
    );
};

const PublicOnly = ({ children }) => {
    const { isAuthenticated } = useApp();
    return isAuthenticated ? <Navigate to="/gallery" replace /> : children;
};

export function AppRoutes() {
    return (
        <Routes>
            <Route path="/" element={<PublicOnly><Home /></PublicOnly>} />
            <Route path="/login" element={<PublicOnly><Auth isLogin /></PublicOnly>} />
            <Route path="/register" element={<PublicOnly><Auth isLogin={false} /></PublicOnly>} />

            <Route path="/gallery" element={<Protected><Gallery /></Protected>} />
            <Route path="/people" element={<Protected><People /></Protected>} />
            <Route path="/people/:id" element={<Protected><PersonDetail /></Protected>} />
            <Route path="/chat" element={<Protected><Chatbot /></Protected>} />
            <Route path="/history" element={<Protected><History /></Protected>} />

            <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
    );
}

function App() {
    return (
        <AppProvider>
            <Router>
                <Toaster position="top-right" />
                <AppRoutes />
            </Router>
        </AppProvider>
    );
}

export default App;
