const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;
const TIMEOUT_MS = 30000; // 30 seconds

/**
 * Make a fetch request with timeout
 * @param {string} url - Request URL
 * @param {object} options - Fetch options
 * @returns {Promise<Response>}
 */
async function fetchWithTimeout(url, options) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), TIMEOUT_MS);

  try {
    const response = await fetch(url, {
      ...options,
      signal: controller.signal,
    });
    clearTimeout(timeoutId);
    return response;
  } catch (error) {
    clearTimeout(timeoutId);
    if (error.name === 'AbortError') {
      throw new Error('Request timed out. Please try again.');
    }
    throw error;
  }
}

/**
 * Send user text message to backend
 * @param {string} message - User's message text
 * @param {string} sessionId - Session identifier
 * @returns {Promise<object>} AI response data
 */
export async function sendMessage(message, sessionId) {
  try {
    const response = await fetchWithTimeout(`${API_BASE_URL}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ message, sessionId }),
    });

    if (!response.ok) {
      throw new Error('Sorry, something went wrong. Please try again.');
    }

    return await response.json();
  } catch (error) {
    // Network errors
    if (error.message === 'Failed to fetch' || error.message.includes('NetworkError')) {
      throw new Error('Unable to connect. Please check your connection.');
    }
    // Re-throw timeout errors and other errors
    throw error;
  }
}

/**
 * Send component action to backend
 * @param {string} action - Action identifier
 * @param {object} data - Action data payload
 * @param {string} sessionId - Session identifier
 * @returns {Promise<object>} AI response data
 */
export async function sendAction(action, data, sessionId) {
  try {
    const response = await fetchWithTimeout(`${API_BASE_URL}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ sessionId, action, data }),
    });

    if (!response.ok) {
      throw new Error('Sorry, something went wrong. Please try again.');
    }

    return await response.json();
  } catch (error) {
    // Network errors
    if (error.message === 'Failed to fetch' || error.message.includes('NetworkError')) {
      throw new Error('Unable to connect. Please check your connection.');
    }
    // Re-throw timeout errors and other errors
    throw error;
  }
}
