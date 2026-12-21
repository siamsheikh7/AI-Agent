import { useMemo, useState } from 'react';
import { ArrowDownToLine, FileText, Plus, Search, X } from 'lucide-react';
import { DemoBanner, EmptyState, PageHeader } from '../../components/common/PageHeader';

type Report = { id: string; title: string; type: string; date: string; status: 'Ready' | 'Processing' | 'Draft' };
const initialReports: Report[] = [
  { id: 'DEMO-R096', title: 'CKD guideline evidence overview', type: 'Evidence summary', date: 'Nov 20, 2026', status: 'Ready' },
  { id: 'DEMO-R095', title: 'Albuminuria research notes', type: 'Research notes', date: 'Nov 18, 2026', status: 'Ready' },
  { id: 'DEMO-R094', title: 'Screening workflow review', type: 'Workflow review', date: 'Nov 14, 2026', status: 'Processing' },
];

function ReportsPage() {
  const [reports, setReports] = useState(initialReports);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('All statuses');
  const [selected, setSelected] = useState<Report | null>(null);
  const [draftTitle, setDraftTitle] = useState('');
  const [notice, setNotice] = useState('');
  const filtered = useMemo(() => reports.filter((report) =>
    (statusFilter === 'All statuses' || report.status === statusFilter) &&
    `${report.title} ${report.id} ${report.type}`.toLowerCase().includes(search.toLowerCase())), [reports, search, statusFilter]);

  function createDraft() {
    const title = draftTitle.trim();
    if (!title) { setNotice('Enter a title to create a local demo draft.'); return; }
    const report: Report = { id: `DEMO-R${String(97 + reports.length - initialReports.length).padStart(3, '0')}`, title, type: 'Research report', date: new Date().toLocaleDateString('en-US', { month: 'short', day: '2-digit', year: 'numeric' }), status: 'Draft' };
    setReports((current) => [report, ...current]);
    setSelected(report);
    setDraftTitle('');
    setNotice('Demo draft created locally. Report content requires backend integration.');
  }

  return (
    <div className="page-stack">
      <PageHeader title="Research reports" description="Review sample report entries and create local demo drafts." action={<DemoBanner>Demo list · No report API connected</DemoBanner>} />
      <div className="notice knowledge-notice"><FileText size={16} /><span>Report records and draft creation are local demonstrations. No report-generation or storage endpoint is currently available.</span></div>
      <section className="card reports-card">
        <div className="card-header"><div><h3 className="section-title">Your reports</h3><p className="section-subtitle">Sample entries only · No live report status available</p></div><span className="document-count">{filtered.length} reports</span></div>
        <div className="report-create-row"><div><strong>Create a research report draft</strong><span>Creates a temporary demo entry in this browser session.</span></div><div className="report-create-form"><label className="sr-only" htmlFor="draft-title">Demo report title</label><input id="draft-title" className="input" placeholder="Report title" value={draftTitle} onChange={(event) => { setDraftTitle(event.target.value); setNotice(''); }} /><button className="btn btn-primary" onClick={createDraft}><Plus size={15} strokeWidth={1.5} /> Create demo draft</button></div></div>
        {notice && <p className="inline-success" role="status">{notice}</p>}
        <div className="table-tools"><label className="table-search"><Search size={15} strokeWidth={1.5} /><input placeholder="Search reports" value={search} onChange={(event) => setSearch(event.target.value)} aria-label="Search reports" /></label><select className="select compact-select" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} aria-label="Filter report status"><option>All statuses</option><option>Ready</option><option>Processing</option><option>Draft</option></select></div>
        <div className="table-wrap"><table className="data-table"><thead><tr><th>Report</th><th>Type</th><th>Created</th><th>Status</th><th>Action</th></tr></thead><tbody>
          {filtered.map((report) => <tr key={report.id}><td><span className="report-name"><span className="report-file-icon"><FileText size={15} /></span><span><strong>{report.title}</strong><small>{report.id}</small></span></span></td><td>{report.type}</td><td>{report.date}</td><td><span className={`pill ${report.status === 'Ready' ? 'pill-green' : report.status === 'Draft' ? 'pill-blue' : 'pill-amber'}`}><span className="pill-dot" />{report.status}</span></td><td><button className="table-action" onClick={() => setSelected(report)}>{report.status === 'Ready' ? 'View report' : 'View details'}</button></td></tr>)}
        </tbody></table>{!filtered.length && <EmptyState title="No reports found" description="Try a different search or status filter." />}</div>
      </section>
      {selected && <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setSelected(null); }}><section className="modal report-modal" role="dialog" aria-modal="true" aria-labelledby="report-detail-title">
        <div className="modal-head no-print"><div><h3 id="report-detail-title">{selected.title}</h3><p className="section-subtitle">{selected.id} · {selected.date}</p></div><button className="icon-button" aria-label="Close report details" onClick={() => setSelected(null)}><X size={17} /></button></div>
        <div className="report-print"><span className="eyebrow">NephroAI · Demo report record</span><h2>{selected.title}</h2><p>{selected.id} · {selected.date}</p><hr /><h3>Report content</h3><p>This is a demonstration report record only. Actual report content and evidence must be generated by an integrated backend before this document can be used for research.</p><p><strong>Status:</strong> {selected.status}</p><p className="report-warning">Not clinical guidance. Verify all medical evidence with its original source.</p></div>
        <div className="report-modal-body"><div className="report-status-panel"><span className={`pill ${selected.status === 'Ready' ? 'pill-green' : selected.status === 'Draft' ? 'pill-blue' : 'pill-amber'}`}>{selected.status}</span><p>{selected.status === 'Ready' ? 'This sample record is marked ready. Its source content is not connected to a live report service.' : 'This is a local demonstration entry. Report generation is not connected.'}</p></div><div className="notice"><FileText size={15} /><span>Printable demo summary only. No generated clinical evidence or patient data is included.</span></div></div>
        <div className="modal-actions no-print"><button className="btn" onClick={() => setSelected(null)}>Close</button><button className="btn btn-primary" onClick={() => window.print()}><ArrowDownToLine size={15} /> Print / Save as PDF</button></div>
      </section></div>}
    </div>
  );
}

export default ReportsPage;
