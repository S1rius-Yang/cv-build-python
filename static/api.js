// Client for the routes in docs/api-contract.md. Every page goes through this
// file, so nothing else changes when the mock backend is replaced.
const API_BASE = "/api";

class ApiError extends Error {
  constructor(status, body) {
    super((body && body.error) || `Request failed (${status})`);
    this.status = status;
    // Field path -> message, only set for 422 responses.
    this.fields = (body && body.fields) || {};
  }
}

async function apiRequest(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(API_BASE + path, options);
  } catch (err) {
    throw new ApiError(0, { error: "Could not reach the server." });
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}

const ProfilesApi = {
  list: () => apiRequest("GET", "/profiles"),
  get: (id) => apiRequest("GET", `/profiles/${id}`),
  create: (profile) => apiRequest("POST", "/profiles", profile),
  update: (id, profile) => apiRequest("PUT", `/profiles/${id}`, profile),
  remove: (id) => apiRequest("DELETE", `/profiles/${id}`),
};
