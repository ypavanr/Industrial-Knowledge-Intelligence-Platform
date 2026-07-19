/**
 * Real HTTP client for the Phase 1 document ingestion pipeline backend
 * (talks to the API Gateway, which proxies to ingestion-service).
 *
 * Every call logs a single readable line to the browser console —
 * `[API] ✓ POST /upload → 200 (142ms)` — so failures are easy to spot
 * without opening the Network tab, and full error detail (status +
 * response body) is logged on failure.
 */
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

async function request(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  const method = options.method || 'GET';
  const start = performance.now();

  let response;
  try {
    response = await fetch(url, options);
  } catch (networkError) {
    console.error(`[API] ✗ ${method} ${path} → network error: ${networkError.message}`);
    const error = new Error(
      `Could not reach the backend at ${API_BASE_URL}. Is "docker compose up" running?`
    );
    error.isNetworkError = true;
    error.cause = networkError;
    throw error;
  }

  const durationMs = Math.round(performance.now() - start);

  if (!response.ok) {
    let detail = '';
    try {
      const body = await response.json();
      detail = body.detail ? ` — ${JSON.stringify(body.detail)}` : ` — ${JSON.stringify(body)}`;
    } catch {
      // response wasn't JSON — ignore, detail stays empty
    }
    console.error(`[API] ✗ ${method} ${path} → ${response.status} (${durationMs}ms)${detail}`);
    const error = new Error(`${method} ${path} failed (${response.status})${detail}`);
    error.status = response.status;
    throw error;
  }

  console.log(`[API] ✓ ${method} ${path} → ${response.status} (${durationMs}ms)`);

  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return response.json();
  }
  return null;
}

/** Uploads one or more files (or a .zip, which the backend extracts server-side). */
export async function uploadDocuments(files) {
  const formData = new FormData();
  for (const file of files) {
    formData.append('files', file);
  }
  console.log(`[Ingestion] Uploading ${files.length} file(s): ${files.map((f) => f.name).join(', ')}`);
  const results = await request('/upload', { method: 'POST', body: formData });
  console.log('[Ingestion] Upload results:', results);
  return results;
}

export async function listDocuments({
  status,
  mimeType,
  classification,
  dateFrom,
  dateTo,
  page = 1,
  pageSize = 50,
} = {}) {
  const params = new URLSearchParams();
  if (status) params.set('status', status);
  if (mimeType) params.set('mime_type', mimeType);
  if (classification) params.set('classification', classification);
  if (dateFrom) params.set('date_from', dateFrom);
  if (dateTo) params.set('date_to', dateTo);
  params.set('page', String(page));
  params.set('page_size', String(pageSize));
  return request(`/documents?${params.toString()}`);
}

export async function getDocument(documentId) {
  return request(`/document/${documentId}`);
}

export async function getStatus(documentId) {
  return request(`/status/${documentId}`);
}

export async function getStageOutput(documentId, stage, filename = 'document_profile.json') {
  // Mapping stage name to default filenames based on backend structure
  const fileMap = {
    'stage_1_ingestion': 'document_profile.json',
    'stage_2_page_intelligence': 'page_analysis.json',
    'stage_3_extraction': 'extraction_results.json',
    'stage_4_dom': 'document_dom.json',
    'stage_5_knowledge': 'knowledge_understanding.json',
    'stage_6_entities': 'entities.json',
    'stage_7_relationships': 'relationships.json',
    'stage_8_graph': 'graph_statistics.json',
    'stage_9_vector': 'vector_overview.json',
  };
  
  const targetFilename = fileMap[stage] || filename;
  
  // Note: this assumes the API base URL has been updated to point to the FastAPI backend with /api/v1 prefix,
  // or we can construct the path directly for the new routes.
  return request(`/api/v1/documents/${documentId}/outputs/${stage}?filename=${targetFilename}`);
}

/** Irreversible: deletes every document row (DB) and every object (MinIO). */
export async function clearAllDocuments() {
  console.warn('[Knowledge] Clearing the entire document library...');
  const result = await request('/documents', { method: 'DELETE' });
  console.warn('[Knowledge] Document library cleared:', result);
  return result;
}

/** Any status ending in _failed, or the final success state — nothing more will happen without a manual reprocess. */
export function isTerminalStatus(status) {
  return status === 'metadata_extracted' || (typeof status === 'string' && status.endsWith('_failed'));
}

export function isFailedStatus(status) {
  return typeof status === 'string' && status.endsWith('_failed');
}

export const PIPELINE_STAGE_ORDER = [
  'uploaded',
  'parsed',
  'needs_ocr',
  'ocr_complete',
  'classified',
  'metadata_extracted',
];
