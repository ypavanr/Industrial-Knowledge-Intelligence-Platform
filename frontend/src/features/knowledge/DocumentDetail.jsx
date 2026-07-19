import React, { useState } from 'react';
import { getStageOutput } from '../../services/backendApi';
import { Badge } from '../../components/ui/Badge';
import { AlertCircle, Clock } from 'lucide-react';

const ENTITY_LABELS = {
  equipment_tag: 'Equipment',
  vendor_name: 'Vendor',
  part_number: 'Part Number',
  location: 'Location',
  date: 'Date',
  po_number: 'PO Number',
};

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
  const [selectedStage, setSelectedStage] = useState(null);
  const [stageData, setStageData] = useState(null);
  const [loadingStage, setLoadingStage] = useState(false);
  const [stageError, setStageError] = useState(null);

  const fetchStageOutput = async (stageName) => {
    if (selectedStage === stageName) return;
    
    setSelectedStage(stageName);
    setLoadingStage(true);
    setStageError(null);
    
    try {
      const data = await getStageOutput(detail.id || detail.document_id, stageName);
      setStageData(data);
    } catch (err) {
      setStageError(err.message || 'Failed to load output for this stage');
      setStageData(null);
    } finally {
      setLoadingStage(false);
    }
  };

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

  const ext = detail.extraction_result;
  const entities = ext?.entities || [];
  const tablesCount = ext?.tables?.length || 0;
  const validationFlags = ext?.validation_flags || {};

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
              ? `${detail.classification} (${Math.round(detail.classification_confidence || 0)}%)`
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

      {ext && (
        <div>
          <h5 className="font-semibold text-slate-700 mb-2">Extraction Results</h5>
          <div className="bg-white rounded-md border border-slate-200 p-4 space-y-4">
            
            {/* Entities */}
            {entities.length > 0 ? (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 pb-4 border-b border-slate-100">
                {entities.map((ent, idx) => (
                  <Info 
                    key={idx} 
                    label={ENTITY_LABELS[ent.type] || ent.type.replace('_', ' ')} 
                    value={ent.value} 
                  />
                ))}
              </div>
            ) : (
              <p className="text-slate-400 text-xs pb-2">No entities extracted.</p>
            )}

            {/* Content Summary */}
            <div className="grid grid-cols-2 gap-4 pb-4 border-b border-slate-100">
              <Info label="Tables Extracted" value={tablesCount} />
              <Info label="Text Preview" value={ext.extracted_text ? `${ext.extracted_text.substring(0, 100)}...` : '—'} />
            </div>

            {/* Validation Flags */}
            <div className="space-y-1.5">
              <div className="text-[11px] uppercase tracking-wide text-slate-400 font-medium">Validation Flags</div>
              <div className="flex flex-wrap gap-1.5">
                {ext.low_confidence && (
                  <Badge variant="warning" className="text-[10px]">Low Confidence OCR</Badge>
                )}
                {Object.keys(validationFlags).length === 0 && !ext.low_confidence && (
                  <span className="text-xs text-slate-500">None</span>
                )}
                {Object.entries(validationFlags).map(([key, val]) => (
                  <Badge key={key} variant={val ? "warning" : "outline"} className="text-[10px]">
                    {key}: {String(val)}
                  </Badge>
                ))}
              </div>
            </div>

          </div>
        </div>
      )}

      {/* Pipeline Stage JSON Viewer */}
      <div className="mt-8">
        <h5 className="font-semibold text-slate-700 mb-2">Validate Pipeline Outputs</h5>
        <div className="bg-white rounded-md border border-slate-200 p-4">
          <div className="flex flex-wrap gap-2 mb-4 pb-4 border-b border-slate-100">
            {['stage_1_ingestion', 'stage_2_page_intelligence', 'stage_3_extraction', 'stage_4_dom', 'stage_5_knowledge', 'stage_6_entities', 'stage_7_relationships', 'stage_8_graph', 'stage_9_vector'].map((stage) => (
              <button
                key={stage}
                onClick={() => fetchStageOutput(stage)}
                className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
                  selectedStage === stage 
                    ? 'bg-blue-600 text-white shadow-sm' 
                    : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                }`}
              >
                {stage.replace(/stage_\d+_/, '').replace(/_/g, ' ').toUpperCase()}
              </button>
            ))}
          </div>
          
          <div className="bg-slate-900 rounded-md p-4 min-h-[200px] max-h-[500px] overflow-auto">
            {loadingStage ? (
              <div className="text-slate-400 text-sm font-mono flex items-center justify-center h-full">Fetching JSON data...</div>
            ) : stageError ? (
              <div className="text-red-400 text-sm font-mono flex items-center justify-center h-full">{stageError}</div>
            ) : stageData ? (
              <pre className="text-green-400 text-xs font-mono whitespace-pre-wrap">
                {JSON.stringify(stageData, null, 2)}
              </pre>
            ) : (
              <div className="text-slate-500 text-sm font-mono flex items-center justify-center h-full">Select a stage to view its raw JSON output</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
