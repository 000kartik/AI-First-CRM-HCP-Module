import React from 'react';
import { useSelector } from 'react-redux';

const AIFollowupSection = () => {
  const { currentInteraction } = useSelector((state) => state.interaction);
  const followUps = currentInteraction.ai_suggested_follow_ups || [];

  if (!followUps.length) return null;

  return (
    <div className="space-y-2">
      <label className="block text-sm font-medium text-[#4b5563]">AI Suggested Follow-ups</label>
      <div className="rounded-2xl border border-[#dce9fb] bg-[#f6faff] p-4">
        <ul className="space-y-2">
          {followUps.map((f, idx) => (
            <li key={idx} className="text-sm leading-6 text-[#37506c]">
              <span className="font-semibold">{f.action}</span>
              {f.timeline && <span className="ml-2 text-xs text-[#6f88a1]">({f.timeline})</span>}
              {f.priority && <span className="ml-2 text-xs font-medium text-[#2a78e3]">[{f.priority}]</span>}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};

export default AIFollowupSection;
