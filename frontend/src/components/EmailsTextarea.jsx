import { useState } from 'react';

import { api } from '../api';
import { parseEmails } from '../utils';
import { useNotify } from './Notifications';

// Adds the addresses pasted into it to the list `source`; `isNew` when the list does not
// exist yet, which only changes the wording.
export default function EmailsTextarea({ source, domainId, isNew = false, disabled = false, onAdded }) {
  const notify = useNotify();
  const [text, setText] = useState('');
  const [saving, setSaving] = useState(false);
  const emails = parseEmails(text);

  const add = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const created = await api.createAliases(emails.map((destination) => ({ source, destination, domain: domainId })));
      setText('');
      onAdded(created);
      notify(
        `${source} ${isNew ? 'opprettet' : 'oppdatert'}`,
        `${created.map((alias) => alias.destination).join('\n')} lagt til.`
      );
    } catch (err) {
      notify('Feil', `Kunne ikke legge til e-poster til liste ${source}`, 'error');
      console.error(err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <h5>
        E-poster {emails.length > 0 && <span className="badge text-bg-secondary email-counter">{emails.length}</span>}
      </h5>
      <textarea
        className="form-control"
        aria-label={`E-poster til ${source}`}
        placeholder="asdf@studentersamfundet.no, qwerty@studentersamfundet.no f.eks. Klipp og lim så mye du orker"
        rows="4"
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <div className="text-end">
        <button
          type="button"
          className="btn btn-primary btn-add-list"
          onClick={add}
          disabled={disabled || saving || emails.length === 0}
        >
          <i className="fa-solid fa-plus" aria-hidden="true" /> {isNew ? 'Opprett liste' : 'Legg til'}
        </button>
      </div>
    </>
  );
}
