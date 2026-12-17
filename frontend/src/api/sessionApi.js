/**
 * AEGIS Surveillance – Session API Client
 * ========================================
 * All functions that interact with the backend session endpoints.
 * Base URL is automatically taken from the shared request() client.
 */

import { request, API_BASE_URL } from './client';

/**
 * Upload a CCTV video file and start a new analysis session.
 * @param {File} videoFile - The video file selected by the user.
 * @returns {Promise<{session_id: string, filename: string, status: string, message: string}>}
 */
export async function uploadCctvVideoApi(videoFile) {
  const formData = new FormData();
  formData.append('file', videoFile);
  return request('/session/upload', {
    method: 'POST',
    body: formData,
  });
}

/**
 * Poll the status of an ongoing analysis session.
 * @param {string} sessionId
 * @returns {Promise<{session_id, status, progress, stage, processed_frames, total_frames, fps, resolution}>}
 */
export async function getSessionStatusApi(sessionId) {
  return request(`/session/${sessionId}/status`);
}

/**
 * Fetch the complete analysis results for a completed session.
 * @param {string} sessionId
 * @returns {Promise<SessionResults>}
 */
export async function getSessionResultsApi(sessionId) {
  return request(`/session/${sessionId}/results`);
}

/**
 * Fetch the history of all past analysis sessions.
 * @returns {Promise<Array<SessionHistoryItem>>}
 */
export async function getSessionHistoryApi() {
  return request('/session/history');
}

/**
 * Build a full URL for the processed video.
 * The backend stores the absolute filesystem path; this converts it to
 * a relative /uploads/… URL served by the FastAPI StaticFiles mount.
 *
 * Examples:
 *   "D:\untra backup project\uploads\processed\<id>_processed.mp4"
 *   → "http://localhost:8000/uploads/processed/<id>_processed.mp4"
 *
 * @param {string|null} rawPath - The processed_video_url value from the API.
 * @returns {string|null}
 */
export function buildVideoUrl(rawPath) {
  if (!rawPath) return null;
  // Normalise backslashes
  const normalised = rawPath.replace(/\\/g, '/');
  // Find the "uploads/" segment and keep everything from there
  const idx = normalised.indexOf('/uploads/');
  if (idx !== -1) {
    return `${API_BASE_URL}${normalised.slice(idx)}`;
  }
  // Fallback: treat as already a relative path
  return `${API_BASE_URL}/${normalised}`;
}
