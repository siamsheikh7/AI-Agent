import { useState } from 'react';
import { Bell, Check, Moon, Save, Sun, UserRound } from 'lucide-react';
import { DemoBanner, PageHeader } from '../../components/common/PageHeader';
import { useWorkspaceSettings } from '../../hooks/useWorkspaceSettings';

function SettingsPage() {
  const { profile, setProfile, theme, setTheme, notifications, setNotifications } = useWorkspaceSettings();
  const [saved, setSaved] = useState('');

  function changeTheme(value: string) {
    if (value !== 'light' && value !== 'dark') return;
    setTheme(value);
    setSaved('Theme preference applied to this session.');
  }

  function saveProfile(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaved('Profile preferences saved for this session.');
  }

  function saveNotifications() {
    setSaved('Notification preferences saved for this session.');
  }

  return (
    <div className="page-stack">
      <PageHeader title="Settings" description="Manage local workspace profile and display preferences." action={<DemoBanner>Preferences are session-only</DemoBanner>} />
      {saved && <div className="inline-success settings-saved" role="status"><Check size={15} />{saved}<button aria-label="Dismiss confirmation" onClick={() => setSaved('')}>Dismiss</button></div>}
      <div className="settings-layout">
        <nav className="card settings-nav" aria-label="Settings sections"><a href="#profile-settings"><UserRound size={16} />Profile</a><a href="#appearance-settings"><Sun size={16} />Appearance</a><a href="#notification-settings"><Bell size={16} />Notifications</a></nav>
        <div className="settings-content">
          <section className="card settings-card" id="profile-settings"><div className="settings-card-heading"><span className="settings-icon"><UserRound size={17} /></span><div><h3 className="section-title">Profile information</h3><p className="section-subtitle">Set the name and contact details displayed in this local workspace.</p></div></div>
            <form onSubmit={saveProfile}><div className="form-grid"><label className="form-field"><span>Display name</span><input className="input" value={profile.name} onChange={(event) => setProfile({ ...profile, name: event.target.value })} required /></label><label className="form-field"><span>Email address</span><input className="input" type="email" placeholder="name@institution.org" value={profile.email} onChange={(event) => setProfile({ ...profile, email: event.target.value })} /></label><label className="form-field"><span>Role</span><input className="input" value="Research workspace" disabled /></label></div><div className="settings-save-row"><span>Profile updates are not sent to a server.</span><button className="btn btn-primary" type="submit"><Save size={14} /> Save profile</button></div></form>
          </section>
          <section className="card settings-card" id="appearance-settings"><div className="settings-card-heading"><span className="settings-icon"><Moon size={17} /></span><div><h3 className="section-title">Appearance</h3><p className="section-subtitle">Choose the visual theme for this browser session.</p></div></div>
            <div className="theme-options"><button className={`theme-option ${theme === 'light' ? 'selected' : ''}`} onClick={() => changeTheme('light')}><span className="theme-preview light-preview"><Sun size={18} /></span><span><strong>Light</strong><small>Bright and clear</small></span>{theme === 'light' && <Check size={16} />}</button><button className={`theme-option ${theme === 'dark' ? 'selected' : ''}`} onClick={() => changeTheme('dark')}><span className="theme-preview dark-preview"><Moon size={18} /></span><span><strong>Dark</strong><small>Low-light workspace</small></span>{theme === 'dark' && <Check size={16} />}</button></div>
          </section>
          <section className="card settings-card" id="notification-settings"><div className="settings-card-heading"><span className="settings-icon"><Bell size={17} /></span><div><h3 className="section-title">Notifications</h3><p className="section-subtitle">Choose which in-app updates you want to see.</p></div></div>
            <div className="preference-list">{([{ key: 'research', title: 'Research assistant updates', description: 'Status messages for research sessions.' }, { key: 'reports', title: 'Report status', description: 'Updates when report records change.' }, { key: 'product', title: 'Product announcements', description: 'Occasional workspace feature updates.' }] as const).map((item) => <label className="preference-row" key={item.key}><span><strong>{item.title}</strong><small>{item.description}</small></span><input type="checkbox" checked={notifications[item.key]} onChange={(event) => setNotifications({ ...notifications, [item.key]: event.target.checked })} /></label>)}</div>
            <div className="settings-save-row"><span>Notification delivery is not connected.</span><button className="btn btn-primary" onClick={saveNotifications}><Save size={14} /> Save preferences</button></div>
          </section>
        </div>
      </div>
    </div>
  );
}

export default SettingsPage;
