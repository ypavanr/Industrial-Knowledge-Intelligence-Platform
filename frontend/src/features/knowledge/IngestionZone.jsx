import React, { useEffect, useRef, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../../components/ui/Card';
import { UploadCloud, File, CheckCircle2, Loader2, AlertCircle, XCircle, Copy, Trash2 } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { StatusBadge } from './StatusBadge';
import { uploadDocuments, getStatus, isTerminalStatus, isFailedStatus } from '../../services/backendApi';

const POLL_INTERVAL_MS = 2000;
const POLL_TIMEOUT_MS = 90000;

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}

export function IngestionZone({ onIngested }) {
  const [isDragging, setIsDragging] = useState(false);
  const [entries, setEntries] = useState([]); // [{ key, filename, size, uploadStatus, documentId, error, pipelineStatus }]
  const [connectivityError, setConnectivityError] = useState(null);
  const pollersRef = useRef({});

  useEffect(() => {
    return () => {
      // Stop all polling timers on unmount.
      Object.values(pollersRef.current).forEach(clearInterval);
    };
  }, []);

  const pollPipelineStatus = (key, documentId) => {
    const startedAt = Date.now();
    const interval = setInterval(async () => {
      if (Date.now() - startedAt > POLL_TIMEOUT_MS) {
        console.warn(`[Ingestion] Gave up polling ${documentId} after ${POLL_TIMEOUT_MS / 1000}s`);
        clearInterval(interval);
        delete pollersRef.current[key];
        return;
      }
      try {
        const statusResult = await getStatus(documentId);
        setEntries((prev) =>
          prev.map((e) => (e.key === key ? { ...e, pipelineStatus: statusResult.status, pipelineStage: statusResult.stage } : e))
        );
        if (isTerminalStatus(statusResult.status)) {
          console.log(`[Ingestion] ${documentId} reached terminal status: ${statusResult.status}`);
          clearInterval(interval);
          delete pollersRef.current[key];
          onIngested?.();
        }
      } catch (err) {
        console.error(`[Ingestion] Status poll failed for ${documentId}:`, err);
        // Keep polling — a transient network blip shouldn't stop tracking.
      }
    }, POLL_INTERVAL_MS);
    pollersRef.current[key] = interval;
  };

  const handleFiles = async (fileList) => {
    const files = Array.from(fileList);
    if (files.length === 0) return;

    setConnectivityError(null);
    const pendingEntries = files.map((file, i) => ({
      key: `${Date.now()}-${i}-${file.name}`,
      filename: file.name,
      size: file.size,
      uploadStatus: 'uploading',
    }));
    setEntries((prev) => [...pendingEntries, ...prev]);

    let results;
    try {
      results = await uploadDocuments(files);
    } catch (err) {
      console.error('[Ingestion] Upload request failed entirely:', err);
      if (err.isNetworkError) setConnectivityError(err.message);
      setEntries((prev) =>
        prev.map((e) =>
          pendingEntries.some((p) => p.key === e.key) ? { ...e, uploadStatus: 'failed', error: err.message } : e
        )
      );
      return;
    }

    results.forEach((result, i) => {
      const key = pendingEntries[i]?.key;
      if (!key) return;

      setEntries((prev) =>
        prev.map((e) =>
          e.key === key
            ? {
                ...e,
                uploadStatus: result.status === 'failed' ? 'failed' : result.duplicate ? 'duplicate' : 'uploaded',
                documentId: result.document_id,
                error: result.error,
                pipelineStatus: result.document_id ? result.status : null,
              }
            : e
        )
      );

      if (result.document_id && !isTerminalStatus(result.status)) {
        pollPipelineStatus(key, result.document_id);
      }
    });

    onIngested?.();
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFiles(e.dataTransfer.files);
    }
  };

  const clearEntries = () => {
    Object.values(pollersRef.current).forEach(clearInterval);
    pollersRef.current = {};
    setEntries([]);
  };

  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle>Universal Document Ingestion</CardTitle>
        {entries.length > 0 && (
          <Button variant="ghost" size="sm" onClick={clearEntries}>
            <Trash2 className="h-3.5 w-3.5 mr-1.5" /> Clear
          </Button>
        )}
      </CardHeader>
      <CardContent className="space-y-4">
        {connectivityError && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-md flex items-start gap-2 text-sm text-red-700">
            <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
            <div>{connectivityError}</div>
          </div>
        )}

        <div
          className={`border-2 border-dashed rounded-lg p-10 text-center transition-colors cursor-pointer
            ${isDragging ? 'border-blue-500 bg-blue-50' : 'border-slate-300 hover:border-slate-400 bg-slate-50'}`}
          onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          onClick={() => document.getElementById('file-upload').click()}
        >
          <UploadCloud className="mx-auto h-10 w-10 text-slate-500 mb-3" />
          <h3 className="text-base font-medium text-slate-800">Drag &amp; Drop Files</h3>
          <p className="text-xs text-slate-500 mt-2">
            PDF, DOCX, XLSX, CSV, images, HTML, EML, DXF — or a .zip for folder-style batches
          </p>
          <input
            id="file-upload"
            type="file"
            multiple
            className="hidden"
            onChange={(e) => e.target.files && handleFiles(e.target.files)}
          />
          <Button variant="outline" className="mt-5">Browse Files</Button>
        </div>

        {entries.length > 0 && (
          <div className="space-y-2 max-h-[420px] overflow-y-auto">
            {entries.map((entry) => (
              <EntryRow key={entry.key} entry={entry} />
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function EntryRow({ entry }) {
  const { filename, size, uploadStatus, documentId, error, pipelineStatus } = entry;

  return (
    <div className="border border-slate-200 rounded-lg p-3 bg-white">
      <div className="flex items-center gap-3">
        <div className="h-8 w-8 rounded bg-blue-100 flex items-center justify-center text-blue-600 shrink-0">
          <File className="h-4 w-4" />
        </div>
        <div className="flex-1 min-w-0">
          <h4 className="text-sm font-medium text-slate-800 truncate">{filename}</h4>
          <p className="text-xs text-slate-500">{formatSize(size)}</p>
        </div>
        <UploadStatusIcon status={uploadStatus} />
      </div>

      {uploadStatus === 'failed' && error && (
        <div className="mt-2 text-xs text-red-600 flex items-start gap-1.5">
          <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" /> {error}
        </div>
      )}

      {uploadStatus === 'duplicate' && (
        <div className="mt-2 text-xs text-amber-700 flex items-center gap-1.5">
          <Copy className="h-3.5 w-3.5 shrink-0" /> Duplicate content — already ingested as this document
        </div>
      )}

      {documentId && (
        <div className="mt-2 flex items-center gap-2 flex-wrap">
          <span className="text-[11px] text-slate-400 font-mono">{documentId}</span>
          {pipelineStatus && <StatusBadge status={pipelineStatus} />}
          {isFailedStatus(pipelineStatus) && (
            <span className="text-xs text-red-600">See document detail below for the error.</span>
          )}
        </div>
      )}
    </div>
  );
}

function UploadStatusIcon({ status }) {
  if (status === 'uploading') return <Loader2 className="h-4 w-4 text-blue-600 animate-spin shrink-0" />;
  if (status === 'failed') return <XCircle className="h-4 w-4 text-red-600 shrink-0" />;
  if (status === 'duplicate') return <Copy className="h-4 w-4 text-amber-600 shrink-0" />;
  return <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />;
}
