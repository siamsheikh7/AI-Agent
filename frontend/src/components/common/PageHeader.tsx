import type { ReactNode } from 'react';

interface PageHeaderProps {
  title: string;
  description: string;
  action?: ReactNode;
}

export function PageHeader({ title, description, action }: PageHeaderProps) {
  return (
    <div className="page-heading">
      <div><h2>{title}</h2><p>{description}</p></div>
      {action && <div className="page-heading-action">{action}</div>}
    </div>
  );
}

export function DemoBanner({ children = 'Demo data · Not connected to live patient or backend data' }: { children?: ReactNode }) {
  return <div className="demo-banner"><span className="demo-dot" />{children}</div>;
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return <div className="empty-state"><strong>{title}</strong><span>{description}</span></div>;
}
