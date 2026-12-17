import { request } from './client';

export async function getHealthApi() {
  try {
    return await request('/health', { method: 'GET' });
  } catch (err) {
    return { status: 'offline', database: 'disconnected' };
  }
}
