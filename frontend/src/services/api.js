import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

const http = axios.create({ baseURL: API });

export const api = {
  listWorkflows: () => http.get("/workflows").then((r) => r.data),
  getWorkflow: (id) => http.get(`/workflows/${id}`).then((r) => r.data),
  createWorkflow: (payload) => http.post("/workflows", payload).then((r) => r.data),
  updateWorkflow: (id, payload) => http.put(`/workflows/${id}`, payload).then((r) => r.data),
  deleteWorkflow: (id) => http.delete(`/workflows/${id}`).then((r) => r.data),
  duplicateWorkflow: (id) => http.post(`/workflows/${id}/duplicate`).then((r) => r.data),
  validate: (id) => http.post(`/workflows/${id}/validate`).then((r) => r.data),
  share: (id) => http.post(`/workflows/${id}/share`).then((r) => r.data),
  revokeShare: (id) => http.delete(`/workflows/${id}/share`).then((r) => r.data),
  getShared: (token) => http.get(`/shared/${token}`).then((r) => r.data),

  listAgents: () => http.get("/agents").then((r) => r.data),

  startExecution: (id) => http.post(`/execute/${id}`).then((r) => r.data),
  approveExecution: (eid) => http.post(`/executions/${eid}/approve`).then((r) => r.data),
  rejectExecution: (eid) => http.post(`/executions/${eid}/reject`).then((r) => r.data),
  getExecution: (eid) => http.get(`/executions/${eid}`).then((r) => r.data),
  listExecutions: (wid) =>
    http.get("/executions", { params: { workflow_id: wid } }).then((r) => r.data),
  streamExecutionUrl: (eid) => `${API}/executions/${eid}/stream`,
};
