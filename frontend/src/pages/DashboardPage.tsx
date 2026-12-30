import React, { useEffect, useState } from 'react';
import {
  Upload,
  BookOpen,
  FileText,
  Layers,
  ArrowRight,
  Plus,
  FilePlus2,
} from 'lucide-react';
import { api, type Course, type QuestionPaper } from '../api/client';
import { CreateCourseModal } from '../components/CreateCourseModal';

interface DashboardPageProps {
  onNavigate: (page: string, params?: any) => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({ onNavigate }) => {
  const [faculty, setFaculty] = useState<any>(null);
  const [courses, setCourses] = useState<Course[]>([]);
  const [papers, setPapers] = useState<QuestionPaper[]>([]);
  const [stats, setStats] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [showCourseModal, setShowCourseModal] = useState(false);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    setIsLoading(true);
    try {
      const [coursesRes, papersRes, statsRes, facultyRes] = await Promise.all([
        api.get('/courses'),
        api.get('/papers'),
        api.get('/admin/stats').catch(() => ({ data: {} })),
        api.get('/faculty/profile').catch(() => api.get('/auth/me')).catch(() => ({ data: null })),
      ]);
      setCourses(coursesRes.data);
      setPapers(papersRes.data);
      setStats(statsRes.data);
      if (facultyRes && facultyRes.data) {
        setFaculty(facultyRes.data);
      }
    } catch (e) {
      console.error('Failed to load dashboard:', e);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCourseCreated = async () => {
    await loadDashboardData();
  };

  const facultyName = faculty?.full_name || faculty?.name || 'Faculty Member';
  const facultyDept = faculty?.department || 'Department of Computer Science';
  const facultySemester = faculty?.semester || 'Semester VI';

  const resourceCount =
    stats?.total_resources ||
    courses.reduce((acc, c) => acc + (c.units?.length ? 2 : 1), 0);
  const chunkCount = stats?.vector_store_documents || 15;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 sm:py-8 space-y-6">
      {/* Institutional Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div className="space-y-1">
          <h1 className="text-xl font-semibold text-slate-900 tracking-tight">
            {facultyName}
          </h1>
          <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
            <span>{facultyDept}</span>
            <span className="text-slate-300">•</span>
            <span>{facultySemester}</span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setShowCourseModal(true)}
            className="px-3 py-2 bg-white hover:bg-slate-50 text-slate-700 rounded-md text-xs font-medium border border-slate-300 inline-flex items-center gap-1.5 transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5 text-slate-500" strokeWidth={1.75} />
            <span>Add Subject</span>
          </button>

          <button
            type="button"
            onClick={() => onNavigate('resources')}
            className="px-3 py-2 bg-white hover:bg-slate-50 text-slate-700 rounded-md text-xs font-medium border border-slate-300 inline-flex items-center gap-1.5 transition-colors cursor-pointer"
          >
            <Upload className="w-3.5 h-3.5 text-slate-500" strokeWidth={1.75} />
            <span>Upload Syllabus</span>
          </button>

          <button
            type="button"
            onClick={() => onNavigate('generate')}
            className="px-3.5 py-2 bg-blue-700 hover:bg-blue-800 text-white rounded-md text-xs font-medium inline-flex items-center gap-1.5 transition-colors cursor-pointer"
          >
            <FilePlus2 className="w-3.5 h-3.5" strokeWidth={1.75} />
            <span>Generate Paper</span>
          </button>
        </div>
      </div>

      {/* KPI Summary Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-slate-200 rounded-lg p-4 flex items-center justify-between">
          <div>
            <span className="text-xs font-medium text-slate-500">Assigned Subjects</span>
            <div className="text-2xl font-semibold text-slate-900 mt-1 tabular-nums">
              {isLoading ? '—' : courses.length}
            </div>
          </div>
          <div className="w-9 h-9 rounded-md bg-slate-100 border border-slate-200 text-slate-600 flex items-center justify-center">
            <BookOpen className="w-4 h-4" strokeWidth={1.75} />
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4 flex items-center justify-between">
          <div>
            <span className="text-xs font-medium text-slate-500">Syllabi &amp; Sources</span>
            <div className="text-2xl font-semibold text-slate-900 mt-1 tabular-nums">
              {isLoading ? '—' : resourceCount}
            </div>
          </div>
          <div className="w-9 h-9 rounded-md bg-slate-100 border border-slate-200 text-slate-600 flex items-center justify-center">
            <Upload className="w-4 h-4" strokeWidth={1.75} />
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4 flex items-center justify-between">
          <div>
            <span className="text-xs font-medium text-slate-500">Indexed Chunks</span>
            <div className="text-2xl font-semibold text-slate-900 mt-1 tabular-nums">
              {isLoading ? '—' : chunkCount}
            </div>
          </div>
          <div className="w-9 h-9 rounded-md bg-slate-100 border border-slate-200 text-slate-600 flex items-center justify-center">
            <Layers className="w-4 h-4" strokeWidth={1.75} />
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4 flex items-center justify-between">
          <div>
            <span className="text-xs font-medium text-slate-500">Generated Papers</span>
            <div className="text-2xl font-semibold text-slate-900 mt-1 tabular-nums">
              {isLoading ? '—' : papers.length}
            </div>
          </div>
          <div className="w-9 h-9 rounded-md bg-slate-100 border border-slate-200 text-slate-600 flex items-center justify-center">
            <FileText className="w-4 h-4" strokeWidth={1.75} />
          </div>
        </div>
      </div>

      {/* Main Content Grid: Subjects & Recent Papers */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Active Subjects Column */}
        <div className="lg:col-span-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold text-slate-700 uppercase tracking-wider">
              Active Subjects
            </h2>
            <button
              type="button"
              onClick={() => setShowCourseModal(true)}
              className="text-xs font-medium text-blue-700 hover:text-blue-800 inline-flex items-center gap-1 cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" strokeWidth={1.75} />
              <span>New Subject</span>
            </button>
          </div>

          {isLoading ? (
            <div className="space-y-3">
              {[1, 2].map((i) => (
                <div key={i} className="h-24 rounded-lg skeleton-shimmer border border-slate-200" />
              ))}
            </div>
          ) : courses.length === 0 ? (
            <div className="bg-white border border-slate-200 rounded-lg p-6 text-center space-y-2">
              <p className="text-xs text-slate-500">No assigned subjects found.</p>
              <button
                type="button"
                onClick={() => setShowCourseModal(true)}
                className="text-xs font-medium text-blue-700 hover:underline cursor-pointer"
              >
                Add first subject
              </button>
            </div>
          ) : (
            <div className="space-y-2.5">
              {courses.map((c) => (
                <div
                  key={c.id}
                  className="bg-white border border-slate-200 rounded-lg p-4 hover:border-slate-300 transition-colors"
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="text-xs font-mono font-semibold text-blue-700 bg-blue-50 px-1.5 py-0.5 rounded border border-blue-200">
                      {c.code}
                    </span>
                    <span className="text-[11px] text-slate-500">
                      {c.semester || 'VI Semester'}
                    </span>
                  </div>
                  <h3 className="text-sm font-semibold text-slate-900 truncate">{c.name}</h3>
                  <p className="text-xs text-slate-500 mt-0.5 truncate">
                    {c.department ? `${c.department} • ` : ''}AY {c.academic_year || '2026-27'}
                  </p>

                  <div className="flex items-center justify-between mt-3 pt-2.5 border-t border-slate-100 text-xs">
                    <div className="flex items-center gap-2 text-[11px] text-slate-600">
                      <span>{c.units?.length || 0} Units</span>
                      <span className="text-slate-300">•</span>
                      <span>{c.course_outcomes?.length || 0} COs</span>
                    </div>
                    <div className="flex items-center gap-3">
                      <button
                        type="button"
                        onClick={() => onNavigate('resources')}
                        className="font-medium text-slate-600 hover:text-slate-900 cursor-pointer"
                      >
                        Syllabus
                      </button>
                      <button
                        type="button"
                        onClick={() => onNavigate('generate', { prefillCourseId: c.id })}
                        className="font-medium text-blue-700 hover:text-blue-800 inline-flex items-center gap-1 cursor-pointer"
                      >
                        <span>Generate</span>
                        <ArrowRight className="w-3 h-3" strokeWidth={1.75} />
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Generated Papers Column */}
        <div className="lg:col-span-7 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold text-slate-700 uppercase tracking-wider">
              Recent Examination Papers
            </h2>
            <button
              type="button"
              onClick={() => onNavigate('papers')}
              className="text-xs font-medium text-blue-700 hover:text-blue-800 inline-flex items-center gap-1 cursor-pointer"
            >
              <span>View Archive</span>
              <ArrowRight className="w-3.5 h-3.5" strokeWidth={1.75} />
            </button>
          </div>

          {isLoading ? (
            <div className="space-y-2.5">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-16 rounded-lg skeleton-shimmer border border-slate-200" />
              ))}
            </div>
          ) : papers.length === 0 ? (
            <div className="bg-white border border-slate-200 rounded-lg p-8 text-center space-y-3">
              <div className="w-10 h-10 rounded-lg bg-slate-100 border border-slate-200 text-slate-600 flex items-center justify-center mx-auto">
                <FileText className="w-5 h-5" strokeWidth={1.75} />
              </div>
              <div className="space-y-1">
                <h3 className="text-sm font-semibold text-slate-900">
                  No examination papers generated
                </h3>
                <p className="text-xs text-slate-500 max-w-sm mx-auto">
                  Select a subject and run the paper builder to synthesize your first university
                  examination paper.
                </p>
              </div>
              <button
                type="button"
                onClick={() => onNavigate('generate')}
                className="px-4 py-2 bg-blue-700 hover:bg-blue-800 text-white rounded-md text-xs font-medium cursor-pointer"
              >
                Create Examination Paper
              </button>
            </div>
          ) : (
            <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-200 overflow-hidden">
              {papers.slice(0, 6).map((p) => (
                <div
                  key={p.id}
                  onClick={() => onNavigate('paper_view', { paperId: p.id })}
                  className="p-4 hover:bg-slate-50 transition-colors cursor-pointer flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div className="space-y-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono font-semibold text-blue-700 bg-blue-50 px-1.5 py-0.5 rounded border border-blue-200 shrink-0">
                        {p.course_code || 'CS301'}
                      </span>
                      <h4 className="text-sm font-medium text-slate-900 truncate">{p.title}</h4>
                    </div>
                    <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                      <span className="truncate">{p.examination_name}</span>
                      <span className="text-slate-300">•</span>
                      <span className="font-medium text-slate-700">{p.total_marks} Marks</span>
                      <span className="text-slate-300">•</span>
                      <span>{p.questions?.length || 0} Questions</span>
                    </div>
                  </div>

                  <div className="flex items-center gap-3 self-end sm:self-center shrink-0">
                    <div className="text-right">
                      <span className="text-[10px] uppercase font-medium text-slate-400 block">
                        Coverage
                      </span>
                      <span className="text-xs font-semibold text-emerald-700 tabular-nums">
                        {p.syllabus_coverage_score}%
                      </span>
                    </div>
                    <ArrowRight className="w-4 h-4 text-slate-400" strokeWidth={1.75} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Create Subject Modal */}
      <CreateCourseModal
        isOpen={showCourseModal}
        onClose={() => setShowCourseModal(false)}
        onCourseCreated={handleCourseCreated}
        existingCourses={courses}
      />
    </div>
  );
};
