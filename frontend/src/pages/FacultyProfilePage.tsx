import React, { useState, useEffect } from 'react';
import { api, type FacultyProfile, type FacultyProfileUpdate } from '../api/client';
import {
  UserCheck,
  BookOpen,
  Building,
  Mail,
  ArrowRight,
  Edit3,
  CheckCircle2,
  ShieldCheck,
  Layers,
} from 'lucide-react';

interface FacultyProfilePageProps {
  onContinue: (courseId?: number) => void;
  onNavigateCourseCreate?: () => void;
}

export const FacultyProfilePage: React.FC<FacultyProfilePageProps> = ({ onContinue }) => {
  const [profile, setProfile] = useState<FacultyProfile | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [isEditing, setIsEditing] = useState<boolean>(false);
  const [editForm, setEditForm] = useState<FacultyProfileUpdate>({
    full_name: '',
    department: '',
    semester: 'Semester V',
  });
  const [saveSuccess, setSaveSuccess] = useState<boolean>(false);

  useEffect(() => {
    fetchProfile();
  }, []);

  const fetchProfile = async () => {
    try {
      setLoading(true);
      const res = await api.get('/faculty/profile');
      setProfile(res.data);
      setEditForm({
        full_name: res.data.full_name,
        department: res.data.department || '',
        semester: res.data.semester || 'Semester V',
      });
      setError(null);
    } catch (err: any) {
      console.error('Error fetching faculty profile:', err);
      setError(err.response?.data?.detail || 'Failed to load faculty profile');
    } finally {
      setLoading(false);
    }
  };

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.put('/faculty/profile', editForm);
      setProfile(res.data);
      setIsEditing(false);
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (err: any) {
      console.error('Failed to update profile:', err);
      alert(err.response?.data?.detail || 'Failed to save profile changes');
    }
  };

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-7 h-7 border-2 border-blue-700 border-t-transparent rounded-full animate-spin" />
          <p className="text-slate-600 font-medium text-xs">Loading faculty profile...</p>
        </div>
      </div>
    );
  }

  if (error || !profile) {
    return (
      <div className="max-w-3xl mx-auto py-10 px-4">
        <div className="bg-rose-50 border border-rose-200 text-rose-800 p-6 rounded-lg flex flex-col items-center text-center">
          <p className="font-semibold text-sm mb-1">Error Loading Profile</p>
          <p className="text-xs text-rose-600 mb-4">{error || 'Faculty profile not found.'}</p>
          <button
            type="button"
            onClick={fetchProfile}
            className="px-4 py-2 bg-rose-600 text-white rounded-md text-xs font-medium hover:bg-rose-700 cursor-pointer"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto py-6 sm:py-8 px-4 sm:px-6 space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <div className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-700 mb-1">
            <ShieldCheck className="w-3.5 h-3.5" strokeWidth={1.75} />
            <span>Verified Faculty Account</span>
          </div>
          <h1 className="text-xl font-semibold text-slate-900 tracking-tight">
            Faculty Profile &amp; Assigned Subjects
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Manage your institutional profile, active teaching semester, and course assignments.
          </p>
        </div>
        <button
          type="button"
          onClick={() => onContinue()}
          className="inline-flex items-center justify-center gap-2 px-4 py-2 bg-blue-700 hover:bg-blue-800 text-white rounded-md text-xs font-medium transition-colors cursor-pointer shrink-0"
        >
          <span>Continue to Dashboard</span>
          <ArrowRight className="w-3.5 h-3.5" strokeWidth={1.75} />
        </button>
      </div>

      {saveSuccess && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-md flex items-center gap-2 text-xs font-medium">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" strokeWidth={1.75} />
          <span>Faculty profile updated successfully.</span>
        </div>
      )}

      {/* Profile Details Card */}
      <div className="bg-white border border-slate-200 rounded-lg p-5 sm:p-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-5 border-b border-slate-200 gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-11 h-11 rounded-lg bg-slate-900 text-white flex items-center justify-center text-base font-semibold shrink-0">
              {profile.full_name?.charAt(0) || 'F'}
            </div>
            <div>
              <h2 className="text-base font-semibold text-slate-900">{profile.full_name}</h2>
              <span className="inline-block text-[11px] font-medium text-slate-600 bg-slate-100 border border-slate-200 px-2 py-0.5 rounded mt-0.5 capitalize">
                {profile.role || 'Faculty'}
              </span>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setIsEditing(!isEditing)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 border border-slate-300 hover:bg-slate-50 text-slate-700 rounded-md text-xs font-medium transition-colors cursor-pointer self-start sm:self-auto"
          >
            <Edit3 className="w-3.5 h-3.5" strokeWidth={1.75} />
            <span>{isEditing ? 'Cancel Edit' : 'Edit Profile'}</span>
          </button>
        </div>

        {isEditing ? (
          <form onSubmit={handleUpdate} className="space-y-4 max-w-lg">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Faculty Name</label>
              <input
                type="text"
                required
                value={editForm.full_name}
                onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })}
                className="w-full px-3 py-2 rounded-md border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600 text-sm text-slate-900"
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Department</label>
                <input
                  type="text"
                  required
                  value={editForm.department}
                  onChange={(e) => setEditForm({ ...editForm, department: e.target.value })}
                  className="w-full px-3 py-2 rounded-md border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600 text-sm text-slate-900"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Semester</label>
                <input
                  type="text"
                  required
                  value={editForm.semester || 'Semester V'}
                  onChange={(e) => setEditForm({ ...editForm, semester: e.target.value })}
                  className="w-full px-3 py-2 rounded-md border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600 text-sm text-slate-900"
                />
              </div>
            </div>
            <div className="flex gap-2.5 pt-1">
              <button
                type="submit"
                className="px-4 py-2 bg-blue-700 hover:bg-blue-800 text-white rounded-md text-xs font-medium transition-colors cursor-pointer"
              >
                Save Changes
              </button>
              <button
                type="button"
                onClick={() => setIsEditing(false)}
                className="px-4 py-2 bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 rounded-md text-xs font-medium transition-colors cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </form>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            <div className="space-y-1">
              <span className="text-[11px] font-medium text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
                <Building className="w-3.5 h-3.5" strokeWidth={1.75} /> Department
              </span>
              <p className="text-sm font-medium text-slate-900">
                {profile.department || 'Not Assigned'}
              </p>
            </div>
            <div className="space-y-1">
              <span className="text-[11px] font-medium text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5" strokeWidth={1.75} /> Active Semester
              </span>
              <p className="text-sm font-medium text-slate-900">
                {profile.semester || 'Semester V'}
              </p>
            </div>
            <div className="space-y-1">
              <span className="text-[11px] font-medium text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
                <Mail className="w-3.5 h-3.5" strokeWidth={1.75} /> Faculty Email
              </span>
              <p className="text-sm font-medium text-slate-900 truncate">{profile.email}</p>
            </div>
            <div className="space-y-1">
              <span className="text-[11px] font-medium text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
                <UserCheck className="w-3.5 h-3.5" strokeWidth={1.75} /> Faculty ID
              </span>
              <p className="text-sm font-mono font-medium text-slate-900">
                {profile.faculty_id || `FAC-${profile.id.toString().padStart(4, '0')}`}
              </p>
            </div>
          </div>
        )}

        {/* Assigned Subjects Section */}
        <div className="pt-5 border-t border-slate-200">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold text-slate-700 uppercase tracking-wider flex items-center gap-2">
              <BookOpen className="w-3.5 h-3.5 text-slate-500" strokeWidth={1.75} />
              <span>Assigned Subjects ({profile.courses_assigned?.length || 0})</span>
            </h3>
          </div>

          {profile.courses_assigned && profile.courses_assigned.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {profile.courses_assigned.map((course) => (
                <div
                  key={course.id}
                  onClick={() => onContinue(course.id)}
                  className="p-4 rounded-lg border border-slate-200 hover:border-blue-400 bg-slate-50 hover:bg-white transition-colors cursor-pointer group flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono font-semibold text-blue-700 bg-blue-50 px-1.5 py-0.5 rounded border border-blue-200">
                        {course.code}
                      </span>
                      <span className="text-[11px] text-slate-500 font-medium">
                        {course.semester}
                      </span>
                    </div>
                    <h4 className="text-sm font-semibold text-slate-900 mt-1.5 truncate">
                      {course.name}
                    </h4>
                    <p className="text-xs text-slate-500 mt-0.5 truncate">
                      {profile.department} • AY {course.academic_year || '2026-27'}
                    </p>
                  </div>
                  <ArrowRight
                    className="w-4 h-4 text-slate-400 group-hover:text-blue-700 shrink-0"
                    strokeWidth={1.75}
                  />
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8 px-4 bg-slate-50 rounded-lg border border-dashed border-slate-300">
              <p className="text-sm text-slate-600 mb-1">No subjects assigned yet.</p>
              <p className="text-xs text-slate-400">
                Create or configure subjects in the Academic Dashboard.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
