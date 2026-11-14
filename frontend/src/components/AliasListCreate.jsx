import { useState } from 'react';
import clsx from 'clsx';

import EmailsTextarea from './EmailsTextarea';

export default function AliasListCreate({ domain, lists, orgUnits, onAdded }) {
  const prefixes = orgUnits.flatMap((ou) => ou.prefixes).sort();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState('');
  const [prefix, setPrefix] = useState(prefixes[0]);

  const listName = `${prefix}-${name}@${domain.name}`;
  const exists = listName in lists;

  return (
    <div className="new-list-container">
      <button type="button" className="btn btn-outline-primary new-list-btn" onClick={() => setOpen(!open)}>
        <i className="fa-solid fa-plus" aria-hidden="true" /> Opprett ny liste
      </button>
      <div className={clsx('new-list card', { visible: open })}>
        <div className="card-header">
          <i className="fa-solid fa-rectangle-list icon-faded" aria-hidden="true" />
          {name ? listName : 'Ny liste'} {name && !exists && <span className="badge text-bg-success">Ny</span>}
          {name && exists && <span className="badge text-bg-info">Eksisterende</span>}
        </div>
        <div className="card-body">
          <div className="new-list-name input-group">
            <select
              className="form-select prefix-select"
              aria-label="Prefiks"
              value={prefix}
              onChange={(e) => setPrefix(e.target.value)}
            >
              {prefixes.map((p) => (
                <option key={p} value={p}>
                  {p}-
                </option>
              ))}
            </select>
            <input
              type="text"
              className="form-control"
              aria-label="Navn på listen"
              value={name}
              onChange={(e) => setName(e.target.value.trim())}
            />
            <span className="input-group-text">@{domain.name}</span>
          </div>
          <EmailsTextarea
            source={listName}
            domainId={domain.id}
            isNew={!exists}
            disabled={!name}
            onAdded={(created) => {
              setName('');
              onAdded(created);
            }}
          />
        </div>
      </div>
    </div>
  );
}
