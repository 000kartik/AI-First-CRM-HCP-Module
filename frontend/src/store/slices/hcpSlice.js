import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import api from '../../services/api';

export const fetchHcps = createAsyncThunk('hcp/fetchHcps', async (q = '') => {
  const res = await api.get(`/hcps${q ? `?q=${encodeURIComponent(q)}` : ''}`);
  return res.data;
});

export const createHcp = createAsyncThunk('hcp/createHcp', async (hcp) => {
  const res = await api.post('/hcps', hcp);
  return res.data;
});

const hcpSlice = createSlice({
  name: 'hcp',
  initialState: {
    hcps: [],
    selectedHcp: null,
    loading: false,
    error: null,
  },
  reducers: {
    setSelectedHcp(state, action) {
      state.selectedHcp = action.payload;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHcps.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchHcps.fulfilled, (state, action) => {
        state.loading = false;
        state.hcps = action.payload;
      })
      .addCase(fetchHcps.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message;
      })
      .addCase(createHcp.fulfilled, (state, action) => {
        state.hcps.push(action.payload);
      });
  },
});

export const { setSelectedHcp } = hcpSlice.actions;
export default hcpSlice.reducer;
