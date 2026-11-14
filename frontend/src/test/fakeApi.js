import { vi } from 'vitest';

// A fetch that answers /api/ like mailadmin's Django views, from `state`, and records
// every request.
export function fakeApi({ orgUnits, domains = [{ id: 3, name: 'example.org' }], aliases = [], fail = {} }) {
  const state = { aliases: [...aliases], nextId: 1000, requests: [] };
  const json = (status, body) =>
    Promise.resolve(new Response(body === undefined ? '' : JSON.stringify(body), { status }));

  const fetch = vi.fn((url, { method = 'GET', headers = {}, body } = {}) => {
    const data = body ? JSON.parse(body) : undefined;
    state.requests.push({ url, method, headers, data });
    const key = `${method} ${url}`;
    if (fail[key]) {
      return json(fail[key], { detail: 'failed' });
    }
    switch (key) {
      case 'GET /api/orgunits/':
        return json(200, orgUnits);
      case 'GET /api/domains/':
        return json(200, domains);
      case 'GET /api/aliases/':
        return json(200, orgUnits.length ? state.aliases : { result: 'No results' });
      case 'POST /api/aliases/': {
        const created = data.map((a) => ({ id: state.nextId++, ...a }));
        state.aliases.push(...created);
        return json(200, created);
      }
      case 'POST /api/aliases/delete/':
        state.aliases = state.aliases.filter(
          (a) => !data.some((d) => d.source === a.source && d.destination === a.destination)
        );
        return json(200, null);
      default:
        return json(404, { detail: 'Not found.' });
    }
  });
  vi.stubGlobal('fetch', fetch);
  return state;
}

export const ORG_UNITS = [
  { id: 1, name: 'KAK', prefixes: ['kak', 'bar'] },
  { id: 2, name: 'EDB', prefixes: ['edb'] }
];

export const ALIASES = [
  { id: 1, source: 'kak-styret@example.org', destination: 'kari@gmail.com' },
  { id: 2, source: 'kak-styret@example.org', destination: 'ola@gmail.com' },
  { id: 3, source: 'edb@example.org', destination: 'ninja@neuf.no' },
  { id: 4, source: 'bar@example.org', destination: 'bartender@gmail.com' }
];
