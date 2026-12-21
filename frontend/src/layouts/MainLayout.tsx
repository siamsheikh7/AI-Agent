import { Suspense, useMemo, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { motion, useReducedMotion } from 'framer-motion';
import { useWorkspaceSettings } from '../hooks/useWorkspaceSettings';
import {
  Activity, Bell, BookOpen, ChevronDown, ChevronLeft, ChevronRight, CircleHelp,
  FileText, FlaskConical, HeartPulse, LayoutDashboard, Menu, Search, Settings,
  ShieldCheck, Stethoscope, UserRound, X,
} from 'lucide-react';

const navigation = [
  { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
  { label: 'AI Research Assistant', path: '/assistant', icon: FlaskConical },
  { label: 'CKD Prediction', path: '/prediction', icon: Stethoscope },
  { label: 'Knowledge Base', path: '/knowledge-base', icon: BookOpen },
  { label: 'Prediction History', path: '/history', icon: Activity },
  { label: 'Research Reports', path: '/reports', icon: FileText },
  { label: 'Settings', path: '/settings', icon: Settings },
];

const titles: Record<string, string> = {
  '/dashboard': 'Dashboard',
  '/assistant': 'AI Research Assistant',
  '/prediction': 'CKD Prediction',
  '/knowledge-base': 'Knowledge Base',
  '/history': 'Prediction History',
  '/reports': 'Research Reports',
  '/settings': 'Settings',
};

function MainLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [activeMenu, setActiveMenu] = useState<'notifications' | 'profile' | null>(null);
  const [search, setSearch] = useState('');
  const location = useLocation();
  const navigate = useNavigate();
  const { profile } = useWorkspaceSettings();
  const prefersReducedMotion = useReducedMotion();
  const title = titles[location.pathname] ?? 'Dashboard';
  const initials = profile.name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]?.toUpperCase() ?? '').join('') || 'R';
  const searchResults = useMemo(() => {
    const query = search.trim().toLowerCase();
    return query ? navigation.filter((item) => item.label.toLowerCase().includes(query)) : [];
  }, [search]);

  const closeMenus = () => setActiveMenu(null);

  return (
    <div className="app-shell">
      {mobileOpen && <button className="overlay" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
      <aside className={`sidebar ${collapsed ? 'collapsed' : ''} ${mobileOpen ? 'mobile-open' : ''}`}>
        <NavLink to="/dashboard" className="brand" onClick={() => setMobileOpen(false)}>
          <span className="brand-mark"><HeartPulse size={18} strokeWidth={1.5} /></span>
          <span className="brand-copy"><span className="brand-name">NephroAI</span><span className="brand-subtitle">CKD research desk</span></span>
        </NavLink>
        <div className="nav-caption">Workspace</div>
        <nav className="side-nav" aria-label="Main navigation">
          {navigation.map(({ label, path, icon: Icon }) => (
            <NavLink key={path} to={path} title={collapsed ? label : undefined} onClick={() => setMobileOpen(false)}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <Icon size={16} strokeWidth={1.5} /><span className="nav-label">{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-help">
            <ShieldCheck size={16} strokeWidth={1.5} className="help-icon" />
            <p>Research support</p>
            <span>AI-generated content is for research support, not clinical diagnosis.</span>
            <button onClick={() => navigate('/assistant')}>Learn more <ChevronRight size={14} strokeWidth={1.5} /></button>
          </div>
          <button className="collapse-button" onClick={() => setCollapsed((value) => !value)} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>
            {collapsed ? <ChevronRight size={16} strokeWidth={1.5} /> : <><ChevronLeft size={16} strokeWidth={1.5} /><span className="collapse-label">Collapse sidebar</span></>}
          </button>
        </div>
      </aside>

      <div className={`workspace ${collapsed ? 'expanded' : ''}`}>
        <header className="topbar">
          <div className="top-left">
            <button className="icon-button mobile-menu" aria-label="Open navigation" onClick={() => setMobileOpen(true)}><Menu size={18} strokeWidth={1.5} /></button>
            <div><h1>{title}</h1><div className="breadcrumb"><span>Workspace</span><span className="crumb-separator">/</span><strong>{title}</strong></div></div>
          </div>
          <div className="top-actions">
            <div className="top-search">
              <Search size={16} strokeWidth={1.5} />
              <input aria-label="Search workspace" placeholder="Search" value={search}
                onChange={(event) => setSearch(event.target.value)} onKeyDown={(event) => {
                  if (event.key === 'Enter' && searchResults[0]) { navigate(searchResults[0].path); setSearch(''); }
                  if (event.key === 'Escape') setSearch('');
                }} />
              {search && <button className="search-clear" aria-label="Clear search" onClick={() => setSearch('')}><X size={14} strokeWidth={1.5} /></button>}
              {search && <div className="search-results">
                {searchResults.length ? searchResults.map((item) => <button key={item.path} onClick={() => { navigate(item.path); setSearch(''); }}><item.icon size={16} strokeWidth={1.5} />{item.label}</button>) : <div className="search-empty">No workspace pages found</div>}
              </div>}
            </div>
            <div className="dropdown-wrap">
              <button className="icon-button" aria-label="Notifications" aria-expanded={activeMenu === 'notifications'} onClick={() => setActiveMenu(activeMenu === 'notifications' ? null : 'notifications')}><Bell size={18} strokeWidth={1.5} /><span className="notification-dot" /></button>
              {activeMenu === 'notifications' && <div className="dropdown-menu notification-menu">
                <div className="dropdown-title">Notifications</div>
                <p className="notification-item"><span className="notification-indicator" />Your workspace is ready. Connect the backend to load live data.</p>
                <button className="dropdown-action" onClick={closeMenus}>Mark as read</button>
              </div>}
            </div>
            <button className="icon-button help-top" aria-label="Open research assistant" onClick={() => navigate('/assistant')}><CircleHelp size={18} strokeWidth={1.5} /></button>
            <div className="dropdown-wrap">
              <button className="avatar-button" aria-label="Open profile menu" aria-expanded={activeMenu === 'profile'} onClick={() => setActiveMenu(activeMenu === 'profile' ? null : 'profile')}>
                <span className="avatar">{initials}</span><span className="user-copy"><span className="user-name">{profile.name}</span><span className="user-role">Workspace account</span></span><ChevronDown size={14} strokeWidth={1.5} className="profile-chevron" />
              </button>
              {activeMenu === 'profile' && <div className="dropdown-menu profile-menu">
                <div className="dropdown-title">Your workspace</div>
                <button onClick={() => { navigate('/settings'); closeMenus(); }}><UserRound size={16} strokeWidth={1.5} />Profile settings</button>
                <button onClick={() => { navigate('/settings'); closeMenus(); }}><Settings size={16} strokeWidth={1.5} />Preferences</button>
              </div>}
            </div>
          </div>
        </header>
        <main className="main-content"><motion.div key={location.pathname} initial={prefersReducedMotion ? false : { opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: prefersReducedMotion ? 0 : 0.16, ease: [0.22, 1, 0.36, 1] }}><Suspense fallback={<div className="route-loading" role="status">Loading workspace page…</div>}><Outlet /></Suspense></motion.div></main>
      </div>
    </div>
  );
}

export default MainLayout;
