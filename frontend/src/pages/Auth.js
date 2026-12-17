import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Camera, Loader2 } from 'lucide-react';
import toast from 'react-hot-toast';
import api, { errorMessage } from '../utils/api';
import { useApp } from '../Context/AppContext';

const Auth = ({ isLogin }) => {
    const [form, setForm] = useState({ username: '', email: '', password: '' });
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();
    const { login } = useApp();

    const update = (key) => (e) => setForm({ ...form, [key]: e.target.value });

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        try {
            if (isLogin) {
                const user = await login(form.username, form.password);
                toast.success(`Welcome back, ${user.username}!`);
                navigate('/gallery');
            } else {
                await api.post('/auth/register', form);
                await login(form.username, form.password);
                toast.success('Account created!');
                navigate('/gallery');
            }
        } catch (err) {
            toast.error(errorMessage(err, 'Authentication failed'));
        } finally {
            setLoading(false);
        }
    };

    const inputClass = 'w-full p-4 bg-slate-50 border border-slate-200 rounded-xl outline-none focus:border-indigo-500';

    return (
        <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
            <div className="w-full max-w-md bg-white p-10 rounded-3xl shadow-xl border border-slate-100">
                <Link to="/" className="flex items-center gap-2 text-indigo-600 font-bold mb-6">
                    <Camera size={20} /> Drishyamitra
                </Link>
                <h2 className="text-3xl font-black text-slate-900 mb-8">{isLogin ? 'Sign In' : 'Join Drishyamitra'}</h2>
                <form onSubmit={handleSubmit} className="space-y-4">
                    <input className={inputClass} placeholder={isLogin ? 'Username or email' : 'Username'} value={form.username} onChange={update('username')} autoComplete="username" required />
                    {!isLogin && <input className={inputClass} type="email" placeholder="Email" value={form.email} onChange={update('email')} autoComplete="email" required />}
                    <input
                        className={inputClass}
                        type="password"
                        placeholder={isLogin ? 'Password' : 'Password (min 6 characters)'}
                        value={form.password}
                        onChange={update('password')}
                        autoComplete={isLogin ? 'current-password' : 'new-password'}
                        minLength={isLogin ? undefined : 6}
                        required
                    />
                    <button disabled={loading} className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white p-4 rounded-xl font-bold shadow-lg flex items-center justify-center gap-2">
                        {loading && <Loader2 size={18} className="animate-spin" />}
                        {isLogin ? 'Sign In' : 'Create Account'}
                    </button>
                </form>
                <p className="text-sm text-slate-500 mt-6 text-center">
                    {isLogin ? "Don't have an account? " : 'Already have an account? '}
                    <Link to={isLogin ? '/register' : '/login'} className="text-indigo-600 font-semibold">
                        {isLogin ? 'Create one' : 'Sign in'}
                    </Link>
                </p>
            </div>
        </div>
    );
};

export default Auth;
