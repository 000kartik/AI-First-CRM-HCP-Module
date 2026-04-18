import React from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { updateField } from '../../store/slices/interactionSlice';

const sentiments = [
  { value: 'Positive', label: 'Positive' },
  { value: 'Neutral', label: 'Neutral' },
  { value: 'Negative', label: 'Negative' },
];

const SentimentSelector = () => {
  const dispatch = useDispatch();
  const { currentInteraction } = useSelector((state) => state.interaction);

  return (
    <div className="space-y-2">
      <label className="block text-sm font-medium text-[#4b5563]">Observed/Inferred HCP Sentiment</label>
      <div className="flex flex-wrap gap-3">
        {sentiments.map((s) => {
          const isActive = currentInteraction.sentiment === s.value;
          return (
            <label
              key={s.value}
              className={`flex cursor-pointer items-center gap-2 rounded-full border px-4 py-2 text-sm transition ${
                isActive
                  ? 'border-[#7db3f8] bg-[#edf5ff] text-[#1f4f8f]'
                  : 'border-[#d9e1ea] bg-white text-[#4b5563] hover:bg-[#f8fafc]'
              }`}
            >
              <input
                type="radio"
                name="sentiment"
                value={s.value}
                checked={isActive}
                onChange={() => dispatch(updateField({ sentiment: s.value }))}
              />
              <span>{s.label}</span>
            </label>
          );
        })}
      </div>
    </div>
  );
};

export default SentimentSelector;
