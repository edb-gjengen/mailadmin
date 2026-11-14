import { getCookie } from './utils';

export class ApiError extends Error {
  constructor(status, body) {
    super(`HTTP ${status}`);
    this.status = status;
    this.body = body;
  }
}

async function request(method, path, body) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
    // Django's CSRF check for the session the page logged in with
    headers['X-CSRFToken'] = getCookie('csrftoken');
  }
  const res = await fetch(`/api/${path}`, {
    method,
    headers,
    credentials: 'same-origin',
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  const text = await res.text();
  let data;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text; // an error page from the proxy, say
  }
  if (!res.ok) {
    throw new ApiError(res.status, data);
  }
  return data;
}

export const api = {
  orgUnits: () => request('GET', 'orgunits/'),
  domains: () => request('GET', 'domains/'),
  // The server answers {"result": "No results"} for a user without prefixes
  aliases: async () => {
    const data = await request('GET', 'aliases/');
    return Array.isArray(data) ? data : [];
  },
  createAliases: (aliases) => request('POST', 'aliases/', aliases),
  deleteAliases: (aliases) => request('POST', 'aliases/delete/', aliases)
};
