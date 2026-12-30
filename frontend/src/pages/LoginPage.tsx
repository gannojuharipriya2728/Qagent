import React, { useState } from 'react';
import { LogIn, ArrowLeft, Eye, EyeOff, UserCheck, Shield } from 'lucide-react';
import { api } from '../api/client';

interface LoginPageProps {
  onLoginSuccess: (token: string, user: any) => void;
  onNavigateRegister: () => void;
  onNavigateBack?: () => void;
}

export const LoginPage: React.FC<LoginPageProps> = ({
  onLoginSuccess,
  onNavigateRegister,
  onNavigateBack,
}) => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setErrorMsg('');

    try {
      const res = await api.post('/auth/login', { email, password });
      localStorage.setItem('academic_auth_token', res.data.access_token);
      onLoginSuccess(res.data.access_token, res.data.user);
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Authentication failed. Please check credentials.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleQuickLogin = async (role: 'faculty' | 'admin') => {
    const creds =
      role === 'faculty'
        ? { email: 'faculty@academic.edu', password: 'FacultyPassword123!' }
        : { email: 'admin@academic.edu', password: 'AdminPassword123!' };

    setEmail(creds.email);
    setPassword(creds.password);
    setIsLoading(true);
    setErrorMsg('');

    try {
      const res = await api.post('/auth/login', creds);
      localStorage.setItem('academic_auth_token', res.data.access_token);
      onLoginSuccess(res.data.access_token, res.data.user);
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Authentication failed. Please check credentials.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4 py-10">
      <div className="max-w-md w-full bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-xs">
        {onNavigateBack && (
          <button
            type="button"
            onClick={onNavigateBack}
            className="mb-5 inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-slate-900 bg-slate-100 hover:bg-slate-200 px-2.5 py-1.5 rounded-md transition-colors cursor-pointer"
          >
            <ArrowLeft className="w-3.5 h-3.5" strokeWidth={1.75} />
            <span>Back</span>
          </button>
        )}

        <div className="space-y-1.5 mb-6">
          <div className="w-9 h-9 rounded-lg bg-slate-100 text-slate-700 border border-slate-200 flex items-center justify-center mb-3">
            <LogIn className="w-4 h-4" strokeWidth={1.75} />
          </div>
          <h2 className="text-xl font-semibold text-slate-900 tracking-tight">Faculty Sign In</h2>
          <p className="text-xs text-slate-500">
            Sign in to access course syllabi and examination paper synthesis.
          </p>
        </div>

        {/* Demo Quick Logins */}
        <div className="mb-6 p-3.5 bg-slate-50 border border-slate-200 rounded-lg space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-700">Demo Accounts</span>
            <span className="text-[11px] text-slate-500">Pre-configured</span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              disabled={isLoading}
              onClick={() => handleQuickLogin('faculty')}
              className="px-3 py-2 text-xs font-medium bg-white hover:bg-slate-100 text-slate-800 border border-slate-300 rounded-md transition-colors disabled:opacity-50 inline-flex items-center justify-center gap-1.5 cursor-pointer"
            >
              <UserCheck className="w-3.5 h-3.5 text-blue-700" strokeWidth={1.75} />
              <span>Faculty Demo</span>
            </button>
            <button
              type="button"
              disabled={isLoading}
              onClick={() => handleQuickLogin('admin')}
              className="px-3 py-2 text-xs font-medium bg-white hover:bg-slate-100 text-slate-800 border border-slate-300 rounded-md transition-colors disabled:opacity-50 inline-flex items-center justify-center gap-1.5 cursor-pointer"
            >
              <Shield className="w-3.5 h-3.5 text-slate-700" strokeWidth={1.75} />
              <span>Admin Demo</span>
            </button>
          </div>
        </div>

        {errorMsg && (
          <div className="mb-4 p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-md font-medium">
            {errorMsg}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="block text-xs font-medium text-slate-700">Email Address</label>
              <button
                type="button"
                onClick={() => setEmail('faculty@academic.edu')}
                className="text-[11px] text-blue-700 hover:text-blue-800 font-medium hover:underline cursor-pointer"
              >
                Use sample email
              </button>
            </div>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="faculty@academic.edu"
              className="w-full px-3 py-2 bg-white border border-slate-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-blue-600 text-slate-900"
            />
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="block text-xs font-medium text-slate-700">Password</label>
              <button
                type="button"
                onClick={() =>
                  alert(
                    'For password resets or university faculty credentials recovery, please contact your Academic Administrator or use the sample instant login.'
                  )
                }
                className="text-[11px] text-slate-500 hover:text-slate-800 font-medium hover:underline cursor-pointer"
              >
                Forgot password?
              </button>
            </div>
            <div className="relative">
              <input
                type={showPassword ? 'text' : 'password'}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full px-3 py-2 pr-10 bg-white border border-slate-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-600 focus:border-blue-600 text-slate-900"
              />
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                className="absolute inset-y-0 right-0 px-3 flex items-center text-slate-400 hover:text-slate-600 cursor-pointer"
              >
                {showPassword ? (
                  <EyeOff className="w-4 h-4" strokeWidth={1.75} />
                ) : (
                  <Eye className="w-4 h-4" strokeWidth={1.75} />
                )}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="w-full py-2.5 px-4 bg-blue-700 hover:bg-blue-800 text-white font-medium text-sm rounded-md transition-colors disabled:opacity-50 cursor-pointer"
          >
            {isLoading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <div className="mt-5 pt-4 border-t border-slate-100 text-center text-xs text-slate-500">
          New faculty evaluator?{' '}
          <button
            type="button"
            onClick={onNavigateRegister}
            className="font-medium text-blue-700 hover:text-blue-800 hover:underline cursor-pointer"
          >
            Register Account
          </button>
        </div>
      </div>
    </div>
  );
};
