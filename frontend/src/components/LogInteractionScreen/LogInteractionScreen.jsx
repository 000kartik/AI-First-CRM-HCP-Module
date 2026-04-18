import React from 'react';
import FormView from './FormView';
import ChatView from './ChatView';
import Header from '../shared/Header';

const LogInteractionScreen = () => {
  return (
    <div className="min-h-screen bg-[#f5f6f8]">
      <Header title="Log HCP Interaction" />
      <div className="mx-auto max-w-[1400px] px-4 py-4 sm:px-5 lg:px-6">
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-[1.9fr_minmax(320px,0.95fr)]">
          <div className="min-h-[calc(100vh-120px)] overflow-hidden rounded-2xl border border-[#dfe5eb] bg-white shadow-[0_8px_28px_rgba(15,23,42,0.05)]">
            <FormView />
          </div>
          <div className="min-h-[calc(100vh-120px)] overflow-hidden rounded-2xl border border-[#dfe5eb] bg-white shadow-[0_8px_28px_rgba(15,23,42,0.05)]">
            <ChatView />
          </div>
        </div>
      </div>
    </div>
  );
};

export default LogInteractionScreen;
