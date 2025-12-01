const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";

/**
 * Create a new session
 */
export async function createSession(metadata = null) {
  const response = await fetch(`${API_BASE_URL}/session/new`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ metadata }),
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new Error(errorBody.detail ?? "Failed to create session.");
  }

  return response.json();
}

/**
 * Get session information
 */
export async function getSession(sessionId) {
  const response = await fetch(`${API_BASE_URL}/session/${sessionId}`);

  if (!response.ok) {
    throw new Error("Failed to fetch session.");
  }

  return response.json();
}

/**
 * Get session conversation history
 */
export async function getSessionHistory(sessionId, limit = 50) {
  const response = await fetch(`${API_BASE_URL}/session/${sessionId}/history?limit=${limit}`);

  if (!response.ok) {
    throw new Error("Failed to fetch session history.");
  }

  return response.json();
}

/**
 * Get session memories
 */
export async function getSessionMemories(sessionId, limit = 20, minImportance = 0.0) {
  const response = await fetch(
    `${API_BASE_URL}/session/${sessionId}/memories?limit=${limit}&min_importance=${minImportance}`
  );

  if (!response.ok) {
    throw new Error("Failed to fetch session memories.");
  }

  return response.json();
}

/**
 * List all sessions
 */
export async function getSessions(limit = 50) {
  const response = await fetch(`${API_BASE_URL}/session/?limit=${limit}`);

  if (!response.ok) {
    throw new Error("Failed to fetch sessions.");
  }

  return response.json();
}

/**
 * Delete a session
 */
export async function deleteSession(sessionId) {
  const response = await fetch(`${API_BASE_URL}/session/${sessionId}`, {
    method: "DELETE",
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new Error(errorBody.detail ?? "Failed to delete session.");
  }

  return response.json();
}

