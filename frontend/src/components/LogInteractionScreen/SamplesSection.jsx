import React, { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { updateField } from '../../store/slices/interactionSlice';

const SamplesSection = () => {
  const dispatch = useDispatch();
  const { currentInteraction } = useSelector((state) => state.interaction);
  const [sample, setSample] = useState({ product: '', quantity: 1 });
  const [showAdd, setShowAdd] = useState(false);

  const handleAdd = () => {
    if (!sample.product || !sample.quantity) return;
    const updated = [...(currentInteraction.samples_distributed || []), sample];
    dispatch(updateField({ samples_distributed: updated }));
    setSample({ product: '', quantity: 1 });
    setShowAdd(false);
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <label className="block text-sm font-medium text-[#4b5563]">Samples Distributed</label>
        <button
          type="button"
          className="rounded-full border border-[#d9e1ea] px-3 py-1 text-xs font-medium text-[#3d8bf2] transition hover:bg-[#f8fbff]"
          onClick={() => setShowAdd((v) => !v)}
        >
          {showAdd ? 'Cancel' : 'Add Sample'}
        </button>
      </div>

      {showAdd && (
        <div className="grid gap-2 md:grid-cols-[1fr_100px_auto]">
          <input
            type="text"
            className="rounded-xl border border-[#d9e1ea] px-3 py-2 text-sm outline-none transition focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
            placeholder="Product"
            value={sample.product}
            onChange={(e) => setSample({ ...sample, product: e.target.value })}
          />
          <input
            type="number"
            className="rounded-xl border border-[#d9e1ea] px-3 py-2 text-sm outline-none transition focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
            min={1}
            value={sample.quantity}
            onChange={(e) => setSample({ ...sample, quantity: parseInt(e.target.value, 10) || 1 })}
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

      {(currentInteraction.samples_distributed || []).length === 0 ? (
        <div className="rounded-xl border border-dashed border-[#d9e1ea] px-4 py-3 text-sm text-[#8b97a8]">
          No samples added.
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-[#e3e8ee]">
          <table className="w-full text-sm">
            <thead className="bg-[#f8fafc] text-[#64748b]">
              <tr>
                <th className="p-3 text-left font-medium">Product</th>
                <th className="p-3 text-left font-medium">Quantity</th>
              </tr>
            </thead>
            <tbody>
              {(currentInteraction.samples_distributed || []).map((samp, idx) => (
                <tr key={idx} className="border-t border-[#eef2f6]">
                  <td className="p-3 text-[#334155]">{samp.product}</td>
                  <td className="p-3 text-[#64748b]">{samp.quantity}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default SamplesSection;
