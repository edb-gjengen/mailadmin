// Splits pasted text into lowercased, de-duplicated email addresses
export function parseEmails(text) {
  if (!text) {
    return [];
  }
  const words = text.split(/[\s;"',:()<>[\]\\]+/);
  const re =
    /^(([^<>()[\]\\.,;:\s@"]+(\.[^<>()[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/;
  const emails = words.filter((word) => re.test(word)).map((word) => word.toLowerCase());
  return [...new Set(emails)];
}

function escapeRegExp(text) {
  return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// The addresses an org unit owns, as the server's PrefixQueryset.as_regex() matches them
export function prefixesRegExp(prefixes) {
  const alternatives = prefixes.filter(Boolean).flatMap((p) => [`^${escapeRegExp(p)}-`, `^${escapeRegExp(p)}@`]);
  return alternatives.length ? new RegExp(alternatives.join('|'), 'i') : null;
}

export function groupBy(items, key) {
  return items.reduce((groups, item) => {
    (groups[item[key]] ||= []).push(item);
    return groups;
  }, {});
}

// `replace` for a change made while typing, so each key press is not a history entry
export function setQueryString(params, { replace = false } = {}) {
  const qs = params ? `?${new URLSearchParams(params)}` : '';
  window.history[replace ? 'replaceState' : 'pushState'](null, '', `/lists/${qs}`);
}

export function getCookie(name) {
  const prefix = `${name}=`;
  const cookie = document.cookie
    .split(';')
    .map((c) => c.trim())
    .find((c) => c.startsWith(prefix));
  return cookie ? decodeURIComponent(cookie.slice(prefix.length)) : null;
}
