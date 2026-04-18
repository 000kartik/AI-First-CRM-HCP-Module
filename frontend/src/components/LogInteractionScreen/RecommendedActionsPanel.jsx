import React from 'react';
import { useSelector } from 'react-redux';

const priorityClasses = {
  High: 'bg-[#fee2e2] text-[#b91c1c]',
  Medium: 'bg-[#fef3c7] text-[#b45309]',
  Low: 'bg-[#dbeafe] text-[#1d4ed8]',
};

const RecommendedActionsPanel = () => {
  const agentActions = useSelector((state) => state.agent.recommendedActions);
  const savedActions = useSelector((state) => state.interaction.latestAnalysis.recommendedActions);
  const actions = agentActions?.length ? agentActions : savedActions;

  if (!actions || actions.length === 0) return null;

  return (
    <section className="space-y-3 rounded-2xl border border-[#e3e8ee] bg-[#fbfdff] p-4">
      <h3 className="text-sm font-semibold text-[#334155]">Recommended Actions</h3>
      <div className="space-y-3">
        {actions.map((item, idx) => (
          <div key={`${item.action}-${idx}`} className="rounded-xl bg-white p-3 shadow-sm">
            <div className="flex items-start justify-between gap-3">
              <div className="font-medium text-[#334155]">{item.action}</div>
              <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${priorityClasses[item.priority] || priorityClasses.Medium}`}>
                {item.priority || 'Medium'}
              </span>
            </div>
            <div className="mt-2 text-sm text-[#64748b]">{item.reason || 'Recommended based on the latest interaction context.'}</div>
            {item.timeline && <div className="mt-2 text-xs font-medium text-[#48617d]">Timeline: {item.timeline}</div>}
          </div>
        ))}
      </div>
    </section>
  );
};

export default RecommendedActionsPanel;
