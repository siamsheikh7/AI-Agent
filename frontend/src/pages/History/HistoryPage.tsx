import { useMemo, useState } from 'react';
import { Activity, CalendarDays, Search, ShieldCheck, Stethoscope, X } from 'lucide-react';
import { DemoBanner, EmptyState, PageHeader } from '../../components/common/PageHeader';

const records = [
  { id: 'DEMO-P1048', date: 'Nov 21, 2026', prediction: 'CKD indicated', probability: '78.2%', status: 'Completed' },
  { id: 'DEMO-P1045', date: 'Nov 19, 2026', prediction: 'Not indicated', probability: '12.6%', status: 'Completed' },
  { id: 'DEMO-P1042', date: 'Nov 16, 2026', prediction: 'Needs review', probability: '51.4%', status: 'Completed' },
  { id: 'DEMO-P1038', date: 'Nov 12, 2026', prediction: 'CKD indicated', probability: '86.1%', status: 'Completed' },
  { id: 'DEMO-P1034', date: 'Nov 09, 2026', prediction: 'Not indicated', probability: '8.7%', status: 'Completed' },
  { id: 'DEMO-P1029', date: 'Nov 04, 2026', prediction: 'Needs review', probability: '48.9%', status: 'Completed' },
  { id: 'DEMO-P1022', date: 'Oct 28, 2026', prediction: 'CKD indicated', probability: '91.2%', status: 'Completed' },
  { id: 'DEMO-P1017', date: 'Oct 20, 2026', prediction: 'Not indicated', probability: '16.5%', status: 'Completed' },
];

function HistoryPage() {
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState('All results');
  const [range, setRange] = useState('All time');
  const [selected, setSelected] = useState<(typeof records)[number] | null>(null);
  const [page, setPage] = useState(0);
  const filtered = useMemo(() => records.filter((record) =>
    (filter === 'All results' || record.prediction === filter) &&
    (range === 'All time' || (range === 'Last 7 days' ? ['Nov 21, 2026', 'Nov 19, 2026', 'Nov 16, 2026'].includes(record.date) : !record.date.startsWith('Oct'))) &&
    record.id.toLowerCase().includes(query.toLowerCase())), [filter, query, range]);
  const pageSize = 6;

  return (
    <div className="page-stack">
      <PageHeader title="Prediction history" description="Review sample screening records from a non-patient demonstration dataset." action={<DemoBanner>Demo records · Not linked to live predictions</DemoBanner>} />
      <div className="notice prediction-notice"><ShieldCheck size={16} /><span>These records are illustrative demo data. They are not real patient information and do not represent clinical outcomes.</span></div>
      <section className="card history-card">
        <div className="card-header"><div><h3 className="section-title">Prediction records</h3><p className="section-subtitle">Identifiers are synthetic and contain no patient information.</p></div><span className="document-count">{filtered.length} records</span></div>
        <div className="table-tools history-tools"><label className="table-search"><Search size={15} strokeWidth={1.5} /><input value={query} onChange={(event) => { setQuery(event.target.value); setPage(0); }} placeholder="Search record ID" aria-label="Search history records" /></label>
          <label className="select-with-icon"><Activity size={14} /><select aria-label="Filter prediction result" value={filter} onChange={(event) => { setFilter(event.target.value); setPage(0); }}><option>All results</option><option>CKD indicated</option><option>Not indicated</option><option>Needs review</option></select></label>
          <label className="select-with-icon"><CalendarDays size={14} /><select aria-label="Filter date range" value={range} onChange={(event) => { setRange(event.target.value); setPage(0); }}><option>All time</option><option>Last 7 days</option><option>Last 30 days</option></select></label>
        </div>
        <div className="table-wrap"><table className="data-table"><thead><tr><th>Record ID</th><th>Date</th><th>Demo result</th><th>CKD probability</th><th>Status</th><th>Details</th></tr></thead><tbody>
          {filtered.slice(page * pageSize, (page + 1) * pageSize).map((record) => <tr key={record.id}><td className="mono">{record.id}</td><td>{record.date}</td><td><span className={`result-indicator ${record.prediction === 'CKD indicated' ? 'red' : record.prediction === 'Needs review' ? 'amber' : 'green'}`}><span />{record.prediction}</span></td><td>{record.probability}</td><td><span className="pill pill-green"><span className="pill-dot" />{record.status}</span></td><td><button className="table-action" onClick={() => setSelected(record)}>View record</button></td></tr>)}
        </tbody></table>{!filtered.length && <EmptyState title="No matching records" description="Update the search or filters to see demo records." />}</div>
        <div className="pagination"><span>Showing {filtered.length ? page * pageSize + 1 : 0}–{Math.min((page + 1) * pageSize, filtered.length)} of {filtered.length} records</span><div className="pagination-controls"><button className="btn page-btn" aria-label="Previous page" disabled={page === 0} onClick={() => setPage((value) => value - 1)}>‹</button><span className="page-number">{page + 1} / {Math.max(1, Math.ceil(filtered.length / pageSize))}</span><button className="btn page-btn" aria-label="Next page" disabled={(page + 1) * pageSize >= filtered.length} onClick={() => setPage((value) => value + 1)}>›</button></div></div>
      </section>
      {selected && <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setSelected(null); }}><section className="modal" role="dialog" aria-modal="true" aria-labelledby="history-detail-title">
        <div className="modal-head"><div><h3 id="history-detail-title">Prediction record</h3><p className="section-subtitle">{selected.id} · Illustrative demo entry</p></div><button className="icon-button" aria-label="Close prediction details" onClick={() => setSelected(null)}><X size={17} /></button></div>
        <div className="history-detail-result"><span className="result-placeholder-icon"><Stethoscope size={21} /></span><div><strong>{selected.prediction}</strong><span>Sample CKD probability: {selected.probability}</span></div></div>
        <div className="document-detail-list"><div><span>Created</span><strong>{selected.date}</strong></div><div><span>Status</span><strong>{selected.status}</strong></div><div><span>Record type</span><strong>Demo only</strong></div></div>
        <div className="notice"><ShieldCheck size={15} /><span>Demonstration only. Not a diagnosis or a real patient record.</span></div><div className="modal-actions"><button className="btn" onClick={() => setSelected(null)}>Close</button></div>
      </section></div>}
    </div>
  );
}

export default HistoryPage;
