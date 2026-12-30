import React, { useState } from 'react';
import {
  ArrowRight,
  Cpu,
  Layers,
  FileDown,
  RefreshCw,
  CheckCircle2,
  Play,
} from 'lucide-react';
import { api, type User } from '../api/client';

interface LandingPageProps {
  onGetStarted: () => void;
  onExploreDemo: () => void;
  onQuickLogin?: (token: string, user: User) => void;
  onNavigateLogin?: () => void;
  onNavigateRegister?: () => void;
}

const SAMPLES = [
  {
    course: 'CS301 • Data Structures',
    question: 'Demonstrate LL and LR rotations on an AVL Tree and compute search complexity.',
    bloom: 'L4 Analyze',
    co: 'CO3',
    marks: '10M',
  },
  {
    course: 'CS401 • DBMS',
    question: 'Compare Tuple and Domain Relational Calculus with query transformations.',
    bloom: 'L5 Evaluate',
    co: 'CO2',
    marks: '10M',
  },
  {
    course: 'CS301 • Data Structures',
    question: 'Formulate an in-place array reversal algorithm with circular linked lists.',
    bloom: 'L3 Apply',
    co: 'CO1',
    marks: '5M',
  },
];

export const LandingPage: React.FC<LandingPageProps> = ({
  onGetStarted,
  onExploreDemo,
  onQuickLogin,
  onNavigateLogin,
  onNavigateRegister,
}) => {
  const [isDemoLoading, setIsDemoLoading] = useState(false);
  const [qIndex, setQIndex] = useState(0);

  const handleInstantDemo = async () => {
    setIsDemoLoading(true);
    try {
      const res = await api.post('/auth/login', {
        email: 'faculty@academic.edu',
        password: 'FacultyPassword123!',
      });
      localStorage.setItem('academic_auth_token', res.data.access_token);
      if (onQuickLogin) {
        onQuickLogin(res.data.access_token, res.data.user);
      } else {
        onExploreDemo();
      }
    } catch (e) {
      onExploreDemo();
    } finally {
      setIsDemoLoading(false);
    }
  };

  const current = SAMPLES[qIndex];

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 sm:py-14 space-y-10">
      {/* Institutional Hero */}
      <section className="bg-white border border-slate-200 rounded-xl p-6 sm:p-10 shadow-xs">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-5">
            <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-md bg-slate-100 border border-slate-200 text-xs font-medium text-slate-700">
              <span>University Examination &amp; Assessment System</span>
            </div>

            <h1 className="text-2xl sm:text-3xl font-semibold text-slate-900 tracking-tight leading-snug">
              Structured Examination Paper Synthesis Grounded in Course Syllabi
            </h1>

            <p className="text-sm text-slate-600 leading-relaxed max-w-xl">
              Formulate, validate, and export university examination papers mapped to Course
              Outcomes (CO1–CO5) and Bloom&apos;s Taxonomy levels using your institution&apos;s
              reference textbooks and syllabus documents.
            </p>

            <div className="flex flex-wrap items-center gap-2.5 pt-1">
              <button
                type="button"
                onClick={onGetStarted}
                className="px-4 py-2.5 rounded-md bg-blue-700 hover:bg-blue-800 text-white font-medium text-xs sm:text-sm inline-flex items-center gap-2 transition-colors cursor-pointer"
              >
                <span>Open Workspace</span>
                <ArrowRight className="w-4 h-4" strokeWidth={1.75} />
              </button>

              {onNavigateLogin && (
                <button
                  type="button"
                  onClick={onNavigateLogin}
                  className="px-4 py-2.5 rounded-md bg-white hover:bg-slate-50 text-slate-700 font-medium text-xs sm:text-sm border border-slate-300 transition-colors cursor-pointer"
                >
                  Faculty Sign In
                </button>
              )}

              {onNavigateRegister && (
                <button
                  type="button"
                  onClick={onNavigateRegister}
                  className="px-4 py-2.5 rounded-md bg-white hover:bg-slate-50 text-slate-700 font-medium text-xs sm:text-sm border border-slate-300 transition-colors cursor-pointer"
                >
                  Register Account
                </button>
              )}

              <button
                type="button"
                onClick={handleInstantDemo}
                disabled={isDemoLoading}
                className="px-4 py-2.5 rounded-md bg-slate-900 hover:bg-slate-800 text-white font-medium text-xs sm:text-sm inline-flex items-center gap-1.5 transition-colors disabled:opacity-50 cursor-pointer"
              >
                <Play className="w-3.5 h-3.5" strokeWidth={1.75} />
                <span>{isDemoLoading ? 'Signing in...' : 'Demo Session'}</span>
              </button>
            </div>
          </div>

          {/* Sample Examination Item Preview */}
          <div className="lg:col-span-5">
            <div className="bg-slate-50 border border-slate-200 rounded-lg p-5 space-y-4">
              <div className="flex items-center justify-between text-xs border-b border-slate-200 pb-2.5">
                <span className="font-mono text-slate-700 text-xs font-medium">
                  {current.course}
                </span>
                <button
                  type="button"
                  onClick={() => setQIndex((qIndex + 1) % SAMPLES.length)}
                  className="text-xs font-medium text-slate-600 hover:text-slate-900 inline-flex items-center gap-1 px-2 py-1 rounded border border-slate-200 bg-white hover:bg-slate-50 transition-colors cursor-pointer"
                >
                  <RefreshCw className="w-3 h-3" strokeWidth={1.75} />
                  <span>Next</span>
                </button>
              </div>

              <p className="text-sm font-medium text-slate-900 leading-relaxed">
                {current.question}
              </p>

              <div className="flex flex-wrap items-center gap-2 pt-1 text-xs">
                <span className="bg-white text-slate-700 border border-slate-200 px-2 py-0.5 rounded font-medium">
                  {current.bloom}
                </span>
                <span className="bg-blue-50 text-blue-700 border border-blue-200 px-2 py-0.5 rounded font-medium">
                  {current.co}
                </span>
                <span className="bg-white text-slate-700 border border-slate-200 px-2 py-0.5 rounded font-medium">
                  {current.marks}
                </span>
                <span className="ml-auto inline-flex items-center gap-1 text-emerald-700 text-xs font-medium">
                  <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.75} />
                  <span>Verified</span>
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Core Platform Capabilities */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white border border-slate-200 rounded-lg p-5 space-y-2">
          <div className="w-9 h-9 rounded-md bg-slate-100 text-slate-700 flex items-center justify-center border border-slate-200">
            <Cpu className="w-4 h-4" strokeWidth={1.75} />
          </div>
          <h3 className="text-sm font-semibold text-slate-900">Multi-Stage Synthesis Pipeline</h3>
          <p className="text-xs text-slate-600 leading-relaxed">
            Requirement analysis, syllabus chunk retrieval, question formulation, validation, and
            automated revision in a single auditable workflow.
          </p>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-5 space-y-2">
          <div className="w-9 h-9 rounded-md bg-slate-100 text-slate-700 flex items-center justify-center border border-slate-200">
            <Layers className="w-4 h-4" strokeWidth={1.75} />
          </div>
          <h3 className="text-sm font-semibold text-slate-900">Bloom &amp; CO Alignment</h3>
          <p className="text-xs text-slate-600 leading-relaxed">
            Enforces L1–L6 cognitive distribution, Course Outcome mapping, marks parity, and
            semantic duplicate detection across sections.
          </p>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-5 space-y-2">
          <div className="w-9 h-9 rounded-md bg-slate-100 text-slate-700 flex items-center justify-center border border-slate-200">
            <FileDown className="w-4 h-4" strokeWidth={1.75} />
          </div>
          <h3 className="text-sm font-semibold text-slate-900">Institutional PDF Export</h3>
          <p className="text-xs text-slate-600 leading-relaxed">
            Produces print-ready university examination papers with department headers, section
            instructions, marks, CO, and Bloom columns.
          </p>
        </div>
      </section>
    </div>
  );
};
