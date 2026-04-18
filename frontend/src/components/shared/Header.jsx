import React from 'react';

const Header = ({ title, children }) => (
  <header className="w-full border-b border-[#e7ebf0] bg-[#f5f6f8] px-5 py-5">
    <div className="mx-auto flex max-w-[1400px] items-center justify-between">
      <h1 className="text-[2rem] font-semibold tracking-[-0.03em] text-[#1f2937]">{title}</h1>
      {children}
    </div>
  </header>
);

export default Header;
