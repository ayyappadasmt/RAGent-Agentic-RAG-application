async function request(url, options) {
  const res = await fetch(url, options);
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail) ? detail[0]?.msg : detail;
    throw new Error(message || `Request failed (${res.status}). Is the backend running?`);
  }
  return data;
}

export const askQuestion = (question) =>
  request("/api/chats", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });

export const uploadDocument = (file, adminKey) => {
  const body = new FormData();
  body.append("file", file);
  return request("/api/ingest", {
    method: "POST",
    headers: { "X-Admin-Key": adminKey },
    body,
  });
};
