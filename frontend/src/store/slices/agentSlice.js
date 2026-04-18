import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import agentApi from '../../services/agentApi';

export const sendMessage = createAsyncThunk('agent/sendMessage', async (messages, thunkAPI) => {
  const state = thunkAPI.getState();
  const res = await agentApi.post('/chat', {
    messages,
    currentInteraction: state.interaction.currentInteraction,
    selectedHcp: state.hcp.selectedHcp,
  });
  return res.data;
});

const agentSlice = createSlice({
  name: 'agent',
  initialState: {
    messages: [],
    isLoading: false,
    extractedData: {},
    hcpContext: null,
    complianceReview: null,
    recommendedActions: [],
    suggestedFollowUps: [],
    error: null,
  },
  reducers: {
    receiveMessage(state, action) {
      state.messages.push({ role: 'assistant', content: action.payload });
    },
    applyExtractedData(state, action) {
      state.extractedData = action.payload;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state, action) => {
        state.isLoading = true;
        state.error = null;
        state.messages = action.meta.arg;
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.isLoading = false;
        state.messages = action.meta.arg;

        if (!action.payload.success) {
          const errorMessage = action.payload.error || 'The AI assistant could not respond.';
          state.error = errorMessage;
          state.messages.push({ role: 'assistant', content: errorMessage });
          return;
        }

        const assistantMessage = action.payload.data?.ai_response || action.payload.message;
        if (assistantMessage) {
          state.messages.push({ role: 'assistant', content: assistantMessage });
        }
        if (action.payload.extractedData) {
          state.extractedData = action.payload.extractedData;
        }
        if (action.payload.hcpContext) {
          state.hcpContext = action.payload.hcpContext;
        }
        if (action.payload.complianceReview) {
          state.complianceReview = action.payload.complianceReview;
        }
        if (action.payload.recommendedActions) {
          state.recommendedActions = action.payload.recommendedActions;
        }
        if (action.payload.suggestedFollowUps) {
          state.suggestedFollowUps = action.payload.suggestedFollowUps;
        }
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.error.message;
        state.messages.push({
          role: 'assistant',
          content: action.error.message || 'The AI assistant could not respond.',
        });
      });
  },
});

export const { receiveMessage, applyExtractedData } = agentSlice.actions;
export default agentSlice.reducer;
