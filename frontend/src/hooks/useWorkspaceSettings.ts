import { useContext } from 'react';
import { WorkspaceSettingsContext } from '../contexts/workspaceSettings';

export function useWorkspaceSettings() {
  const settings = useContext(WorkspaceSettingsContext);
  if (!settings) throw new Error('useWorkspaceSettings must be used within WorkspaceSettingsProvider');
  return settings;
}
