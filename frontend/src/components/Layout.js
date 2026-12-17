import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Image as ImageIcon, Users, MessageSquare, History, LogOut } from 'lucide-react';
import { motion } from 'framer-motion';
import ChatAssistant from './ChatAssistant';
import { useApp } from '../Context/AppContext';

const NAV = [
    { icon: ImageIcon, label: 'Gallery', to: '/gallery' },
    { icon: Users, label: 'People', to: '/people' },
    { icon: MessageSquare, label: 'AI Assistant', to: '/chat' },
    { icon: History, label: 'History', to: '/history' },
];

const SidebarItem = ({ icon: Icon, label, to, active }) => (
    <Link to={to}>
        <motion.div
            whileHover={{ x: 4 }}
            whileTap={{ scale: 0.97 }}
            className={`flex items-center space-x-3 p-3 rounded-xl transition-all ${active ? 'bg-indigo-600 text-white shadow-md' : 'text-slate-500 hover:bg-slate-100'}`}
        >
            <Icon size={20} />
            <span className="font-semibold text-sm">{label}</span>
        </motion.div>
    </Link>
);

const Layout = ({ children }) => {
    const location = useLocation();
    const navigate = useNavigate();
    const { user, logout } = useApp();
    const isActive = (to) => location.pathname === to || location.pathname.startsWith(`${to}/`);

    const handleLogout = () => {
        logout();
        navigate('/login');
    };

    return (
        <div className="flex h-screen bg-slate-50 overflow-hidden">
            <aside className="w-64 bg-white border-r border-slate-200 hidden md:flex flex-col p-6 shrink-0">
                <Link to="/gallery" className="flex items-center space-x-3 mb-10 px-2">
                    <div className="w-10 h-10 bg-indigo-600 rounded-xl flex items-center justify-center text-white shadow-lg">
                        <ImageIcon size={24} />
                    </div>
                    <h1 className="text-xl font-bold text-slate-800">Drishyamitra</h1>
                </Link>

                <nav className="flex-1 space-y-1">
                    {NAV.map((item) => (
                        <SidebarItem key={item.to} {...item} active={isActive(item.to)} />
                    ))}
                </nav>

                <div className="border-t border-slate-100 pt-4 mt-auto">
                    {user && (
                        <div className="px-3 mb-2">
                            <p className="text-sm font-semibold text-slate-700 truncate">{user.username}</p>
                            <p className="text-xs text-slate-400 truncate">{user.email}</p>
                        </div>
                    )}
                    <button onClick={handleLogout} className="flex items-center space-x-3 p-3 text-slate-400 hover:text-red-500 transition-colors font-medium text-sm">
                        <LogOut size={18} />
                        <span>Sign Out</span>
                    </button>
                </div>
            </aside>

            <main className="flex-1 flex flex-col overflow-hidden relative">
                <header className="h-16 bg-white border-b border-slate-200 flex items-center justify-between px-4 md:px-8 shrink-0 z-10">
                    <div className="text-slate-400 text-sm italic font-medium hidden md:block">AI Photo Management System</div>
                    <div className="font-bold text-indigo-600 md:hidden">Drishyamitra</div>
                    <button onClick={handleLogout} className="md:hidden text-slate-400" aria-label="Sign out">
                        <LogOut size={18} />
                    </button>
                </header>

                <div className="flex-1 overflow-y-auto p-4 md:p-8 pb-24 md:pb-8">
                    <motion.div key={location.pathname} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="max-w-7xl mx-auto">
                        {children}
                    </motion.div>
                </div>

                {/* Mobile bottom navigation */}
                <nav className="md:hidden fixed bottom-0 inset-x-0 bg-white border-t border-slate-200 flex justify-around py-2 z-30">
                    {NAV.map(({ icon: Icon, label, to }) => (
                        <Link key={to} to={to} className={`flex flex-col items-center text-[10px] font-semibold ${isActive(to) ? 'text-indigo-600' : 'text-slate-400'}`}>
                            <Icon size={20} />
                            {label}
                        </Link>
                    ))}
                </nav>

                {location.pathname !== '/chat' && (
                    <div className="hidden md:block">
                        <ChatAssistant />
                    </div>
                )}
            </main>
        </div>
    );
};

export default Layout;
