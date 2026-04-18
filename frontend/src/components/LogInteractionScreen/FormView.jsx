import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import HCPSearchInput from '../shared/HCPSearchInput';
import DateTimePicker from '../shared/DateTimePicker';
import SentimentSelector from './SentimentSelector';
import MaterialsSection from './MaterialsSection';
import SamplesSection from './SamplesSection';
import AIFollowupSection from './AIFollowupSection';
import HCPContextPanel from './HCPContextPanel';
import ComplianceAlertsPanel from './ComplianceAlertsPanel';
import RecommendedActionsPanel from './RecommendedActionsPanel';
import { updateField, submitInteraction } from '../../store/slices/interactionSlice';
import { setSelectedHcp } from '../../store/slices/hcpSlice';

const interactionTypes = ['Meeting', 'Call', 'Email', 'Conference', 'Virtual'];

const FormView = () => {
  const dispatch = useDispatch();
  const { currentInteraction, loading, error } = useSelector((state) => state.interaction);
  const { selectedHcp } = useSelector((state) => state.hcp);
  const { extractedData, suggestedFollowUps } = useSelector((state) => state.agent);
  const [attendeeInput, setAttendeeInput] = useState('');
  const [attendees, setAttendees] = useState(currentInteraction.attendees || []);
  const displayedHcpName = selectedHcp?.full_name || extractedData?.hcp_name || '';

  useEffect(() => {
    if (extractedData && Object.keys(extractedData).length > 0) {
      const { selected_hcp, hcp_name, ...formFields } = extractedData;
      dispatch(updateField(formFields));
      if (extractedData.selected_hcp) {
        dispatch(setSelectedHcp(extractedData.selected_hcp));
      }
    }
    // eslint-disable-next-line
  }, [extractedData]);

  useEffect(() => {
    setAttendees(currentInteraction.attendees || []);
  }, [currentInteraction.attendees]);

  useEffect(() => {
    if (suggestedFollowUps && suggestedFollowUps.length > 0) {
      dispatch(updateField({ ai_suggested_follow_ups: suggestedFollowUps }));
    }
    // eslint-disable-next-line
  }, [suggestedFollowUps]);

  const handleAttendeeAdd = (e) => {
    e.preventDefault();
    if (!attendeeInput.trim()) return;

    const updatedAttendees = [...attendees, attendeeInput.trim()];
    setAttendees(updatedAttendees);
    dispatch(updateField({ attendees: updatedAttendees }));
    setAttendeeInput('');
  };

  return (
    <form
      className="flex h-full flex-col"
      onSubmit={(e) => {
        e.preventDefault();
        dispatch(submitInteraction({ ...currentInteraction, attendees, hcp_id: selectedHcp?.id }));
      }}
    >
      <div className="border-b border-[#eef2f6] px-5 py-5">
        <h2 className="text-[1.02rem] font-semibold text-[#2b3441]">Interaction Details</h2>
      </div>

      <div className="flex-1 space-y-5 overflow-y-auto px-5 py-5">
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-sm font-medium text-[#4b5563]">HCP Name</label>
            <HCPSearchInput
              value={displayedHcpName}
              onChange={(hcp) => {
                dispatch(setSelectedHcp(hcp));
                dispatch(updateField({ hcp_id: hcp.id }));
              }}
            />
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-[#4b5563]">Interaction Type</label>
            <select
              className="w-full rounded-xl border border-[#d9e1ea] bg-white px-4 py-3 text-sm text-[#334155] outline-none transition focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
              value={currentInteraction.interaction_type || 'Meeting'}
              onChange={(e) => dispatch(updateField({ interaction_type: e.target.value }))}
              required
            >
              {interactionTypes.map((type) => (
                <option key={type} value={type}>{type}</option>
              ))}
            </select>
          </div>
        </div>

        <DateTimePicker
          date={currentInteraction.date}
          time={currentInteraction.time}
          onDateChange={(date) => dispatch(updateField({ date }))}
          onTimeChange={(time) => dispatch(updateField({ time }))}
        />

        <div>
          <label className="mb-1 block text-sm font-medium text-[#4b5563]">Attendees</label>
          <div className="space-y-2">
            <div className="flex gap-2">
              <input
                type="text"
                className="flex-1 rounded-xl border border-[#d9e1ea] px-4 py-3 text-sm text-[#334155] outline-none transition placeholder:text-[#98a4b3] focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
                placeholder="Enter names or search..."
                value={attendeeInput}
                onChange={(e) => setAttendeeInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleAttendeeAdd(e)}
              />
              <button
                type="button"
                className="rounded-xl border border-[#d9e1ea] px-4 py-3 text-sm font-medium text-[#4b5563] transition hover:bg-[#f8fafc]"
                onClick={handleAttendeeAdd}
              >
                Add
              </button>
            </div>

            {attendees.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {attendees.map((name, idx) => (
                  <span key={idx} className="rounded-full bg-[#eef4fb] px-3 py-1 text-xs font-medium text-[#48617d]">
                    {name}
                  </span>
                ))}
              </div>
            )}
          </div>
        </div>

        <div>
          <label className="mb-1 block text-sm font-medium text-[#4b5563]">Topics Discussed</label>
          <textarea
            className="min-h-[92px] w-full rounded-xl border border-[#d9e1ea] px-4 py-3 text-sm text-[#334155] outline-none transition placeholder:text-[#98a4b3] focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
            rows={4}
            placeholder="Enter key discussion points..."
            value={currentInteraction.topics_discussed || ''}
            onChange={(e) => dispatch(updateField({ topics_discussed: e.target.value }))}
          />
          <div className="mt-2 inline-flex cursor-pointer items-center gap-1 text-xs font-medium text-[#3d8bf2]">
            <span aria-hidden="true">🎙️</span>
            <span>Summarize from Voice Note (Requires Consent)</span>
          </div>
        </div>

        <div className="space-y-4">
          <h3 className="text-sm font-semibold text-[#4b5563]">Materials Shared / Samples Distributed</h3>
          <MaterialsSection />
          <SamplesSection />
        </div>

        <SentimentSelector />

        <div>
          <label className="mb-1 block text-sm font-medium text-[#4b5563]">Outcomes</label>
          <textarea
            className="min-h-[72px] w-full rounded-xl border border-[#d9e1ea] px-4 py-3 text-sm text-[#334155] outline-none transition focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
            rows={2}
            value={currentInteraction.outcomes || ''}
            onChange={(e) => dispatch(updateField({ outcomes: e.target.value }))}
          />
        </div>

        <div>
          <label className="mb-1 block text-sm font-medium text-[#4b5563]">Follow-up Actions</label>
          <textarea
            className="min-h-[72px] w-full rounded-xl border border-[#d9e1ea] px-4 py-3 text-sm text-[#334155] outline-none transition focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
            rows={2}
            value={currentInteraction.follow_up_actions || ''}
            onChange={(e) => dispatch(updateField({ follow_up_actions: e.target.value }))}
          />
        </div>

        <AIFollowupSection />
        <HCPContextPanel />
        <RecommendedActionsPanel />
        <ComplianceAlertsPanel />

        {error && <div className="text-sm text-red-600">{error}</div>}
      </div>

      <div className="border-t border-[#eef2f6] px-5 py-4">
        <button
          type="submit"
          className="rounded-xl bg-[#1877f2] px-6 py-3 text-sm font-semibold text-white shadow-[0_10px_24px_rgba(24,119,242,0.18)] transition hover:bg-[#1269d8]"
          disabled={loading}
        >
          {loading ? 'Logging...' : 'Log Interaction'}
        </button>
      </div>
    </form>
  );
};

export default FormView;
