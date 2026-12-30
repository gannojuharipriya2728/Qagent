import React from 'react';
import {
  CheckCircle2,
  CircleDashed,
  RefreshCw,
  Cpu,
  Search,
  FileText,
  ShieldCheck,
  Layers,
  FileSpreadsheet,
  Terminal,
  AlertCircle,
} from 'lucide-react';
import type { AgentStepLog } from '../api/client';

interface AgentWorkflowTrackerProps {
  stepsLog: AgentStepLog[];
  isGenerating: boolean;
  totalDuration?: number;
}

const AGENT_STAGES = [
  { id: 'req', name: 'Requirement Analysis', icon: FileSpreadsheet, agent: 'Stage 1', desc: 'Blueprint Matrix' },
  { id: 'rag', name: 'Knowledge Retrieval', icon: Search, agent: 'Stage 2', desc: 'Vector Context' },
  { id: 'gen', name: 'Question Formulation', icon: FileText, agent: 'Stage 3', desc: 'Syllabus Synthesis' },
  { id: 'val', name: 'Bloom & CO Audit', icon: ShieldCheck, agent: 'Stage 4', desc: 'Taxonomy Check' },
  { id: 'dup', name: 'Duplicate Detection', icon: Layers, agent: 'Stage 4', desc: 'Cosine Similarity' },
  { id: 'final', name: 'Paper Assembly', icon: Cpu, agent: 'Stage 5', desc: 'Final Validation' },
];

export const AgentWorkflowTracker: React.FC<AgentWorkflowTrackerProps> = ({
  stepsLog,
  isGenerating,
  totalDuration,
}) => {
  const hasFailed = stepsLog.some((l) => l.status === 'failed');
  const completedStages = !isGenerating && !hasFailed
    ? AGENT_STAGES.length
    : Math.min(AGENT_STAGES.length, Math.floor(stepsLog.length / 2));
  const progressPct = Math.round((completedStages / AGENT_STAGES.length) * 100);

  return (
    <div className="bg-white border border-slate-200 rounded-lg p-5 sm:p-6 space-y-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-200 pb-4">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-md bg-slate-900 text-white flex items-center justify-center shrink-0">
            <Cpu className="w-4 h-4" strokeWidth={1.75} />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              Examination Paper Synthesis Pipeline
            </h3>
            <p className="text-xs text-slate-500">
              RAG context retrieval, cognitive formulation, and taxonomy verification
            </p>
          </div>
        </div>

        <div className="self-start sm:self-auto">
          {isGenerating ? (
            <span className="inline-flex items-center gap-1.5 bg-blue-50 text-blue-700 border border-blue-200 px-3 py-1 rounded-md text-xs font-medium">
              <RefreshCw className="w-3.5 h-3.5 animate-spin" strokeWidth={1.75} />
              <span>Running</span>
            </span>
          ) : hasFailed ? (
            <span className="inline-flex items-center gap-1.5 bg-rose-50 text-rose-700 border border-rose-200 px-3 py-1 rounded-md text-xs font-medium">
              <AlertCircle className="w-3.5 h-3.5" strokeWidth={1.75} />
              <span>Failed</span>
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 bg-emerald-50 text-emerald-700 border border-emerald-200 px-3 py-1 rounded-md text-xs font-medium">
              <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.75} />
              <span>Completed {totalDuration ? `(${totalDuration}s)` : ''}</span>
            </span>
          )}
        </div>
      </div>

      {/* Restrained Progress Bar */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between text-xs text-slate-500">
          <span>Pipeline Progress</span>
          <span className="font-mono font-medium text-slate-700 tabular-nums">{progressPct}%</span>
        </div>
        <div className="w-full h-1.5 bg-slate-100 rounded-full overflow-hidden">
          <div
            className={`h-full transition-all duration-300 ${
              hasFailed ? 'bg-rose-600' : isGenerating ? 'bg-blue-700' : 'bg-emerald-600'
            }`}
            style={{ width: `${Math.max(progressPct, isGenerating ? 10 : 0)}%` }}
          />
        </div>
      </div>

      {/* Stage Status Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
        {AGENT_STAGES.map((st, i) => {
          const Icon = st.icon;
          const isDone = !isGenerating && !hasFailed ? true : stepsLog.length > i * 2 + 1;
          const isCurrent =
            isGenerating && stepsLog.length <= i * 2 + 1 && stepsLog.length >= i * 2;

          let stateLabel = 'Pending';
          if (isDone) stateLabel = 'Completed';
          else if (isCurrent) stateLabel = 'Running';

          return (
            <div
              key={st.id}
              className={`p-3 rounded-md border transition-colors ${
                isDone
                  ? 'bg-slate-50 border-slate-200 text-slate-900'
                  : isCurrent
                  ? 'bg-blue-50/60 border-blue-300 text-slate-900'
                  : 'bg-white border-slate-200 text-slate-400'
              }`}
            >
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-[10px] uppercase font-semibold tracking-wider text-slate-500">
                  {st.agent}
                </span>
                {isDone ? (
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" strokeWidth={1.75} />
                ) : isCurrent ? (
                  <RefreshCw className="w-3.5 h-3.5 text-blue-700 animate-spin" strokeWidth={1.75} />
                ) : (
                  <CircleDashed className="w-3.5 h-3.5 text-slate-300" strokeWidth={1.75} />
                )}
              </div>
              <div className="space-y-0.5">
                <div className="flex items-center gap-1.5">
                  <Icon className="w-3.5 h-3.5 shrink-0 text-slate-600" strokeWidth={1.75} />
                  <span className="text-xs font-medium truncate text-slate-900">{st.name}</span>
                </div>
                <span className="text-[11px] text-slate-500 block truncate">{stateLabel}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Execution Log */}
      <div className="bg-slate-900 border border-slate-800 rounded-md p-3.5 max-h-60 overflow-y-auto font-mono text-xs space-y-1.5">
        <div className="flex items-center justify-between text-[11px] text-slate-400 border-b border-slate-800 pb-2 mb-2 font-sans font-medium">
          <div className="flex items-center gap-1.5">
            <Terminal className="w-3.5 h-3.5 text-slate-400" strokeWidth={1.75} />
            <span>Execution Log</span>
          </div>
          <span>{stepsLog.length} events</span>
        </div>

        {stepsLog.length === 0 ? (
          <div className="text-slate-400 py-5 text-center font-sans text-xs">
            Initializing pipeline and querying course syllabus index...
          </div>
        ) : (
          stepsLog.map((log, idx) => (
            <div
              key={idx}
              className="flex items-start gap-2.5 py-1 border-b border-slate-800/60 last:border-0"
            >
              <span className="text-slate-500 shrink-0 text-[10px] pt-0.5">
                {new Date(log.timestamp).toLocaleTimeString()}
              </span>

              {log.status === 'completed' && (
                <span className="text-emerald-400 shrink-0 font-semibold">[OK]</span>
              )}
              {log.status === 'started' && (
                <span className="text-blue-400 shrink-0 font-semibold">[RUN]</span>
              )}
              {log.status === 'retrying' && (
                <span className="text-amber-400 shrink-0 font-semibold">[RETRY]</span>
              )}
              {log.status === 'failed' && (
                <span className="text-rose-400 shrink-0 font-semibold">[FAIL]</span>
              )}

              <div className="flex-1 min-w-0 text-[11px] leading-relaxed">
                <span className="text-slate-200 font-medium mr-2">{log.agent_name}:</span>
                <span className="text-slate-400">{log.message}</span>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
