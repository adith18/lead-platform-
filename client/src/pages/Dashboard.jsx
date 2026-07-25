import { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api';
import { statusColor, statusLabel } from '../components/StatusPipeline';

const STATUSES = ['NEW', 'CONTACTED', 'QUALIFIED', 'PROPOSAL', 'WON', 'LOST'];

export default function Dashboard() {
  const navigate = useNavigate();
  const [data, setData] = useState({ count: 0, results: [], next: null, previous: null });
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [error, setError] = useState('');

  const load = useCallback(() => {
    setLoading(true);
    setError('');
    api.listLeads({ search, status, page })
      .then(setData)
      .catch(() => setError('Could not load leads.'))
      .finally(() => setLoading(false));
  }, [search, status, page]);

  useEffect(() => { load(); }, [load]);

  const pageSize = 10;
  const totalPages = Math.max(1, Math.ceil(data.count / pageSize));

  return (
    <>
      <div className="page-header">
        <h1>Leads <span className="count">{data.count} total</span></h1>
      </div>

      <div className="filters-bar">
        <input
          type="search"
          placeholder="Search name, email, company…"
          value={search}
          onChange={(e) => { setPage(1); setSearch(e.target.value); }}
        />
        <select value={status} onChange={(e) => { setPage(1); setStatus(e.target.value); }}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s} value={s}>{statusLabel(s)}</option>)}
        </select>
      </div>

      {error && <div className="form-error-banner">{error}</div>}

      {!loading && data.results.length === 0 ? (
        <div className="empty-state">No leads match these filters yet.</div>
      ) : (
        <table className="lead-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Company</th>
              <th>Status</th>
              <th>Assigned to</th>
              <th>Created</th>
            </tr>
          </thead>
          <tbody>
            {data.results.map((lead) => (
              <tr key={lead.id} onClick={() => navigate(`/app/leads/${lead.id}`)}>
                <td>
                  <div>{lead.name}</div>
                  <div style={{ color: 'var(--text-dim)', fontSize: 12.5 }}>{lead.email}</div>
                </td>
                <td>{lead.company || '—'}</td>
                <td>
                  <span className="status-chip" style={{ '--chip-color': statusColor(lead.status) }}>
                    <span className="dot" />{statusLabel(lead.status)}
                  </span>
                </td>
                <td>{lead.assigned_to ? lead.assigned_to.username : '—'}</td>
                <td className="mono" style={{ fontSize: 12.5, color: 'var(--text-dim)' }}>
                  {new Date(lead.created_at).toLocaleDateString()}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {data.count > pageSize && (
        <div className="pagination">
          <button className="btn btn-ghost btn-sm" disabled={!data.previous} onClick={() => setPage((p) => p - 1)}>Prev</button>
          <span>Page {page} of {totalPages}</span>
          <button className="btn btn-ghost btn-sm" disabled={!data.next} onClick={() => setPage((p) => p + 1)}>Next</button>
        </div>
      )}
    </>
  );
}
