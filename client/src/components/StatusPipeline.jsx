const STAGES = ['NEW', 'CONTACTED', 'QUALIFIED', 'PROPOSAL', 'WON'];
const LABELS = { NEW: 'New', CONTACTED: 'Contacted', QUALIFIED: 'Qualified', PROPOSAL: 'Proposal', WON: 'Won', LOST: 'Lost' };
const COLORS = {
  NEW: 'var(--stage-new)',
  CONTACTED: 'var(--stage-contacted)',
  QUALIFIED: 'var(--stage-qualified)',
  PROPOSAL: 'var(--stage-proposal)',
  WON: 'var(--stage-won)',
  LOST: 'var(--stage-lost)',
};

export function statusColor(status) {
  return COLORS[status] || 'var(--text-dim)';
}
export function statusLabel(status) {
  return LABELS[status] || status;
}

export default function StatusPipeline({ status, onChange, editable }) {
  const isLost = status === 'LOST';
  const activeIndex = isLost ? -1 : STAGES.indexOf(status);

  return (
    <div className="pipeline">
      <div className="pipeline-track">
        {STAGES.map((stage, i) => {
          const reached = i <= activeIndex && !isLost;
          return (
            <button
              key={stage}
              type="button"
              disabled={!editable}
              className={`pipeline-stage ${reached ? 'reached' : ''} ${status === stage ? 'current' : ''}`}
              style={{ '--stage-color': COLORS[stage] }}
              onClick={() => editable && onChange(stage)}
              title={editable ? `Move to ${LABELS[stage]}` : LABELS[stage]}
            >
              <span className="dot" />
              <span className="label">{LABELS[stage]}</span>
            </button>
          );
        })}
      </div>
      <button
        type="button"
        disabled={!editable}
        className={`lost-pill ${isLost ? 'current' : ''}`}
        onClick={() => editable && onChange('LOST')}
      >
        Mark lost
      </button>
    </div>
  );
}
