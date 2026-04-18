import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { fetchHcps, setSelectedHcp } from '../../store/slices/hcpSlice';

const HCPSearchInput = ({ value, onChange }) => {
  const dispatch = useDispatch();
  const { hcps, loading } = useSelector((state) => state.hcp);
  const [input, setInput] = useState(value || '');
  const [showDropdown, setShowDropdown] = useState(false);
  const [debounceTimeout, setDebounceTimeout] = useState(null);

  useEffect(() => {
    setInput(value || '');
  }, [value]);

  useEffect(() => {
    if (input) {
      if (debounceTimeout) clearTimeout(debounceTimeout);
      setDebounceTimeout(
        setTimeout(() => {
          dispatch(fetchHcps(input));
        }, 300)
      );
    } else {
      dispatch(fetchHcps(''));
    }
    // eslint-disable-next-line
  }, [input]);

  const handleSelect = (hcp) => {
    setInput(hcp.full_name);
    setShowDropdown(false);
    dispatch(setSelectedHcp(hcp));
    if (onChange) onChange(hcp);
  };

  return (
    <div className="relative w-full">
      <input
        type="text"
        className="w-full rounded-xl border border-[#d9e1ea] px-4 py-3 text-sm text-[#334155] outline-none transition placeholder:text-[#98a4b3] focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
        placeholder="Search or select HCP..."
        value={input}
        onChange={(e) => {
          setInput(e.target.value);
          setShowDropdown(true);
        }}
        onFocus={() => setShowDropdown(true)}
        autoComplete="off"
      />
      {showDropdown && input && (
        <div className="absolute z-10 mt-2 max-h-48 w-full overflow-y-auto rounded-xl border border-[#dfe5eb] bg-white shadow-lg">
          {loading ? (
            <div className="p-3 text-sm text-[#7b8794]">Loading...</div>
          ) : hcps.length === 0 ? (
            <div className="p-3 text-sm text-[#7b8794]">No results</div>
          ) : (
            hcps.map((hcp) => (
              <div
                key={hcp.id}
                className="cursor-pointer px-3 py-3 transition hover:bg-[#f8fafc]"
                onClick={() => handleSelect(hcp)}
              >
                <div className="font-medium text-[#334155]">{hcp.full_name}</div>
                <div className="text-xs text-[#7b8794]">
                  {hcp.specialty} | {hcp.hospital_clinic}
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default HCPSearchInput;
