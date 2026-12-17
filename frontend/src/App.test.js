import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AppProvider } from './Context/AppContext';
import { AppRoutes } from './App';

jest.mock('axios', () => {
    const instance = {
        get: jest.fn(() => Promise.resolve({ data: [] })),
        post: jest.fn(),
        interceptors: { request: { use: jest.fn() }, response: { use: jest.fn() } },
    };
    return { __esModule: true, default: { create: () => instance, post: jest.fn() } };
});

const renderAt = (path) =>
    render(
        <AppProvider>
            <MemoryRouter initialEntries={[path]}>
                <AppRoutes />
            </MemoryRouter>
        </AppProvider>
    );

beforeEach(() => localStorage.clear());

test('landing page links to sign up', () => {
    renderAt('/');
    expect(screen.getByText(/Get Started/i)).toBeInTheDocument();
});

test('protected pages redirect to sign in when logged out', () => {
    renderAt('/gallery');
    expect(screen.getByRole('heading', { name: /Sign In/i })).toBeInTheDocument();
});

test('register page renders the email field', () => {
    renderAt('/register');
    expect(screen.getByPlaceholderText('Email')).toBeInTheDocument();
});
