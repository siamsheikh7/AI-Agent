import { createContext } from 'react';

export interface NotificationPreferences {
  research: boolean;
  reports: boolean;
  product: boolean;
}

export interface WorkspaceSettings {
  profile: { name: string; email: string };
  setProfile: (profile: { name: string; email: string }) => void;
  theme: 'light' | 'dark';
  setTheme: (theme: 'light' | 'dark') => void;
  notifications: NotificationPreferences;
  setNotifications: (preferences: NotificationPreferences) => void;
}

export const WorkspaceSettingsContext = createContext<WorkspaceSettings | null>(null);
