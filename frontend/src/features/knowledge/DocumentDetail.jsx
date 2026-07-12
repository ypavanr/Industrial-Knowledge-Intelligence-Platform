import React from 'react';
import { Badge } from '../../components/ui/Badge';
import { AlertCircle, Clock } from 'lucide-react';

const METADATA_FIELDS = [
  ['equipment', 'Equipment'],
  ['asset_id', 'Asset ID'],
  ['machine', 'Machine'],
  ['part_number', 'Part Number'],
  ['vendor', 'Vendor'],
  ['department', 'Department'],
  ['failure_type', 'Failure Type'],
  ['work_order', 'Work Order'],
  ['serial_number', 'Serial Number'],
  ['drawing_number', 'Drawing Number'],
  ['doc_date', 'Date'],
  ['revision', 'Revision'],
  ['technician', 'Technician'],
  ['plant', 'Plant'],
  ['location', 'Location'],
];

function formatBytes(bytes) {
  if (bytes == null) return '—';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}

function EventStatusPill({ status }) {
  const variant = status === 'success' ? 'success' : status === 'failed' ? 'destructive' : 'warning';
  return <Badge variant={variant} className="text-[10px]">{status}</Badge>;
}

function Info({ label, value }) {
  return (
    <div>
      <div className="text-[11px] uppercase tracking-wide text-slate-400 font-medium">{label}</div>
      <div className="text-slate-800 mt-0.5">{value ?? '—'}</div>
    </div>
  );
}

export function DocumentDetail({ detail, loading, error }) {
  if (loading) return <div className="p-4 text-sm text-slate-500">Loading detail…</div>;
  if (error) {
    return (
      <div className="p-4 text-sm text-red-600 flex items-center gap-2">
        <AlertCircle className="h-4 w-4 shrink-0" />
        Failed to load detail: {error.message}
      </div>
    );
  }
  if (!detail) return null;

  const metadata = detail.metadata;
  const populatedMetadata = metadata ? METADATA_FIELDS.filter(([key]) => metadata[key] != null) : [];
  const extraEntries = metadata ? Object.entries(metadata.extra_metadata || {}).filter(([, v]) => v != null) : [];

  return (
    <div className="p-5 bg-slate-50 border-t border-slate-200 space-y-5 text-sm">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Info label="MIME Type" value={detail.mime_type} />
        <Info label="Size" value={formatBytes(detail.file_size_bytes)} />
        <Info label="Parseable" value={detail.parseable ? 'Yes' : 'No'} />
        <Info
          label="Classification"
          value={
            detail.classification
              ? `${detail.classification} (${Math.round((detail.classification_confidence || 0) * 100)}%)`
              : '—'
          }
        />
      </div>

      <div>
        <h5 className="font-semibold text-slate-700 mb-2 flex items-center gap-1.5">
          <Clock className="h-3.5 w-3.5" /> Pipeline History
        </h5>
        <ol className="space-y-1.5">
          {detail.pipeline_events.map((event, i) => (
            <li key={i} className="flex items-start gap-2 bg-white rounded-md border border-slate-200 px-3 py-2">
              <EventStatusPill status={event.status} />
              <div className="flex-1 min-w-0">
                <div className="text-slate-800 font-medium">{event.stage}</div>
                <div className="text-[11px] text-slate-400 font-mono">{event.created_at}</div>
                {event.error_message && (
                  <div className="text-xs text-red-600 mt-1 break-words">{event.error_message}</div>
                )}
              </div>
            </li>
          ))}
        </ol>
      </div>

      {metadata && (
        <div>
          <h5 className="font-semibold text-slate-700 mb-2">Extracted Metadata</h5>
          {populatedMetadata.length === 0 && extraEntries.length === 0 ? (
            <p className="text-slate-400 text-xs">No fields extracted yet.</p>
          ) : (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 bg-white rounded-md border border-slate-200 p-3">
              {populatedMetadata.map(([key, label]) => (
                <Info key={key} label={label} value={metadata[key]} />
              ))}
              {extraEntries.length > 0 && (
                <div className="col-span-2 md:col-span-4">
                  <div className="text-[11px] uppercase tracking-wide text-slate-400 font-medium mb-1">
                    Extra (not in fixed schema)
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {extraEntries.map(([key, value]) => (
                      <Badge key={key} variant="outline" className="text-[10px]">
                        {key}: {String(value)}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
          {(metadata.safety_tags?.length > 0 || metadata.quality_tags?.length > 0) && (
            <div className="flex flex-wrap gap-1.5 mt-2">
              {metadata.safety_tags?.map((tag) => (
                <Badge key={`safety-${tag}`} variant="destructive" className="text-[10px]">
                  ⚠ {tag}
                </Badge>
              ))}
              {metadata.quality_tags?.map((tag) => (
                <Badge key={`quality-${tag}`} variant="primary" className="text-[10px]">
                  {tag}
                </Badge>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
