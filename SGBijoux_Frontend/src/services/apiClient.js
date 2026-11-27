// src/services/apiClient.js
const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function apiRequest(endpoint, { method = "GET", body, token } = {}) {
  const authToken = token ?? localStorage.getItem("sg_bijoux_token");

  const headers = {
    "Content-Type": "application/json",
  };

  if (authToken) {
    headers.Authorization = `Bearer ${authToken}`;
  }

  const response = await fetch(`${BASE_URL}${endpoint}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const error = new Error(data.detail || "Error en la comunicación con el servidor");
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}