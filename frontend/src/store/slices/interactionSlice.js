import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import api from '../../services/api';

export const submitInteraction = createAsyncThunk('interaction/submitInteraction', async (interaction) => {
  const res = await api.post('/interactions', interaction);
  return res.data;
});

export const editInteraction = createAsyncThunk('interaction/editInteraction', async ({ id, update }) => {
  const res = await api.put(`/interactions/${id}`, update);
  return res.data;
});

const interactionSlice = createSlice({
  name: 'interaction',
  initialState: {
    interactions: [],
    currentInteraction: {},
    latestAnalysis: {
      hcpContext: null,
      complianceReview: null,
      recommendedActions: [],
    },
    loading: false,
    error: null,
    submitSuccess: false,
  },
  reducers: {
    updateField(state, action) {
      state.currentInteraction = {
        ...state.currentInteraction,
        ...action.payload,
      };
    },
    resetForm(state) {
      state.currentInteraction = {};
      state.submitSuccess = false;
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(submitInteraction.pending, (state) => {
        state.loading = true;
        state.error = null;
        state.submitSuccess = false;
      })
      .addCase(submitInteraction.fulfilled, (state, action) => {
        state.loading = false;
        state.interactions.push(action.payload);
        state.currentInteraction = action.payload;
        state.latestAnalysis = {
          hcpContext: action.payload.hcp_context_snapshot || null,
          complianceReview: action.payload.compliance_review || null,
          recommendedActions: action.payload.ai_suggested_follow_ups || [],
        };
        state.submitSuccess = true;
      })
      .addCase(submitInteraction.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message;
        state.submitSuccess = false;
      })
      .addCase(editInteraction.fulfilled, (state, action) => {
        state.currentInteraction = action.payload;
        state.latestAnalysis = {
          hcpContext: action.payload.hcp_context_snapshot || null,
          complianceReview: action.payload.compliance_review || null,
          recommendedActions: action.payload.ai_suggested_follow_ups || [],
        };
      });
  },
});

export const { updateField, resetForm } = interactionSlice.actions;
export default interactionSlice.reducer;
