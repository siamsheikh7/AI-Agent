import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { WorkspaceSettingsContext, type NotificationPreferences } from './workspaceSettings';

export function WorkspaceSettingsProvider({ children }: { children: ReactNode }) {
  const [profile, setProfile] = useState({ name: 'Researcher', email: '' });
  const [theme, setTheme] = useState<'light' | 'dark'>('light');
  const [notifications, setNotifications] = useState<NotificationPreferences>({ research: true, reports: true, product: false });

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  const value = useMemo(() => ({ profile, setProfile, theme, setTheme, notifications, setNotifications }), [profile, theme, notifications]);
  return <WorkspaceSettingsContext.Provider value={value}>{children}</WorkspaceSettingsContext.Provider>;
}
