import { useState } from 'react';
import clsx from 'clsx';

import { api } from '../api';
import EmailsTextarea from './EmailsTextarea';
import { useNotify } from './Notifications';

export default function AliasList({ list, aliases, domain, query, onAdded, onDeleted }) {
  const notify = useNotify();
  const [adding, setAdding] = useState(false);
  const [selected, setSelected] = useState([]);
  const q = query.toLowerCase();

  const toggle = (alias, checked) =>
    setSelected((current) => (checked ? [...current, alias] : current.filter(({ id }) => id !== alias.id)));

  const remove = async (e) => {
    e.preventDefault();
    try {
      await api.deleteAliases(selected.map(({ source, destination }) => ({ source, destination, domain: domain.id })));
      onDeleted(selected.map(({ id }) => id));
      notify('Slettet e-poster', `${selected.map((alias) => alias.destination).join('\n')} slettet.`);
      setSelected([]);
    } catch (err) {
      notify('Feil', `Kunne ikke slette e-poster fra ${list}`, 'error');
      console.error(err);
    }
  };

  return (
    <div className="card mb-3" data-list={list}>
      <div className="card-header">
        <i className="fa-solid fa-rectangle-list icon-faded" aria-hidden="true" />
        {list}
        <span className="badge text-bg-secondary badge-list-total">{aliases.length}</span>
      </div>
      <table className="table table-striped table-hover table-sm">
        <tbody>
          {aliases.map((alias) => {
            const checked = selected.some(({ id }) => id === alias.id);
            return (
              <tr
                key={alias.id}
                className={clsx({
                  'table-danger': checked,
                  'table-success': q && alias.destination.toLowerCase().includes(q)
                })}
              >
                <td>{alias.destination}</td>
                <td className="del-cell">
                  <input
                    type="checkbox"
                    className="form-check-input"
                    aria-label={`Velg ${alias.destination} for sletting`}
                    checked={checked}
                    onChange={(e) => toggle(alias, e.target.checked)}
                  />
                </td>
              </tr>
            );
          })}
          <tr className="action-row">
            <td>
              <a
                href="#"
                className="link-add"
                onClick={(e) => {
                  e.preventDefault();
                  setAdding(!adding);
                }}
              >
                <i className="fa-solid fa-plus" aria-hidden="true" /> Legg til
              </a>
            </td>
            <td>
              {selected.length > 0 && (
                <a href="#" className="link-del" onClick={remove}>
                  <i className="fa-solid fa-trash" aria-hidden="true" />
                  &nbsp;Slett
                </a>
              )}
            </td>
          </tr>
          {adding && (
            <tr className="textarea-row">
              <td colSpan="2">
                <EmailsTextarea source={list} domainId={domain.id} onAdded={onAdded} />
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
