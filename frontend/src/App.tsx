import React, { useState, useEffect } from 'react';
import { GraduationCap, LogOut } from 'lucide-react';
import { api, AUTH_TOKEN_KEY, type User } from './api/client';
import { Navbar, getNavItems } from './components/Navbar';
import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { FacultyProfilePage } from './pages/FacultyProfilePage';
import { AcademicAnalysisPage } from './pages/AcademicAnalysisPage';
import { DashboardPage } from './pages/DashboardPage';
import { ResourceManagementPage } from './pages/ResourceManagementPage';
import { GeneratePaperWizard } from './pages/GeneratePaperWizard';
import { PaperViewPage } from './pages/PaperViewPage';
import { PapersArchivePage } from './pages/PapersArchivePage';
import { AdminPage } from './pages/AdminPage';

export const App: React.FC = () => {
  const [currentPage, setCurrentPage] = useState<string>('landing');
  const [pageParams, setPageParams] = useState<any>({});
  const [currentUser, setCurrentUser] = useState<User | null>(null);

  useEffect(() => {
    checkCurrentUser();
  }, []);

  useEffect(() => {
    const handleSessionExpired = () => {
      setCurrentUser(null);
      setCurrentPage('login');
      setPageParams({});
    };
    window.addEventListener('qagent:session-expired', handleSessionExpired);
    return () => window.removeEventListener('qagent:session-expired', handleSessionExpired);
  }, []);

  const checkCurrentUser = async () => {
    const token = localStorage.getItem(AUTH_TOKEN_KEY);
    if (!token) return;
    try {
      const res = await api.get('/auth/me');
      setCurrentUser(res.data);
      if (currentPage === 'landing' || currentPage === 'login' || currentPage === 'register') {
        setCurrentPage('profile');
      }
    } catch (e) {
      localStorage.removeItem(AUTH_TOKEN_KEY);
      setCurrentUser(null);
    }
  };

  const handleNavigate = (page: string, params: any = {}) => {
    setCurrentPage(page);
    setPageParams(params);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleLoginSuccess = (_token: string, user: User) => {
    setCurrentUser(user);
    handleNavigate('profile');
  };

  const handleLogout = () => {
    localStorage.removeItem(AUTH_TOKEN_KEY);
    setCurrentUser(null);
    handleNavigate('landing');
  };

  const navItems = getNavItems(currentUser?.role);

  const renderPageContent = () => (
    <>
      {currentPage === 'landing' && (
        <LandingPage
          onGetStarted={() => handleNavigate(currentUser ? 'profile' : 'login')}
          onExploreDemo={() => handleNavigate(currentUser ? 'profile' : 'login')}
          onQuickLogin={handleLoginSuccess}
          onNavigateLogin={() => handleNavigate('login')}
          onNavigateRegister={() => handleNavigate('register')}
        />
      )}

      {currentPage === 'login' && (
        <LoginPage
          onLoginSuccess={handleLoginSuccess}
          onNavigateRegister={() => handleNavigate('register')}
          onNavigateBack={() => handleNavigate('landing')}
        />
      )}

      {currentPage === 'register' && (
        <RegisterPage
          onRegisterSuccess={handleLoginSuccess}
          onNavigateLogin={() => handleNavigate('login')}
          onNavigateBack={() => handleNavigate('landing')}
        />
      )}

      {currentPage === 'profile' && (
        <FacultyProfilePage
          onContinue={(courseId) => {
            if (courseId) {
              handleNavigate('dashboard', { prefillCourseId: courseId });
            } else {
              handleNavigate('dashboard');
            }
          }}
        />
      )}

      {currentPage === 'dashboard' && <DashboardPage onNavigate={handleNavigate} />}

      {currentPage === 'analysis' && (
        <AcademicAnalysisPage
          courseId={pageParams.courseId || 1}
          onNavigateExam={() => handleNavigate('generate', { prefillCourseId: pageParams.courseId })}
          onNavigateBack={() => handleNavigate('dashboard')}
        />
      )}

      {currentPage === 'resources' && (
        <ResourceManagementPage
          onNavigateAnalysis={(cId) => handleNavigate('analysis', { courseId: cId })}
        />
      )}

      {currentPage === 'generate' && (
        <GeneratePaperWizard
          prefillCourseId={pageParams.prefillCourseId}
          onGenerationComplete={(paperId) => handleNavigate('paper_view', { paperId })}
        />
      )}

      {currentPage === 'paper_view' && (
        <PaperViewPage
          paperId={pageParams.paperId}
          onNavigateBack={() => handleNavigate('papers')}
        />
      )}

      {currentPage === 'papers' && (
        <PapersArchivePage
          onSelectPaper={(paperId) => handleNavigate('paper_view', { paperId })}
          onNavigateGenerate={() => handleNavigate('generate')}
        />
      )}

      {currentPage === 'admin' && <AdminPage />}
    </>
  );

  // Authenticated University SaaS Shell: Deep Navy Sidebar + Crisp Content Area
  if (currentUser) {
    return (
      <div className="min-h-screen flex bg-slate-50 text-slate-900">
        {/* Desktop Sidebar */}
        <aside className="hidden lg:flex lg:flex-col lg:w-60 lg:shrink-0 bg-slate-900 text-slate-300 border-r border-slate-800 sticky top-0 h-screen no-print">
          <div
            onClick={() => handleNavigate('dashboard')}
            className="h-14 px-4 flex items-center gap-2.5 border-b border-slate-800 cursor-pointer"
          >
            <div className="w-7 h-7 rounded-md bg-blue-700 text-white flex items-center justify-center shrink-0">
              <GraduationCap className="w-4 h-4" strokeWidth={1.75} />
            </div>
            <div className="min-w-0">
              <div className="text-sm font-semibold text-white tracking-tight leading-none">
                QAgent
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5 truncate">
                Examination Suite
              </div>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
            <div className="px-2.5 pb-1.5 text-[11px] font-medium uppercase tracking-wider text-slate-500">
              Academic Workspace
            </div>
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive =
                currentPage === item.id ||
                (item.id === 'papers' && currentPage === 'paper_view') ||
                (item.id === 'dashboard' && currentPage === 'analysis');
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleNavigate(item.id)}
                  className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-md text-[13px] font-medium transition-colors cursor-pointer ${
                    isActive
                      ? 'bg-slate-800 text-white border-l-2 border-blue-500 pl-2'
                      : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/60'
                  }`}
                >
                  <Icon
                    className={`w-4 h-4 shrink-0 ${isActive ? 'text-blue-400' : 'text-slate-400'}`}
                    strokeWidth={1.75}
                  />
                  <span className="truncate">{item.label}</span>
                </button>
              );
            })}
          </div>

          <div className="p-3 border-t border-slate-800 space-y-2.5">
            <div className="flex items-center gap-2.5 px-2 py-1.5">
              <div className="w-7 h-7 rounded-md bg-slate-800 border border-slate-700 text-slate-200 flex items-center justify-center text-xs font-semibold shrink-0">
                {currentUser.full_name.charAt(0)}
              </div>
              <div className="min-w-0 flex-1">
                <div className="text-xs font-medium text-slate-100 truncate">
                  {currentUser.full_name}
                </div>
                <div className="text-[11px] text-slate-400 truncate capitalize">
                  {currentUser.role}
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="w-full flex items-center gap-2 px-2.5 py-1.5 rounded-md text-xs font-medium text-slate-400 hover:text-white hover:bg-slate-800 transition-colors cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" strokeWidth={1.75} />
              <span>Sign Out</span>
            </button>
          </div>
        </aside>

        {/* Right Column: Top Bar + Page Content + Footer */}
        <div className="flex-1 flex flex-col min-w-0">
          <Navbar
            currentPage={currentPage}
            onNavigate={handleNavigate}
            currentUser={currentUser}
            onLogout={handleLogout}
            onQuickLogin={handleLoginSuccess}
          />

          <main className="flex-1 min-w-0">{renderPageContent()}</main>

          <footer className="bg-white border-t border-slate-200 text-slate-500 py-4 text-xs no-print">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-2">
              <span>QAgent Academic Examination Platform</span>
              <span className="text-slate-400">
                Curriculum Grounded • Bloom's Taxonomy • Outcome-Based Assessment
              </span>
            </div>
          </footer>
        </div>
      </div>
    );
  }

  // Public Shell (Landing / Login / Register)
  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      <Navbar
        currentPage={currentPage}
        onNavigate={handleNavigate}
        currentUser={currentUser}
        onLogout={handleLogout}
        onQuickLogin={handleLoginSuccess}
      />

      <main className="flex-1">{renderPageContent()}</main>

      <footer className="bg-white border-t border-slate-200 text-slate-500 py-4 text-xs no-print">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>QAgent Academic Examination Platform</span>
          <span className="text-slate-400">
            Curriculum Grounded • Bloom's Taxonomy • Outcome-Based Assessment
          </span>
        </div>
      </footer>
    </div>
  );
};

export default App;
