import React from 'react';

const DateTimePicker = ({ date, time, onDateChange, onTimeChange }) => {
  const today = new Date().toISOString().split('T')[0];
  const now = new Date().toLocaleTimeString('en-GB', { hour12: false }).slice(0, 5);

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <div>
        <label className="mb-1 block text-sm font-medium text-[#4b5563]">Date</label>
        <input
          type="date"
          className="w-full rounded-xl border border-[#d9e1ea] px-4 py-3 text-sm text-[#334155] outline-none transition focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
          value={date || today}
          onChange={(e) => onDateChange(e.target.value)}
        />
      </div>
      <div>
        <label className="mb-1 block text-sm font-medium text-[#4b5563]">Time</label>
        <input
          type="time"
          className="w-full rounded-xl border border-[#d9e1ea] px-4 py-3 text-sm text-[#334155] outline-none transition focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
          value={time || now}
          onChange={(e) => onTimeChange(e.target.value)}
        />
      </div>
    </div>
  );
};

export default DateTimePicker;
