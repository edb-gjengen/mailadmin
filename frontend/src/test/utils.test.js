import { describe, expect, it } from 'vitest';

import { getCookie, groupBy, parseEmails, prefixesRegExp } from '../utils';

describe('parseEmails', () => {
  it('finds addresses in pasted text, lowercased and once each', () => {
    const text = 'Kari <Kari@Gmail.com>; "Ola" ola@gmail.com,\nkari@gmail.com (dup)\tper@uio.no';
    expect(parseEmails(text)).toEqual(['kari@gmail.com', 'ola@gmail.com', 'per@uio.no']);
  });

  it('ignores words that are not addresses', () => {
    expect(parseEmails('hei, ikke@ en adresse @foo.no a@b')).toEqual([]);
  });

  it('is empty for no text', () => {
    expect(parseEmails('')).toEqual([]);
    expect(parseEmails(undefined)).toEqual([]);
  });
});

describe('prefixesRegExp', () => {
  it('matches a prefix followed by - or @, at the start, in any case', () => {
    const re = prefixesRegExp(['kak', 'bar']);
    expect(re.test('kak-styret@example.org')).toBe(true);
    expect(re.test('KAK@example.org')).toBe(true);
    expect(re.test('bar-x@example.org')).toBe(true);
    expect(re.test('kakao@example.org')).toBe(false);
    expect(re.test('xkak-y@example.org')).toBe(false);
  });

  it('takes prefixes literally', () => {
    const re = prefixesRegExp(['k.k']);
    expect(re.test('k.k-x@example.org')).toBe(true);
    expect(re.test('kak-x@example.org')).toBe(false);
  });

  it('is null without prefixes, so nothing is filtered by it', () => {
    expect(prefixesRegExp([])).toBeNull();
    expect(prefixesRegExp(['', null])).toBeNull();
  });
});

it('groupBy', () => {
  expect(
    groupBy(
      [
        { s: 'a', n: 1 },
        { s: 'b', n: 2 },
        { s: 'a', n: 3 }
      ],
      's'
    )
  ).toEqual({
    a: [
      { s: 'a', n: 1 },
      { s: 'a', n: 3 }
    ],
    b: [{ s: 'b', n: 2 }]
  });
});

it('getCookie', () => {
  document.cookie = 'other=1';
  document.cookie = 'csrftoken=abc%3D';
  expect(getCookie('csrftoken')).toBe('abc=');
  expect(getCookie('missing')).toBeNull();
});
