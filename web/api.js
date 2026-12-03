export async function request(action, data, binary = false) {
  const response = await fetch(`/api/aperture/${action}`, data === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data),
  });
  if (!response.ok) {
    let message = `请求失败（${response.status}）`;
    try { message = (await response.json()).message || message; } catch { /* HTTP error without JSON */ }
    throw new Error(message);
  }
  return binary ? response.blob() : response.json();
}

export function fileContent(file, maxBytes) {
  if (!file?.size || file.size > maxBytes) throw new Error(`请选择大小不超过 ${maxBytes / 1048576} MiB 的文件。`);
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(',')[1]);
    reader.onerror = () => reject(new Error('文件读取失败。'));
    reader.readAsDataURL(file);
  });
}

export function download(blob) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = '银窗-裁区.zip';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
