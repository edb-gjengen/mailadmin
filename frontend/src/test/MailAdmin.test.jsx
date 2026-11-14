import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';

import App from '../App';
import { ALIASES, ORG_UNITS, fakeApi } from './fakeApi';

const listNames = () => Array.from(document.querySelectorAll('[data-list]')).map((el) => el.dataset.list);
const list = (name) => document.querySelector(`[data-list="${name}"]`);

async function renderApp(options = {}) {
  const api = fakeApi({ orgUnits: ORG_UNITS, aliases: ALIASES, ...options });
  render(<App />);
  await screen.findByRole('searchbox');
  return api;
}

describe('the lists', () => {
  it('shows each list once, sorted, with its members and count', async () => {
    await renderApp();
    expect(listNames()).toEqual(['bar@example.org', 'edb@example.org', 'kak-styret@example.org']);
    const kak = within(list('kak-styret@example.org'));
    expect(kak.getByText('kari@gmail.com')).toBeInTheDocument();
    expect(kak.getByText('ola@gmail.com')).toBeInTheDocument();
    expect(kak.getByText('2')).toHaveClass('badge-list-total');
  });

  it('asks for org units, domains and aliases', async () => {
    const api = await renderApp();
    expect(api.requests.map((r) => `${r.method} ${r.url}`).sort()).toEqual([
      'GET /api/aliases/',
      'GET /api/domains/',
      'GET /api/orgunits/'
    ]);
  });

  it('filters by org unit and puts it in the address', async () => {
    const user = userEvent.setup();
    await renderApp();
    await user.click(screen.getByRole('link', { name: 'KAK' }));
    expect(listNames()).toEqual(['bar@example.org', 'kak-styret@example.org']);
    expect(window.location.search).toBe('?orgunit=1');
    await user.click(screen.getByRole('link', { name: 'Alle' }));
    expect(listNames()).toHaveLength(3);
    expect(window.location.search).toBe('');
  });

  it('starts from the org unit in the address', async () => {
    window.history.replaceState(null, '', '/lists/?orgunit=2');
    await renderApp();
    expect(listNames()).toEqual(['edb@example.org']);
  });

  it('searches members, highlights the matches and puts the search in the address', async () => {
    const user = userEvent.setup();
    await renderApp();
    await user.type(screen.getByRole('searchbox'), 'OLA@');
    expect(listNames()).toEqual(['kak-styret@example.org']);
    expect(screen.getByText('ola@gmail.com').closest('tr')).toHaveClass('table-success');
    expect(screen.getByText('kari@gmail.com').closest('tr')).not.toHaveClass('table-success');
    expect(window.location.search).toBe('?q=OLA%40');
  });

  it('starts from the search in the address', async () => {
    window.history.replaceState(null, '', '/lists/?q=ninja');
    await renderApp();
    expect(screen.getByRole('searchbox')).toHaveValue('ninja');
    expect(listNames()).toEqual(['edb@example.org']);
  });
});

