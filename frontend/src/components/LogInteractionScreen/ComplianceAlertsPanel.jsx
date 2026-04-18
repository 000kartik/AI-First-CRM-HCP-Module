import React from 'react';
import { useSelector } from 'react-redux';

const severityClasses = {
  High: 'border-[#fecaca] bg-[#fff1f2] text-[#9f1239]',
  Medium: 'border-[#fde68a] bg-[#fffbeb] text-[#92400e]',
  Low: 'border-[#bfdbfe] bg-[#eff6ff] text-[#1d4ed8]',
};

const ComplianceAlertsPanel = () => {
  const agentReview = useSelector((state) => state.agent.complianceReview);
  const savedReview = useSelector((state) => state.interaction.latestAnalysis.complianceReview);
  const review = agentReview || savedReview;

  if (!review) return null;

  const severityClass = severityClasses[review.severity] || severityClasses.Low;

  return (
    <section className={`space-y-3 rounded-2xl border p-4 ${severityClass}`}>
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold">Compliance / Risk Alerts</h3>
        <span className="rounded-full bg-white/70 px-3 py-1 text-xs font-semibold">{review.severity || 'Low'}</span>
      </div>
      <p className="text-sm">{review.explanation || 'No compliance explanation available.'}</p>
      {(review.flags || []).length > 0 ? (
        <div className="space-y-2">
          {review.flags.map((flag, idx) => (
            <div key={`${flag.type}-${idx}`} className="rounded-xl bg-white/70 p-3 text-sm">
              <div className="font-semibold">{flag.type}</div>
              <div className="mt-1">{flag.message}</div>
              {flag.confidence && <div className="mt-1 text-xs opacity-80">Confidence: {flag.confidence}</div>}
            </div>
          ))}
        </div>
      ) : (
        <div className="rounded-xl bg-white/70 p-3 text-sm">No compliance-sensitive content detected.</div>
      )}
      <div className="text-sm font-medium">Recommended escalation: {review.recommended_escalation || 'No escalation needed'}</div>
    </section>
  );
};

export default ComplianceAlertsPanel;
