import { useEffect, useState } from 'react';

import { api } from '../api';
import { groupBy, prefixesRegExp, setQueryString } from '../utils';
import AliasList from './AliasList';
import AliasListCreate from './AliasListCreate';
import OrgUnitList from './OrgUnitList';

function initialFilter() {
  const params = new URLSearchParams(window.location.search);
  return { query: params.get('q') || '', orgUnit: parseInt(params.get('orgunit'), 10) || null };
}

export default function MailAdmin() {
  const [filter, setFilter] = useState(initialFilter);
  const [data, setData] = useState({ status: 'loading' });

  useEffect(() => {
    let cancelled = false;
    Promise.all([api.orgUnits(), api.domains(), api.aliases()])
      .then(([orgUnits, domains, aliases]) => {
        if (!cancelled) {
          setData({ status: 'ready', orgUnits, domain: domains[0], aliases });
        }
      })
      .catch((error) => {
        console.error(error);
        if (!cancelled) {
          setData({ status: 'error' });
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (data.status === 'loading') {
    return (
      <div className="forwards-container">
        <i className="fa-solid fa-arrows-rotate fa-spin" aria-hidden="true" /> Laster...
      </div>
    );
  }
  if (data.status === 'error' || !data.domain) {
    return (
      <div className="alert alert-danger" role="alert">
        Kunne ikke hente listene. Prøv igjen litt senere.
      </div>
    );
  }
  if (data.orgUnits.length === 0) {
    return (
      <div className="alert alert-info" role="status">
        Du administrerer ingen e-postlister. Spør styret i foreningen din, eller EDB, om tilgang.
      </div>
    );
  }

  const { orgUnits, domain, aliases } = data;
  const addAliases = (created) => setData((d) => ({ ...d, aliases: [...d.aliases, ...created] }));
  const removeAliases = (ids) => setData((d) => ({ ...d, aliases: d.aliases.filter(({ id }) => !ids.includes(id)) }));

  const onQuery = (query) => {
    setFilter((f) => ({ ...f, query }));
    setQueryString(query ? { q: query } : null, { replace: true });
  };
  const onSelect = (orgUnit) => {
    setFilter({ query: '', orgUnit });
    setQueryString(orgUnit ? { orgunit: orgUnit } : null);
  };

  const q = filter.query.toLowerCase();
  const selected = orgUnits.find(({ id }) => id === filter.orgUnit);
  const listRegExp = selected && prefixesRegExp(selected.prefixes);
  const lists = groupBy(
    [...aliases].sort((a, b) => a.source.localeCompare(b.source)),
    'source'
  );
  const shown = Object.entries(lists).filter(
    ([list, members]) =>
      (!q || members.some((alias) => alias.destination.toLowerCase().includes(q))) &&
      (!listRegExp || listRegExp.test(list))
  );

  return (
    <>
      <OrgUnitList
        query={filter.query}
        onQuery={onQuery}
        orgUnits={orgUnits}
        selected={selected ? selected.id : null}
        onSelect={onSelect}
      />
      <div className="col-sm-8">
        <AliasListCreate lists={lists} orgUnits={orgUnits} domain={domain} onAdded={addAliases} />
        <div className="forwards-container">
          {shown.map(([list, members]) => (
            <AliasList
              key={list}
              list={list}
              aliases={members}
              domain={domain}
              query={filter.query}
              onAdded={addAliases}
              onDeleted={removeAliases}
            />
          ))}
        </div>
      </div>
    </>
  );
}
