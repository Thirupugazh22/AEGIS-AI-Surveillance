import { request } from './client';

export async function predictWeaponApi(imageFile, confThreshold = 0.25) {
  const formData = new FormData();
  formData.append('file', imageFile);
  formData.append('conf_threshold', confThreshold);

  return await request('/detection/predict', {
    method: 'POST',
    body: formData,
  });
}
