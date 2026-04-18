import React, { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { sendMessage } from '../../store/slices/agentSlice';

const ChatView = () => {
  const dispatch = useDispatch();
  const { messages, isLoading } = useSelector((state) => state.agent);
  const [input, setInput] = useState('');

  const handleSend = (e) => {
    e.preventDefault();
    if (!input.trim()) return;
    dispatch(sendMessage([...messages, { role: 'user', content: input }]));
    setInput('');
  };

  return (
    <section className="flex h-full min-h-[calc(100vh-120px)] flex-col">
      <div className="border-b border-[#eef2f6] px-5 py-5">
        <div className="flex items-center gap-2 text-[1.05rem] font-semibold text-[#2a78e3]">
          <span className="text-lg" aria-hidden="true">🤖</span>
          <span>AI Assistant</span>
        </div>
        <p className="mt-1 text-sm text-[#8b97a8]">Log interaction details here via chat</p>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-6">
        {messages.length === 0 ? (
          <div className="rounded-xl bg-[#dff4fb] px-4 py-4 text-[0.98rem] leading-7 text-[#304154]">
            Log interaction details here (e.g., &quot;Met Dr. Smith, discussed Prodo-X efficacy, positive sentiment, shared brochure&quot;) or ask for help.
          </div>
        ) : (
          <div className="space-y-3">
            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[88%] rounded-2xl px-4 py-3 text-sm leading-6 shadow-sm ${
                    msg.role === 'user'
                      ? 'bg-[#2a78e3] text-white'
                      : 'bg-[#dff4fb] text-[#304154]'
                  }`}
                >
                  {msg.content}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <form className="border-t border-[#eef2f6] p-4" onSubmit={handleSend}>
        <div className="flex items-end gap-3">
          <textarea
            className="min-h-[42px] flex-1 resize-none rounded-2xl border border-[#d9e1ea] px-4 py-3 text-sm text-[#334155] outline-none transition placeholder:text-[#98a4b3] focus:border-[#aacaf6] focus:ring-2 focus:ring-[#dcebff]"
            placeholder="Describe Interaction..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={isLoading}
            rows={1}
          />
          <button
            type="submit"
            className="min-w-[76px] rounded-[20px] bg-[#1877f2] px-4 py-3 text-sm font-semibold leading-4 text-white shadow-[0_8px_20px_rgba(24,119,242,0.22)] transition hover:bg-[#1269d8] disabled:cursor-not-allowed disabled:bg-[#99bdf1]"
            disabled={isLoading}
          >
            <span className="block text-center">{isLoading ? 'A' : 'A'}</span>
            <span className="block text-center">{isLoading ? 'Log' : 'Log'}</span>
          </button>
        </div>
      </form>
    </section>
  );
};

export default ChatView;
