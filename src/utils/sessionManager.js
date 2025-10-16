import { v4 as uuidv4 } from 'uuid';

const SESSION_KEY = 'chatSessionId';

/**
 * Get existing session ID from localStorage or create a new one
 * @returns {string} Session ID (UUID)
 */
export function getSessionId() {
  // Check if session ID exists in localStorage
  let sessionId = localStorage.getItem(SESSION_KEY);

  if (!sessionId) {
    // Generate new UUID and store it
    sessionId = uuidv4();
    localStorage.setItem(SESSION_KEY, sessionId);
  }

  return sessionId;
}

/**
 * Clear session ID from localStorage
 */
export function clearSession() {
  localStorage.removeItem(SESSION_KEY);
}
