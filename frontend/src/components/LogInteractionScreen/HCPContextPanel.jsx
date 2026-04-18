import React from 'react';
import { useSelector } from 'react-redux';

const HCPContextPanel = () => {
  const agentContext = useSelector((state) => state.agent.hcpContext);
  const savedContext = useSelector((state) => state.interaction.latestAnalysis.hcpContext);
  const context = agentContext || savedContext;

  if (!context) return null;

  return (
    <section className="space-y-3 rounded-2xl border border-[#e3e8ee] bg-[#fbfdff] p-4">
      <div>
        <h3 className="text-sm font-semibold text-[#334155]">HCP Context</h3>
        <p className="mt-1 text-xs text-[#7b8794]">{context.context_reference || 'Fetched from stored HCP history.'}</p>
      </div>

      {!context.hcp_found ? (
        <div className="rounded-xl border border-dashed border-[#d9e1ea] px-3 py-3 text-sm text-[#7b8794]">
          No HCP context was found for this draft yet.
        </div>
      ) : (
        <>
          <div className="rounded-xl bg-white p-3 shadow-sm">
            <div className="font-medium text-[#334155]">{context.hcp_profile?.name}</div>
            <div className="mt-1 text-sm text-[#64748b]">
              {[context.hcp_profile?.specialty, context.hcp_profile?.city, context.hcp_profile?.hospital]
                .filter(Boolean)
                .join(' | ')}
            </div>
          </div>

          <div>
            <div className="mb-2 text-xs font-semibold uppercase tracking-[0.08em] text-[#7b8794]">Recent Interactions</div>
            <div className="space-y-2">
              {(context.recent_interactions || []).slice(0, 3).map((item) => (
                <div key={item.id} className="rounded-xl bg-white p-3 text-sm shadow-sm">
                  <div className="font-medium text-[#334155]">{item.interaction_type || 'Interaction'} on {item.date || 'Unknown date'}</div>
                  <div className="mt-1 text-[#64748b]">{item.topics_discussed || 'No discussion summary available.'}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            <div className="rounded-xl bg-white p-3 shadow-sm">
              <div className="text-xs font-semibold uppercase tracking-[0.08em] text-[#7b8794]">Products Discussed</div>
              <div className="mt-2 text-sm text-[#334155]">
                {(context.products_discussed || []).length ? context.products_discussed.join(', ') : 'No prior products found.'}
              </div>
            </div>
            <div className="rounded-xl bg-white p-3 shadow-sm">
              <div className="text-xs font-semibold uppercase tracking-[0.08em] text-[#7b8794]">Pending Follow-ups</div>
              <div className="mt-2 text-sm text-[#334155]">
                {(context.pending_followups || []).length ? context.pending_followups.join(', ') : 'No pending follow-ups.'}
              </div>
            </div>
          </div>

          <div className="text-sm text-[#48617d]">{context.sentiment_summary}</div>
        </>
      )}
    </section>
  );
};

export default HCPContextPanel;
