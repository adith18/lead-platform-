import { useEffect, useState, useCallback } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import StatusPipeline from '../components/StatusPipeline';

export default function LeadDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { isAdmin, user } = useAuth();
  const [lead, setLead] = useState(null);
  const [users, setUsers] = useState([]);
  const [noteBody, setNoteBody] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api.getLead(id).then(setLead).catch(() => setError('Lead not found.'));
  }, [id]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { if (isAdmin) api.users().then(setUsers).catch(() => {}); }, [isAdmin]);

  const canEdit = lead && (isAdmin || lead.assigned_to?.id === user?.id);

  const changeStatus = async (newStatus) => {
    setBusy(true);
    setError('');
    try {
      const updated = await api.updateLead(id, { status: newStatus });
      setLead(updated);
    } catch (err) {
      setError('Could not update status.');
    } finally {
      setBusy(false);
    }
  };

  const changeAssignee = async (userId) => {
    setBusy(true);
    setError('');
    try {
      const updated = await api.updateLead(id, { assigned_to_id: userId || null });
      setLead(updated);
    } catch (err) {
      setError('Could not update assignment.');
    } finally {
      setBusy(false);
    }
  };

  const submitNote = async (e) => {
    e.preventDefault();
    if (!noteBody.trim()) return;
    setBusy(true);
    setError('');
    try {
      await api.addNote(id, noteBody.trim());
      setNoteBody('');
      load();
    } catch (err) {
      setError('Could not add note — this lead may not be assigned to you.');
    } finally {
      setBusy(false);
    }
  };

  const removeLead = async () => {
    if (!window.confirm('Delete this lead permanently? This cannot be undone.')) return;
    await api.deleteLead(id);
    navigate('/app');
  };

  if (error && !lead) return <div className="empty-state">{error}</div>;
  if (!lead) return <div className="empty-state">Loading…</div>;

  return (
    <>
      <Link className="back-link" to="/app">← Back to leads</Link>
      <div className="page-header">
        <h1>{lead.name}</h1>
        {isAdmin && <button className="btn btn-danger btn-sm" onClick={removeLead}>Delete lead</button>}
      </div>

      {error && <div className="form-error-banner">{error}</div>}

      <div className="card">
        <h2>Pipeline stage</h2>
        <StatusPipeline status={lead.status} onChange={changeStatus} editable={canEdit && !busy} />
        {!canEdit && <p style={{ color: 'var(--text-dim)', fontSize: 13, marginTop: 10 }}>
          Only the assigned member or an admin can move this lead.
        </p>}
      </div>

      <div className="detail-grid">
        <div>
          <div className="card">
            <h2>Notes</h2>
            {lead.notes.length === 0 && <p style={{ color: 'var(--text-dim)', fontSize: 14 }}>No notes yet.</p>}
            {lead.notes.map((n) => (
              <div className="note-item" key={n.id}>
                <div className="meta">{n.author.username} · {new Date(n.created_at).toLocaleString()}</div>
                <div>{n.body}</div>
              </div>
            ))}
            {canEdit && (
              <form onSubmit={submitNote} style={{ marginTop: 16 }}>
                <div className="field">
                  <textarea
                    rows={3}
                    placeholder="Add a note about this lead…"
                    value={noteBody}
                    onChange={(e) => setNoteBody(e.target.value)}
                  />
                </div>
                <button className="btn btn-sm" type="submit" disabled={busy}>Add note</button>
              </form>
            )}
          </div>

          <div className="card">
            <h2>Activity trail</h2>
            {lead.activities.map((a) => (
              <div className="activity-item" key={a.id}>
                <span className="time">{new Date(a.created_at).toLocaleString()}</span>
                <span>
                  <strong>{a.actor ? a.actor.username : 'Public form'}</strong> — {a.action.replace('_', ' ')}
                  {a.detail ? `: ${a.detail}` : ''}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div>
          <div className="card">
            <h2>Details</h2>
            <div className="lead-meta-row"><span className="k">Email</span><span>{lead.email}</span></div>
            <div className="lead-meta-row"><span className="k">Phone</span><span>{lead.phone || '—'}</span></div>
            <div className="lead-meta-row"><span className="k">Company</span><span>{lead.company || '—'}</span></div>
            <div className="lead-meta-row"><span className="k">Source</span><span>{lead.source}</span></div>
            <div className="lead-meta-row"><span className="k">Created</span><span>{new Date(lead.created_at).toLocaleString()}</span></div>
            {lead.message && <div className="lead-meta-row"><span className="k">Message</span><span style={{ maxWidth: 220, textAlign: 'right' }}>{lead.message}</span></div>}
          </div>

          <div className="card">
            <h2>Assignment</h2>
            {isAdmin ? (
              <div className="assign-row">
                <select
                  value={lead.assigned_to?.id || ''}
                  onChange={(e) => changeAssignee(e.target.value)}
                  disabled={busy}
                >
                  <option value="">Unassigned</option>
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>{u.username} ({u.role})</option>
                  ))}
                </select>
              </div>
            ) : (
              <p style={{ fontSize: 14 }}>{lead.assigned_to ? lead.assigned_to.username : 'Unassigned'}</p>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
