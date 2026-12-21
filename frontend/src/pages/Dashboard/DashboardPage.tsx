import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link, useNavigate } from 'react-router-dom';
import {
  Activity, ArrowRight, BookOpen, CalendarDays,
  Check, ChevronLeft, ChevronRight, FileText, FlaskConical, Search,
  Send, ShieldCheck, Stethoscope,
} from 'lucide-react';
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';
import { DemoBanner, EmptyState } from '../../components/common/PageHeader';
import { useWorkspaceSettings } from '../../hooks/useWorkspaceSettings';
import { getKnowledgeBaseStats } from '../../services/knowledge.service';
import { getSystemHealth } from '../../services/health.service';
import type { Activity as ActivityItem } from '../../types';

const monthlyData = [
  { month: 'Jan', predictions: 28, queries: 62 }, { month: 'Feb', predictions: 34, queries: 75 },
  { month: 'Mar', predictions: 31, queries: 69 }, { month: 'Apr', predictions: 45, queries: 88 },
  { month: 'May', predictions: 39, queries: 96 }, { month: 'Jun', predictions: 52, queries: 104 },
  { month: 'Jul', predictions: 48, queries: 98 }, { month: 'Aug', predictions: 61, queries: 122 },
  { month: 'Sep', predictions: 55, queries: 115 }, { month: 'Oct', predictions: 68, queries: 139 },
  { month: 'Nov', predictions: 63, queries: 128 }, { month: 'Dec', predictions: 72, queries: 151 },
];
const distributionData = [
  { name: 'CKD indicated', value: 38 },
  { name: 'Not indicated', value: 49 },
  { name: 'Needs review', value: 13 },
];
const activities: ActivityItem[] = [
  { id: 'DEMO-1048', type: 'CKD prediction', date: 'Nov 21, 2026', time: '10:42 AM', status: 'Completed' },
  { id: 'DEMO-1047', type: 'Evidence query', date: 'Nov 20, 2026', time: '04:18 PM', status: 'Completed' },
  { id: 'DEMO-1046', type: 'Research report', date: 'Nov 20, 2026', time: '11:06 AM', status: 'Pending' },
  { id: 'DEMO-1045', type: 'CKD prediction', date: 'Nov 19, 2026', time: '09:31 AM', status: 'Completed' },
  { id: 'DEMO-1044', type: 'Evidence query', date: 'Nov 18, 2026', time: '02:53 PM', status: 'Failed' },
  { id: 'DEMO-1043', type: 'Research report', date: 'Nov 17, 2026', time: '01:20 PM', status: 'Completed' },
  { id: 'DEMO-1042', type: 'CKD prediction', date: 'Nov 16, 2026', time: '08:05 AM', status: 'Completed' },
];
const statsMeta = [
  { key: 'chunks', title: 'Indexed evidence chunks', icon: BookOpen, tone: 'blue' },
  { key: 'docs', title: 'Knowledge documents', icon: FileText, tone: 'sky' },
  { key: 'retrieval', title: 'Hybrid RAG & Reranker', icon: FlaskConical, tone: 'violet' },
  { key: 'ml', title: 'CKD ML Screening', icon: Activity, tone: 'green' },
];

