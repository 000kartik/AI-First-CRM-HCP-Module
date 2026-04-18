import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import LogInteractionScreen from './components/LogInteractionScreen/LogInteractionScreen';

const App = () => {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<LogInteractionScreen />} />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </Router>
  );
};

export default App;
