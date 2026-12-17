import { request } from './client';

export async function loginApi(username, password) {
  return await request('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  });
}

export async function refreshApi(refreshToken) {
  return await request('/auth/refresh', {
    method: 'POST',
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
}

export async function getMeApi() {
  return await request('/auth/me', {
    method: 'GET',
  });
}