function DashboardPage() {
  const navigate = useNavigate();
  const { theme } = useWorkspaceSettings();
  const isLight = theme === 'light';
  const gridColor = isLight ? '#E5E5E5' : '#292929';
  const tickColor = isLight ? '#737373' : '#A3A3A3';
  const lineColor = isLight ? '#171717' : '#F5F5F5';
  const barColor = isLight ? '#404040' : '#D4D4D4';
  const pieColors = isLight ? ['#171717', '#737373', '#D4D4D4'] : ['#F5F5F5', '#A3A3A3', '#525252'];
  const distribution = distributionData.map((item, idx) => ({ ...item, color: pieColors[idx] }));
  const tooltipStyle = isLight
    ? { backgroundColor: '#FFFFFF', border: '1px solid #E5E5E5', borderRadius: 8, color: '#171717', fontSize: 12 }
    : { backgroundColor: '#151515', border: '1px solid #292929', borderRadius: 8, color: '#F5F5F5', fontSize: 12 };
  const tooltipItemStyle = { color: isLight ? '#171717' : '#F5F5F5' };
  const tooltipLabelStyle = { color: isLight ? '#737373' : '#A3A3A3' };
  const [currentDate] = useState(() => new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' }));
  const [range, setRange] = useState('12 months');
  const [activitySearch, setActivitySearch] = useState('');
  const [activityFilter, setActivityFilter] = useState('All types');
  const [activityPage, setActivityPage] = useState(0);
  const [question, setQuestion] = useState('');

  const statsQuery = useQuery({
    queryKey: ['knowledge-stats'],
    queryFn: getKnowledgeBaseStats,
    retry: 1,
    staleTime: 60_000,
  });
  const healthQuery = useQuery({
    queryKey: ['system-health'],
    queryFn: getSystemHealth,
    retry: 1,
    staleTime: 30_000,
  });

  const liveChunkCount = statsQuery.data?.chunk_count ?? healthQuery.data?.services.knowledge_base.chunk_count;
  const liveDocCount = statsQuery.data?.document_count;
  const liveMetaCount = statsQuery.data?.metadata_fields.length;
  const retrievalStatus = healthQuery.data?.services.retrieval.status;
  const hasReranker = healthQuery.data?.services.retrieval.has_reranker;
  const mlStatus = healthQuery.data?.services.ml_prediction.status;

  const stats = [
    {
      ...statsMeta[0],
      value: liveChunkCount !== undefined ? liveChunkCount.toLocaleString() : '—',
      change: statsQuery.isLoading ? 'Loading…' : liveChunkCount !== undefined ? 'ChromaDB live' : 'Backend offline',
      up: liveChunkCount !== undefined,
    },
    {
      ...statsMeta[1],
      value: liveDocCount !== undefined ? String(liveDocCount) : '—',
      change: statsQuery.isLoading ? 'Loading…' : liveDocCount !== undefined ? 'KDIGO & NIDDK' : 'Backend offline',
      up: liveDocCount !== undefined,
    },
    {
      ...statsMeta[2],
      value: retrievalStatus ? (retrievalStatus === 'ok' ? 'Online' : retrievalStatus) : '—',
      change: healthQuery.isLoading ? 'Checking…' : hasReranker ? 'Cross-encoder ready' : 'Check backend',
      up: retrievalStatus === 'ok',
    },
    {
      ...statsMeta[3],
      value: mlStatus ? (mlStatus === 'ok' ? 'Ready' : mlStatus) : '—',
      change: healthQuery.isLoading ? 'Checking…' : mlStatus === 'ok' ? 'Logistic Regression' : 'Check backend',
      up: mlStatus === 'ok',
    },
  ];
  const filteredData = range === '6 months' ? monthlyData.slice(-6) : range === '3 months' ? monthlyData.slice(-3) : monthlyData;
  const filteredActivities = useMemo(() => activities.filter((activity) =>
    activity.id.toLowerCase().includes(activitySearch.toLowerCase()) ||
    activity.type.toLowerCase().includes(activitySearch.toLowerCase()))
    .filter((activity) => activityFilter === 'All types' || activity.type === activityFilter), [activitySearch, activityFilter]);
  const pageSize = 5;
  const activityPages = Math.max(1, Math.ceil(filteredActivities.length / pageSize));
  const visibleActivities = filteredActivities.slice(activityPage * pageSize, (activityPage + 1) * pageSize);

  const goAsk = (value: string) => {
    const trimmed = value.trim();
    if (trimmed) navigate('/assistant', { state: { question: trimmed } });
  };

  return (
    <div className="page-stack">
      <section className="welcome-panel">
        <div className="welcome-copy">
          <div className="welcome-eyebrow"><span className="status-live" /> System overview · Research workspace</div>
          <h2>CKD Research Workspace</h2>
          <p>Review KDIGO-grounded evidence, run CKD parameter screening, and inspect indexed medical sources</p>
          <div className="welcome-actions">
            <Link className="btn btn-primary" to="/prediction"><Stethoscope size={16} strokeWidth={1.5} /> Start a prediction <ArrowRight size={15} strokeWidth={1.5} /></Link>
            <Link className="btn btn-light" to="/assistant"><FlaskConical size={16} strokeWidth={1.5} /> Ask the assistant</Link>
          </div>
        </div>
        <div className="welcome-date"><CalendarDays size={16} strokeWidth={1.5} /><span>{currentDate}</span></div>
      </section>

      <div className="demo-row"><DemoBanner>Live system metrics above · Charts &amp; recent activity table below are illustrative demo data</DemoBanner></div>

      <section className="stats-grid" aria-label="Workspace statistics">
        {stats.map(({ title, value, change, icon: Icon, up, tone }) => (
          <article className="stat-card card" key={title}>
            <div className="stat-top"><span className={`stat-icon ${tone}`}><Icon size={19} /></span><span className={`stat-change ${up ? 'positive' : ''}`}><Check size={13} />{change}</span></div>
            <div className="stat-value">{value}</div><div className="stat-title">{title}</div>
          </article>
        ))}
      </section>

      <section className="analytics-section">
        <div className="section-heading-row">
          <div><h3 className="section-title">Workspace activity</h3><p className="section-subtitle">Illustrative trends for demonstration only</p></div>
          <label className="select-with-icon"><CalendarDays size={14} /><select aria-label="Chart date range" value={range} onChange={(event) => setRange(event.target.value)}><option>12 months</option><option>6 months</option><option>3 months</option></select></label>
        </div>
        <div className="analytics-grid">
          <article className="card chart-card">
            <div className="card-header"><div><h4 className="section-title">CKD prediction activity</h4><p className="section-subtitle">Demo prediction sessions over time</p></div><span className="chart-caption">Sample</span></div>
            <div className="chart-area"><ResponsiveContainer width="100%" height="100%"><LineChart data={filteredData} margin={{ top: 14, right: 12, left: -20, bottom: 0 }}>
              <CartesianGrid stroke={gridColor} strokeDasharray="3 3" vertical={false} /><XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fill: tickColor, fontSize: 11 }} />
              <YAxis axisLine={false} tickLine={false} tick={{ fill: tickColor, fontSize: 11 }} />
              <Tooltip contentStyle={tooltipStyle} itemStyle={tooltipItemStyle} labelStyle={tooltipLabelStyle} formatter={(value) => [`${value} sessions`, 'Demo predictions']} />
              <Line type="monotone" dataKey="predictions" name="Demo predictions" stroke={lineColor} strokeWidth={2} dot={false} activeDot={{ r: 4, fill: lineColor }} />
            </LineChart></ResponsiveContainer></div>
            <div className="chart-legend"><span><i className="legend-dot blue-dot" />Demo predictions</span></div>
          </article>

          <article className="card chart-card">
            <div className="card-header"><div><h4 className="section-title">Prediction distribution</h4><p className="section-subtitle">Sample categories · Not patient outcomes</p></div><span className="chart-caption">Sample</span></div>
            <div className="distribution-content">
              <div className="distribution-chart"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={distribution} dataKey="value" nameKey="name" innerRadius="64%" outerRadius="84%" paddingAngle={3} stroke="none">
                {distribution.map((item) => <Cell key={item.name} fill={item.color} />)}
              </Pie><Tooltip formatter={(value) => [`${value}%`, 'Illustrative share']} contentStyle={tooltipStyle} itemStyle={tooltipItemStyle} /></PieChart></ResponsiveContainer>
                <div className="donut-label"><strong>Demo</strong><span>sample</span></div>
              </div>
              <div className="distribution-legend">{distribution.map((item) => <div key={item.name}><span><i style={{ background: item.color }} />{item.name}</span><strong>{item.value}%</strong></div>)}</div>
            </div>
            <div className="chart-note"><ShieldCheck size={14} strokeWidth={1.5} /> Categories are illustrative, not clinical or patient data.</div>
          </article>

          <article className="card chart-card chart-wide">
            <div className="card-header"><div><h4 className="section-title">Monthly research queries</h4><p className="section-subtitle">Sample assistant usage trend</p></div><span className="chart-caption">Sample</span></div>
            <div className="chart-area short-chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={filteredData} margin={{ top: 14, right: 12, left: -20, bottom: 0 }}>
              <CartesianGrid stroke={gridColor} strokeDasharray="3 3" vertical={false} /><XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fill: tickColor, fontSize: 11 }} />
              <YAxis axisLine={false} tickLine={false} tick={{ fill: tickColor, fontSize: 11 }} />
              <Tooltip contentStyle={tooltipStyle} itemStyle={tooltipItemStyle} labelStyle={tooltipLabelStyle} formatter={(value) => [`${value} queries`, 'Demo research queries']} />
              <Legend verticalAlign="top" align="right" iconType="circle" wrapperStyle={{ fontSize: 11, color: tickColor }} />
              <Bar dataKey="queries" name="Demo research queries" fill={barColor} radius={[4, 4, 0, 0]} maxBarSize={28} />
            </BarChart></ResponsiveContainer></div>
          </article>
        </div>
      </section>

      <section className="card activity-card">
        <div className="card-header activity-header"><div><h3 className="section-title">Recent activity</h3><p className="section-subtitle">Sample workspace records · No identifiable patient information</p></div><Link className="text-link" to="/history">View history <ArrowRight size={14} /></Link></div>
        <div className="table-tools">
          <label className="table-search"><Search size={15} /><input placeholder="Search activity..." value={activitySearch} onChange={(event) => { setActivitySearch(event.target.value); setActivityPage(0); }} aria-label="Search activities" /></label>
          <select className="select compact-select" value={activityFilter} aria-label="Filter activity type" onChange={(event) => { setActivityFilter(event.target.value); setActivityPage(0); }}>
            <option>All types</option><option>CKD prediction</option><option>Evidence query</option><option>Research report</option>
          </select>
        </div>
        <div className="table-wrap"><table className="data-table"><thead><tr><th>Activity ID</th><th>Activity</th><th>Date &amp; time</th><th>Status</th><th>Action</th></tr></thead>
          <tbody>{visibleActivities.map((activity) => <tr key={activity.id}><td className="mono">{activity.id}</td><td><span className="activity-type"><span className="activity-type-icon">{activity.type === 'CKD prediction' ? <Stethoscope size={14} /> : activity.type === 'Evidence query' ? <FlaskConical size={14} /> : <FileText size={14} />}</span>{activity.type}</span></td><td>{activity.date}<span className="time-sub">{activity.time}</span></td><td><span className={`pill ${activity.status === 'Completed' ? 'pill-green' : activity.status === 'Pending' ? 'pill-amber' : 'pill-red'}`}><span className="pill-dot" />{activity.status}</span></td><td><button className="table-action" onClick={() => navigate(activity.type === 'Evidence query' ? '/assistant' : activity.type === 'Research report' ? '/reports' : '/history')}>View <ArrowRight size={13} /></button></td></tr>)}</tbody>
        </table>{visibleActivities.length === 0 && <EmptyState title="No activity matches" description="Try adjusting your search or activity filter." />}</div>
        <div className="pagination"><span>Showing {filteredActivities.length ? activityPage * pageSize + 1 : 0}–{Math.min((activityPage + 1) * pageSize, filteredActivities.length)} of {filteredActivities.length} records</span>
          <div className="pagination-controls"><button className="btn page-btn" aria-label="Previous page" disabled={activityPage === 0} onClick={() => setActivityPage((page) => page - 1)}><ChevronLeft size={14} /></button><span className="page-number">{activityPage + 1} / {activityPages}</span><button className="btn page-btn" aria-label="Next page" disabled={activityPage >= activityPages - 1} onClick={() => setActivityPage((page) => page + 1)}><ChevronRight size={14} /></button></div>
        </div>
      </section>

      <section className="dashboard-bottom">
        <article className="card assistant-preview">
          <div className="assistant-preview-head"><span className="assistant-brand-icon"><FlaskConical size={16} strokeWidth={1.5} /></span><span className="assistant-status">Evidence grounded</span></div>
          <h3 className="section-title">Evidence research assistant</h3><p className="section-subtitle preview-description">Ask a CKD research question. Responses are based on retrieved medical evidence and include source references when available.</p>
          <div className="assistant-preview-form"><input value={question} onChange={(event) => setQuestion(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') goAsk(question); }} placeholder="Ask about CKD guidelines or evidence..." aria-label="Ask the research assistant" /><button className="btn btn-primary send-button" onClick={() => goAsk(question)} aria-label="Send research question"><Send size={15} /></button></div>
          <div className="suggestion-row"><button onClick={() => goAsk('What are the KDIGO criteria for CKD?')}>KDIGO CKD criteria <ArrowRight size={12} /></button><button onClick={() => goAsk('How is albuminuria used in CKD assessment?')}>Albuminuria assessment <ArrowRight size={12} /></button></div>
          <Link className="text-link assistant-link" to="/assistant">Open AI assistant <ArrowRight size={14} /></Link>
        </article>
        <article className="card knowledge-preview">
          <div className="card-header"><div><span className="knowledge-icon"><BookOpen size={16} strokeWidth={1.5} /></span><div className="knowledge-title"><h3 className="section-title">Knowledge base</h3><p className="section-subtitle">Indexed ChromaDB reference collection</p></div></div><span className="chart-caption">{statsQuery.data ? 'Live' : 'Offline'}</span></div>
          <div className="knowledge-metrics">
            <div><strong>{liveDocCount !== undefined ? liveDocCount : '—'}</strong><span>Indexed documents</span></div>
            <div><strong>{liveChunkCount !== undefined ? liveChunkCount.toLocaleString() : '—'}</strong><span>Evidence chunks</span></div>
            <div><strong>{liveMetaCount !== undefined ? liveMetaCount : '—'}</strong><span>Metadata fields</span></div>
          </div>
          <div className="knowledge-update"><span><span className="update-dot" />Collection status</span><strong>{healthQuery.data ? (healthQuery.data.status === 'healthy' ? 'Healthy' : 'Degraded') : 'Checking…'}</strong></div>
          <Link className="btn btn-light knowledge-button" to="/knowledge-base">Explore knowledge base <ArrowRight size={14} /></Link>
        </article>
      </section>

      <section className="quick-actions-section">
        <div className="section-heading-row"><div><h3 className="section-title">Quick actions</h3><p className="section-subtitle">Jump back into your workspace</p></div></div>
        <div className="quick-actions-grid">
          <Link to="/prediction" className="quick-action"><span className="quick-icon blue"><Stethoscope size={18} /></span><span><strong>Start CKD prediction</strong><small>Research screening tool</small></span><ArrowRight size={15} /></Link>
          <Link to="/assistant" className="quick-action"><span className="quick-icon violet"><FlaskConical size={18} /></span><span><strong>Ask research assistant</strong><small>Evidence-backed answers</small></span><ArrowRight size={15} /></Link>
          <Link to="/knowledge-base" className="quick-action"><span className="quick-icon sky"><BookOpen size={18} /></span><span><strong>Explore medical knowledge</strong><small>Browse reference documents</small></span><ArrowRight size={15} /></Link>
          <Link to="/reports" className="quick-action"><span className="quick-icon green"><FileText size={18} /></span><span><strong>View previous reports</strong><small>Research workspace</small></span><ArrowRight size={15} /></Link>
        </div>
      </section>
    </div>
  );
}

export default DashboardPage;
