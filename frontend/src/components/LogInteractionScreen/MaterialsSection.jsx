import React, { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { updateField } from '../../store/slices/interactionSlice';

const MaterialsSection = () => {
  const dispatch = useDispatch();
  const { currentInteraction } = useSelector((state) => state.interaction);
  const [material, setMaterial] = useState({ name: '', type: '' });
  const [showAdd, setShowAdd] = useState(false);

  const handleAdd = () => {
    if (!material.name || !material.type) return;
    const updated = [...(currentInteraction.materials_shared || []), material];
    dispatch(updateField({ materials_shared: updated }));
    setMaterial({ name: '', type: '' });
    setShowAdd(false);
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <label className="block text-sm font-medium text-[#4b5563]">Materials Shared</label>
        <button
          type="button"
          className="rounded-full border border-[#d9e1ea] px-3 py-1 text-xs font-medium text-[#3d8bf2] transition hover:bg-[#f8fbff]"
          onClick={() => setShowAdd((v) => !v)}
        >
          {showAdd ? 'Cancel' : 'Search/Add'}
        </button>
      </div>

      {showAdd && (
        <div className="grid gap-2 md:grid-cols-[1fr_1fr_auto]">
          <input
            type="text"
            className="rounded-xl border border-[#d9e1ea] px-3 py-2 text-sm outline-none transition focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
            placeholder="Material Name"
            value={material.name}
            onChange={(e) => setMaterial({ ...material, name: e.target.value })}
          />
          <input
            type="text"
            className="rounded-xl border border-[#d9e1ea] px-3 py-2 text-sm outline-none transition focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
            placeholder="Type"
            value={material.type}
            onChange={(e) => setMaterial({ ...material, type: e.target.value })}
          />
          <button
            type="button"
            className="rounded-xl bg-[#1877f2] px-4 py-2 text-sm font-semibold text-white transition hover:bg-[#1269d8]"
            onClick={handleAdd}
          >
            Add
          </button>
        </div>
      )}

      {(currentInteraction.materials_shared || []).length === 0 ? (
        <div className="rounded-xl border border-dashed border-[#d9e1ea] px-4 py-3 text-sm text-[#8b97a8]">
          No materials added.
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-[#e3e8ee]">
          <table className="w-full text-sm">
            <thead className="bg-[#f8fafc] text-[#64748b]">
              <tr>
                <th className="p-3 text-left font-medium">Name</th>
                <th className="p-3 text-left font-medium">Type</th>
              </tr>
            </thead>
            <tbody>
              {(currentInteraction.materials_shared || []).map((mat, idx) => (
                <tr key={idx} className="border-t border-[#eef2f6]">
                  <td className="p-3 text-[#334155]">{mat.name}</td>
                  <td className="p-3 text-[#64748b]">{mat.type}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default MaterialsSection;
