import React, { useState, useEffect } from 'react';
import { ShieldCheck, Users, CheckCircle2, XCircle, RefreshCw } from 'lucide-react';
import { api, type User } from '../api/client';

export const AdminPage: React.FC = () => {
  const [stats, setStats] = useState<any>(null);
  const [users, setUsers] = useState<User[]>([]);

  useEffect(() => {
    loadAdminData();
  }, []);

  const loadAdminData = async () => {
    try {
      const [sRes, uRes] = await Promise.all([
        api.get('/admin/stats'),
        api.get('/admin/users'),
      ]);
      setStats(sRes.data);
      setUsers(uRes.data);
    } catch (e) {
      console.error('Failed to load admin data:', e);
    }
  };

  const handleToggleUserStatus = async (userId: number) => {
    try {
      await api.patch(`/admin/users/${userId}/toggle-status`);
      loadAdminData();
    } catch (e) {
      alert('Failed to update user status');
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 sm:py-8 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-slate-100 text-slate-700 rounded-md border border-slate-200 flex items-center justify-center shrink-0">
            <ShieldCheck className="w-4 h-4" strokeWidth={1.75} />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-slate-900 tracking-tight">
              Academic Administration &amp; Audit
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">
              Monitor system health, vector indexing capacity, and faculty access.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={loadAdminData}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-300 rounded-md hover:bg-slate-50 text-slate-700 text-xs font-medium transition-colors cursor-pointer"
          title="Refresh System Audit"
        >
          <RefreshCw className="w-3.5 h-3.5" strokeWidth={1.75} />
          <span className="hidden sm:inline">Refresh</span>
        </button>
      </div>

      {/* System Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <span className="text-xs font-medium text-slate-500">Total Evaluators</span>
          <div className="text-2xl font-semibold text-slate-900 mt-1 tabular-nums">
            {stats?.total_users || users.length}
          </div>
          <span className="text-[11px] text-slate-400 mt-1 block">Role-based access active</span>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <span className="text-xs font-medium text-slate-500">Vector Store Index</span>
          <div className="text-2xl font-semibold text-slate-900 mt-1 tabular-nums">
            {stats?.vector_store_documents ?? 0} Chunks
          </div>
          <span className="text-[11px] text-emerald-700 font-medium mt-1 block">
            Cosine similarity search active
          </span>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <span className="text-xs font-medium text-slate-500">Examination Papers</span>
          <div className="text-2xl font-semibold text-slate-900 mt-1 tabular-nums">
            {stats?.total_papers ?? 0}
          </div>
          <span className="text-[11px] text-slate-400 mt-1 block">
            Syllabus coverage monitored
          </span>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <span className="text-xs font-medium text-slate-500">Document Processing</span>
          <div className="text-2xl font-semibold text-emerald-700 mt-1">
            {stats?.failed_resources === 0 ? 'Healthy' : `${stats?.failed_resources ?? 0} Failed`}
          </div>
          <span className="text-[11px] text-slate-400 mt-1 block">PDF / DOCX extractor</span>
        </div>
      </div>

      {/* Faculty Management Table */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Users className="w-4 h-4 text-slate-600" strokeWidth={1.75} />
            <h2 className="text-sm font-semibold text-slate-900">
              Faculty &amp; Evaluator Access Management
            </h2>
          </div>
          <span className="text-xs font-medium text-slate-600 bg-slate-100 border border-slate-200 px-2.5 py-0.5 rounded">
            {users.length} Registered
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-50 text-slate-600 font-semibold uppercase tracking-wider border-b border-slate-200 text-[11px]">
                <th className="py-3 px-4">Name &amp; Email</th>
                <th className="py-3 px-3">Department</th>
                <th className="py-3 px-3">Role</th>
                <th className="py-3 px-3">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50 transition-colors">
                  <td className="py-3.5 px-4">
                    <div className="font-medium text-slate-900">{u.full_name}</div>
                    <div className="text-[11px] text-slate-500 mt-0.5">{u.email}</div>
                  </td>
                  <td className="py-3.5 px-3 text-slate-700">{u.department}</td>
                  <td className="py-3.5 px-3">
                    <span className="capitalize font-medium text-slate-700 bg-slate-100 border border-slate-200 px-2 py-0.5 rounded">
                      {u.role}
                    </span>
                  </td>
                  <td className="py-3.5 px-3">
                    {u.is_active ? (
                      <span className="inline-flex items-center text-emerald-700 font-medium bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                        <CheckCircle2 className="w-3 h-3 mr-1" strokeWidth={1.75} /> Active
                      </span>
                    ) : (
                      <span className="inline-flex items-center text-rose-700 font-medium bg-rose-50 px-2 py-0.5 rounded border border-rose-200">
                        <XCircle className="w-3 h-3 mr-1" strokeWidth={1.75} /> Inactive
                      </span>
                    )}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <button
                      type="button"
                      onClick={() => handleToggleUserStatus(u.id)}
                      className={`px-3 py-1 text-xs font-medium rounded-md transition-colors cursor-pointer ${
                        u.is_active
                          ? 'bg-white text-rose-700 hover:bg-rose-50 border border-rose-200'
                          : 'bg-white text-emerald-700 hover:bg-emerald-50 border border-emerald-200'
                      }`}
                    >
                      {u.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
