import type { ReportContent } from '../pages/ReportPage';

export type SharedReportOverview = ReportContent['report_json'];

export type SharedReportResponse = {
  job_id: string;
  status: string;
  stage: string;
  overview: SharedReportOverview & {
    recommendations?: string[];
  };
};
