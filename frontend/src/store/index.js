import { configureStore } from '@reduxjs/toolkit';
import hcpReducer from './slices/hcpSlice';
import interactionReducer from './slices/interactionSlice';
import agentReducer from './slices/agentSlice';

const store = configureStore({
  reducer: {
    hcp: hcpReducer,
    interaction: interactionReducer,
    agent: agentReducer,
  },
});

export default store;
