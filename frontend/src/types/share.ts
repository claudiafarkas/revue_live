import type { ReportContent } from '../pages/ReportPage';

export type SharedReportOverview = ReportContent['report_json'];

export type SharedReportResponse = {
  status: string;
  stage: string;
  overview: SharedReportOverview & {
    recommendations?: string[];
  };
};
