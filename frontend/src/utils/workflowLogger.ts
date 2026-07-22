/**
 * Browser-console workflow logs for manual testing.
 * Filter DevTools console with: [Revue]
 */

const PREFIX = '[Revue]';

type WorkflowData = Record<string, unknown>;

function workflowLoggingEnabled(): boolean {
  const override = process.env.NEXT_PUBLIC_WORKFLOW_LOGGING?.trim().toLowerCase();
  if (override === 'true' || override === '1') {
    return true;
  }
  if (override === 'false' || override === '0') {
    return false;
  }
  return process.env.NODE_ENV !== 'production';
}

function emit(level: 'info' | 'warn' | 'error' | 'debug', step: string, message: string, data?: WorkflowData) {
  if (!workflowLoggingEnabled()) {
    return;
  }

  const line = `${PREFIX} ${step} — ${message}`;
  const payload = data ? { step, ...data } : { step };

  switch (level) {
    case 'error':
      console.error(line, payload);
      break;
    case 'warn':
      console.warn(line, payload);
      break;
    case 'debug':
      console.debug(line, payload);
      break;
    default:
      console.info(line, payload);
  }
}

export const workflowLog = {
  info(step: string, message: string, data?: WorkflowData) {
    emit('info', step, message, data);
  },

  warn(step: string, message: string, data?: WorkflowData) {
    emit('warn', step, message, data);
  },

  error(step: string, message: string, data?: WorkflowData) {
    emit('error', step, message, data);
  },

  debug(step: string, message: string, data?: WorkflowData) {
    emit('debug', step, message, data);
  },

  apiRequest(method: string, path: string, data?: WorkflowData) {
    emit('info', 'api', `${method} ${path}`, data);
  },

  apiResponse(method: string, path: string, status: number, data?: WorkflowData) {
    const level = status >= 400 ? 'error' : 'info';
    emit(level, 'api', `${method} ${path} → ${status}`, data);
  },

  startupConfig() {
    const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8011/api';
    const supabaseConfigured = Boolean(
      process.env.NEXT_PUBLIC_SUPABASE_URL?.trim() && process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY?.trim(),
    );

    emit('info', 'startup', 'Workflow logging enabled', {
      apiBaseUrl,
      supabaseConfigured,
      hint: 'Filter console with [Revue]',
    });

    if (apiBaseUrl.includes('localhost')) {
      emit('warn', 'startup', 'API base URL points to localhost — set NEXT_PUBLIC_API_BASE_URL on Vercel for production', {
        apiBaseUrl,
      });
    }

    if (!supabaseConfigured) {
      emit('warn', 'startup', 'Supabase public env vars are missing — auth will fail on load', {});
    }
  },

  reportDiagnostics(jobId: string, reportJson: Record<string, unknown> | undefined) {
    if (!reportJson) {
      emit('warn', 'report', 'No report_json in response', { jobId });
      return;
    }

    const summary = (reportJson.summary || {}) as Record<string, unknown>;
    const highlights = (reportJson.highlights || {}) as Record<string, unknown>;
    const narrative = reportJson.narrative as Record<string, unknown> | undefined;
    const recommendations = Array.isArray(reportJson.recommendations) ? reportJson.recommendations : [];

    emit('info', 'report', 'Report content loaded', {
      jobId,
      analysisMode: summary.llm_enhanced ? 'Gemini-enhanced' : 'Local heuristic',
      llmEnhanced: Boolean(summary.llm_enhanced),
      llmStatus: summary.llm_status ?? null,
      llmModel: summary.llm_model ?? null,
      fitLabel: summary.fit_label ?? null,
      matchScore: summary.match_score ?? null,
      embeddingSimilarity: summary.embedding_similarity ?? null,
      narrativePresent: Boolean(narrative),
      narrativeFields: narrative
        ? {
            overview: Boolean(narrative.overview),
            strengthsSummary: Boolean(narrative.strengths_summary),
            gapsSummary: Boolean(narrative.gaps_summary),
            rolePositioning: Boolean(narrative.role_positioning),
          }
        : null,
      sectionThreeStrengthsCount: Array.isArray(highlights.section_three_strengths)
        ? highlights.section_three_strengths.length
        : 0,
      matchedKeywordsCount: Array.isArray(highlights.matched_keywords) ? highlights.matched_keywords.length : 0,
      missingKeywordsCount: Array.isArray(highlights.missing_keywords) ? highlights.missing_keywords.length : 0,
      recommendationsCount: recommendations.length,
      heuristicFallbackRisk: !summary.llm_enhanced || !narrative ? 'high' : 'low',
      renderLogHint: summary.llm_enhanced
        ? null
        : 'If llmStatus is set, search Render logs for that reason during analyzing_with_llm stage',
    });
  },
};
