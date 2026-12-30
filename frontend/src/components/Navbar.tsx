import React, { useState } from 'react';
import {
  LayoutDashboard,
  UserCheck,
  Upload,
  FilePlus2,
  Files,
  Shield,
  LogOut,
  GraduationCap,
  LogIn,
  Menu,
  X,
  ChevronRight,
} from 'lucide-react';
import { api, type User } from '../api/client';

interface NavbarProps {
  currentPage: string;
  onNavigate: (page: string, params?: any) => void;
  currentUser: User | null;
  onLogout: () => void;
  onQuickLogin?: (token: string, user: User) => void;
}

export const getNavItems = (role?: string) => {
  const items = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'profile', label: 'Faculty Profile', icon: UserCheck },
    { id: 'resources', label: 'Syllabus & Sources', icon: Upload },
    { id: 'generate', label: 'Generate Paper', icon: FilePlus2 },
    { id: 'papers', label: 'Generated Papers', icon: Files },
  ];

  if (role === 'admin') {
    items.push({ id: 'admin', label: 'Administration', icon: Shield });
  }
  return items;
};

const PAGE_TITLES: Record<string, string> = {
  dashboard: 'Academic Dashboard',
  profile: 'Faculty Profile & Courses',
  resources: 'Syllabus & Reference Sources',
  analysis: 'Curriculum & CO Analysis',
  generate: 'Examination Paper Builder',
  papers: 'Generated Examination Papers',
  paper_view: 'Examination Paper Studio',
  admin: 'System Administration',
};

export const Navbar: React.FC<NavbarProps> = ({
  currentPage,
  onNavigate,
  currentUser,
  onLogout,
  onQuickLogin,
}) => {
  const [isLoggingIn, setIsLoggingIn] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  const handleInstantDemoLogin = async () => {
    setIsLoggingIn(true);
    try {
      const res = await api.post('/auth/login', {
        email: 'faculty@academic.edu',
        password: 'FacultyPassword123!',
      });
      localStorage.setItem('academic_auth_token', res.data.access_token);
      if (onQuickLogin) {
        onQuickLogin(res.data.access_token, res.data.user);
      } else {
        onNavigate('dashboard');
      }
    } catch (e) {
      console.error('Instant login failed:', e);
      onNavigate('login');
    } finally {
      setIsLoggingIn(false);
    }
  };

  const navItems = getNavItems(currentUser?.role);

  const handleMobileNav = (page: string) => {
    onNavigate(page);
    setIsMobileMenuOpen(false);
  };

  // Authenticated top utility bar (paired with left sidebar in App.tsx)
  if (currentUser) {
    const pageTitle = PAGE_TITLES[currentPage] || 'QAgent';
    return (
      <header className="bg-white border-b border-slate-200 sticky top-0 z-40 no-print">
        <div className="px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
              className="lg:hidden p-1.5 rounded-md border border-slate-200 text-slate-600 hover:text-slate-900 hover:bg-slate-50 cursor-pointer"
              aria-label="Toggle navigation menu"
            >
              {isMobileMenuOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
            </button>

            <div
              onClick={() => onNavigate('dashboard')}
              className="lg:hidden flex items-center gap-2 cursor-pointer"
            >
              <div className="w-7 h-7 rounded-md bg-slate-900 text-white flex items-center justify-center">
                <GraduationCap className="w-4 h-4" strokeWidth={1.75} />
              </div>
              <span className="font-semibold text-sm text-slate-900 tracking-tight">QAgent</span>
            </div>

            <div className="hidden lg:flex items-center gap-2 text-sm min-w-0">
              <span className="text-slate-400 font-medium">QAgent</span>
              <span className="text-slate-300">/</span>
              <h1 className="font-semibold text-slate-900 truncate">{pageTitle}</h1>
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <div className="hidden sm:flex items-center gap-2 text-xs text-slate-600">
              <span className="font-medium text-slate-900">{currentUser.full_name}</span>
              <span className="text-slate-300">•</span>
              <span className="capitalize text-slate-500">{currentUser.role}</span>
              <span className="hidden md:inline text-slate-300">•</span>
              <span className="hidden md:inline text-slate-500 truncate max-w-[180px]">
                {currentUser.department}
              </span>
            </div>
            <button
              type="button"
              onClick={onLogout}
              title="Sign Out"
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border border-slate-200 bg-white hover:bg-slate-50 text-xs font-medium text-slate-700 hover:text-slate-900 transition-colors cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5 text-slate-500" strokeWidth={1.75} />
              <span className="hidden sm:inline">Sign Out</span>
            </button>
          </div>
        </div>

        {/* Mobile Drawer Navigation */}
        {isMobileMenuOpen && (
          <div className="lg:hidden bg-slate-900 border-b border-slate-800 px-3 py-3 space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = currentPage === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleMobileNav(item.id)}
                  className={`w-full px-3 py-2 rounded-md text-xs font-medium transition-colors flex items-center justify-between cursor-pointer ${
                    isActive
                      ? 'bg-blue-600 text-white'
                      : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <Icon className="w-4 h-4" strokeWidth={1.75} />
                    <span>{item.label}</span>
                  </div>
                  <ChevronRight className="w-3.5 h-3.5 opacity-60" />
                </button>
              );
            })}
          </div>
        )}
      </header>
    );
  }

  // Unauthenticated public header (Landing / Login / Register)
  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-40 no-print">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
        <div
          className="flex items-center gap-2.5 cursor-pointer select-none"
          onClick={() => onNavigate('landing')}
        >
          <div className="w-8 h-8 rounded-md bg-slate-900 text-white flex items-center justify-center">
            <GraduationCap className="w-4 h-4" strokeWidth={1.75} />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="font-semibold text-sm tracking-tight text-slate-900">QAgent</span>
            <span className="text-[11px] text-slate-500 hidden sm:inline">
              Academic Examination Platform
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleInstantDemoLogin}
            disabled={isLoggingIn}
            className="px-3 py-1.5 text-xs font-medium text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-200 rounded-md transition-colors disabled:opacity-50 cursor-pointer"
          >
            {isLoggingIn ? 'Signing in...' : 'Demo Access'}
          </button>

          <button
            type="button"
            onClick={() => onNavigate('login')}
            className="px-3 py-1.5 text-xs font-medium text-slate-700 hover:text-slate-900 hover:bg-slate-50 rounded-md transition-colors border border-slate-200 inline-flex items-center gap-1.5 cursor-pointer"
          >
            <LogIn className="w-3.5 h-3.5" strokeWidth={1.75} />
            <span>Sign In</span>
          </button>

          <button
            type="button"
            onClick={() => onNavigate('register')}
            className="px-3 py-1.5 text-xs font-medium text-white bg-blue-700 hover:bg-blue-800 rounded-md transition-colors cursor-pointer"
          >
            Register
          </button>
        </div>
      </div>
    </header>
  );
};
