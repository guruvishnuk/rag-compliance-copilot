import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8001";

export const api = axios.create({
  baseURL: API_BASE_URL,
});

// Documents
export const getDocumentStats = () =>
  api.get("/documents/stats/overview").then((r) => r.data);

export const listDocuments = (params = {}) =>
  api.get("/documents/", { params }).then((r) => r.data);

export const uploadDocument = (file) => {
  const formData = new FormData();
  formData.append("file", file);
  return api
    .post("/documents/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    })
    .then((r) => r.data);
};

export const getDocumentChunks = (documentId, params = {}) =>
  api.get(`/documents/${documentId}/chunks`, { params }).then((r) => r.data);

export const reprocessDocument = (documentId) =>
  api.post(`/documents/${documentId}/reprocess`).then((r) => r.data);

export const deleteDocument = (documentId) =>
  api.delete(`/documents/${documentId}`).then((r) => r.data);

// Search & RAG
export const searchDocuments = (payload) =>
  api.post("/search/", payload).then((r) => r.data);

export const askDocuments = (payload) =>
  api.post("/ask/", payload).then((r) => r.data);

// Conversations
export const listConversations = (params = {}) =>
  api.get("/conversations/", { params }).then((r) => r.data);

export const getConversation = (sessionId) =>
  api.get(`/conversations/${sessionId}`).then((r) => r.data);

export const deleteConversation = (sessionId) =>
  api.delete(`/conversations/${sessionId}`).then((r) => r.data);
