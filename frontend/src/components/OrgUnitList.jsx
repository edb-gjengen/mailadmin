import clsx from 'clsx';

export default function OrgUnitList({ query, onQuery, orgUnits, selected, onSelect }) {
  return (
    <div className="col-sm-4 sidebar">
      <input
        type="search"
        className="form-control search-field"
        placeholder="Søk i listene"
        aria-label="Søk i listene"
        value={query}
        onChange={(e) => onQuery(e.target.value)}
      />
      <nav className="orgunit-nav" aria-label="Foreninger/Utvalg">
        <h5>Foreninger/Utvalg</h5>
        <ul className="nav flex-column orgunit-list">
          <li className={clsx({ active: selected === null })}>
            <a
              href="/lists/"
              onClick={(e) => {
                e.preventDefault();
                onSelect(null);
              }}
            >
              Alle
            </a>
          </li>
          {orgUnits.map((ou) => (
            <li key={ou.id} className={clsx({ active: selected === ou.id })}>
              <a
                href={`/lists/?orgunit=${ou.id}`}
                onClick={(e) => {
                  e.preventDefault();
                  onSelect(ou.id);
                }}
              >
                {ou.name}
              </a>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
}