describe('creating a list', () => {
  it('posts the addresses to the new list with the CSRF token, and shows it', async () => {
    document.cookie = 'csrftoken=tok123';
    const user = userEvent.setup();
    const api = await renderApp();
    await user.click(screen.getByRole('button', { name: /Opprett ny liste/ }));
    await user.selectOptions(screen.getByRole('combobox', { name: 'Prefiks' }), 'kak');
    await user.type(screen.getByRole('textbox', { name: 'Navn på listen' }), 'web');
    expect(screen.getByText('kak-web@example.org')).toBeInTheDocument();
    expect(screen.getByText('Ny')).toBeInTheDocument();
    await user.type(screen.getByRole('textbox', { name: /E-poster til kak-web/ }), 'A@b.no, c@d.no a@b.no');
    await user.click(screen.getByRole('button', { name: /Opprett liste/ }));

    const post = api.requests.find((r) => r.method === 'POST');
    expect(post.url).toBe('/api/aliases/');
    expect(post.headers['X-CSRFToken']).toBe('tok123');
    expect(post.data).toEqual([
      { source: 'kak-web@example.org', destination: 'a@b.no', domain: 3 },
      { source: 'kak-web@example.org', destination: 'c@d.no', domain: 3 }
    ]);
    await waitFor(() => expect(listNames()).toContain('kak-web@example.org'));
    expect(await screen.findByText('kak-web@example.org opprettet')).toBeInTheDocument();
    expect(screen.getByRole('textbox', { name: 'Navn på listen' })).toHaveValue('');
  });

  it('calls an existing name an existing list, and adds to it', async () => {
    const user = userEvent.setup();
    await renderApp();
    await user.click(screen.getByRole('button', { name: /Opprett ny liste/ }));
    await user.selectOptions(screen.getByRole('combobox', { name: 'Prefiks' }), 'kak');
    await user.type(screen.getByRole('textbox', { name: 'Navn på listen' }), 'styret');
    expect(screen.getByText('Eksisterende')).toBeInTheDocument();
    expect(screen.queryByText('Ny')).not.toBeInTheDocument();
    await user.type(screen.getByRole('textbox', { name: /E-poster til kak-styret/ }), 'per@uio.no');
    await user.click(screen.getByRole('button', { name: /Legg til/ }));
    expect(await screen.findByText('kak-styret@example.org oppdatert')).toBeInTheDocument();
    expect(within(list('kak-styret@example.org')).getByText('per@uio.no')).toBeInTheDocument();
  });

  it('offers only the prefixes of the org units, sorted', async () => {
    await renderApp();
    const options = within(screen.getByRole('combobox', { name: 'Prefiks' })).getAllByRole('option');
    expect(options.map((o) => o.value)).toEqual(['bar', 'edb', 'kak']);
  });

  it('cannot be sent without a name or without addresses', async () => {
    const user = userEvent.setup();
    await renderApp();
    await user.click(screen.getByRole('button', { name: /Opprett ny liste/ }));
    const send = screen.getByRole('button', { name: /Opprett liste/ });
    await user.type(screen.getByRole('textbox', { name: /E-poster til/ }), 'a@b.no');
    expect(send).toBeDisabled();
    await user.type(screen.getByRole('textbox', { name: 'Navn på listen' }), 'x');
    expect(send).toBeEnabled();
    await user.clear(screen.getByRole('textbox', { name: /E-poster til/ }));
    expect(send).toBeDisabled();
  });

  it('says so when the server refuses, and keeps the addresses', async () => {
    const user = userEvent.setup();
    await renderApp({ fail: { 'POST /api/aliases/': 403 } });
    await user.click(screen.getByRole('button', { name: /Opprett ny liste/ }));
    await user.type(screen.getByRole('textbox', { name: 'Navn på listen' }), 'x');
    await user.type(screen.getByRole('textbox', { name: /E-poster til/ }), 'a@b.no');
    await user.click(screen.getByRole('button', { name: /Opprett liste/ }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Kunne ikke legge til e-poster til liste bar-x@example.org'
    );
    expect(screen.getByRole('textbox', { name: /E-poster til/ })).toHaveValue('a@b.no');
  });
});

describe('an existing list', () => {
  it('adds addresses from its own form', async () => {
    const user = userEvent.setup();
    const api = await renderApp();
    const edb = within(list('edb@example.org'));
    await user.click(edb.getByRole('link', { name: /Legg til/ }));
    await user.type(edb.getByRole('textbox'), 'new@neuf.no');
    await user.click(edb.getByRole('button', { name: /Legg til/ }));
    expect(api.requests.at(-1).data).toEqual([{ source: 'edb@example.org', destination: 'new@neuf.no', domain: 3 }]);
    expect(await edb.findByText('new@neuf.no')).toBeInTheDocument();
  });

  it('deletes the members ticked', async () => {
    const user = userEvent.setup();
    const api = await renderApp();
    const kak = within(list('kak-styret@example.org'));
    expect(kak.queryByRole('link', { name: /Slett/ })).not.toBeInTheDocument();
    await user.click(kak.getByRole('checkbox', { name: /ola@gmail.com/ }));
    expect(screen.getByText('ola@gmail.com').closest('tr')).toHaveClass('table-danger');
    await user.click(kak.getByRole('link', { name: /Slett/ }));

    const post = api.requests.at(-1);
    expect(post.url).toBe('/api/aliases/delete/');
    expect(post.data).toEqual([{ source: 'kak-styret@example.org', destination: 'ola@gmail.com', domain: 3 }]);
    await waitFor(() => expect(screen.queryByText('ola@gmail.com')).not.toBeInTheDocument());
    expect(kak.getByText('kari@gmail.com')).toBeInTheDocument();
    expect(await screen.findByText('Slettet e-poster')).toBeInTheDocument();
  });

  it('keeps the members when the delete fails', async () => {
    const user = userEvent.setup();
    await renderApp({ fail: { 'POST /api/aliases/delete/': 503 } });
    const kak = within(list('kak-styret@example.org'));
    await user.click(kak.getByRole('checkbox', { name: /ola@gmail.com/ }));
    await user.click(kak.getByRole('link', { name: /Slett/ }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Kunne ikke slette e-poster fra kak-styret@example.org');
    expect(kak.getByText('ola@gmail.com')).toBeInTheDocument();
  });
});

describe('without lists to show', () => {
  it('tells a user without org units to ask for access', async () => {
    fakeApi({ orgUnits: [] });
    render(<App />);
    expect(await screen.findByRole('status')).toHaveTextContent('Du administrerer ingen e-postlister');
  });

  it('says so when the lists cannot be loaded', async () => {
    fakeApi({ orgUnits: ORG_UNITS, fail: { 'GET /api/aliases/': 503 } });
    render(<App />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Kunne ikke hente listene');
  });
});
