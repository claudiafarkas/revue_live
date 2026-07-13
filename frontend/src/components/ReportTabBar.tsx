import type { ReportTabId } from '../types/report';

type ReportTab = {
  id: ReportTabId;
  label: string;
};

const REPORT_TABS: ReportTab[] = [
  { id: 'overview', label: 'Overview' },
  { id: 'target-role', label: 'Target Role' },
  { id: 'rewrite', label: 'Rewrite' },
  { id: 'interview', label: 'Interview Prep' },
];

type ReportTabBarProps = {
  activeTab: ReportTabId;
  onTabChange: (tab: ReportTabId) => void;
};

export function ReportTabBar({ activeTab, onTabChange }: ReportTabBarProps) {
  return (
    <nav className="report-tab-bar" aria-label="Report sections">
      {REPORT_TABS.map((tab) => (
        <button
          key={tab.id}
          type="button"
          className={`report-tab-bar__tab${activeTab === tab.id ? ' report-tab-bar__tab--active' : ''}`}
          aria-current={activeTab === tab.id ? 'page' : undefined}
          onClick={() => onTabChange(tab.id)}
        >
          {tab.label}
        </button>
      ))}
    </nav>
  );
}
