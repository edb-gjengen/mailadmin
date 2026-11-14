import { createContext, useCallback, useContext, useState } from 'react';
import clsx from 'clsx';

const NotifyContext = createContext(() => {});

export const useNotify = () => useContext(NotifyContext);

const DELAY = 3000;
let nextId = 1;

// Bootstrap's toasts, shown and hidden by React instead of Bootstrap's JavaScript
export function Notifications({ children }) {
  const [toasts, setToasts] = useState([]);

  const notify = useCallback((title, text, type = 'success') => {
    const id = nextId++;
    setToasts((current) => [...current, { id, title, text, type }]);
    setTimeout(() => setToasts((current) => current.filter((t) => t.id !== id)), DELAY);
  }, []);

  return (
    <NotifyContext.Provider value={notify}>
      {children}
      <div className="toast-container position-fixed top-0 end-0 p-3">
        {toasts.map(({ id, title, text, type }) => (
          <div
            key={id}
            className={clsx('toast show', type === 'error' ? 'text-bg-danger' : 'text-bg-success')}
            role={type === 'error' ? 'alert' : 'status'}
          >
            <div className="toast-body">
              <strong className="d-block">{title}</strong>
              <span className="notification-text">{text}</span>
            </div>
          </div>
        ))}
      </div>
    </NotifyContext.Provider>
  );
}
