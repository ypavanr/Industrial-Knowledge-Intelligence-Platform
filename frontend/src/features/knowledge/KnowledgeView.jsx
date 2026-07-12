import React, { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../mocks/api';
import { listDocuments } from '../../services/backendApi';
import { IngestionZone } from './IngestionZone';
import { GraphVisualization } from './GraphVisualization';
import { DocumentTable } from './DocumentTable';

// Auto-refresh the document list while anything is still mid-pipeline, so
// stage changes (parsed -> classified -> metadata_extracted) show up without
// the user having to click Refresh manually.
const AUTO_REFRESH_MS = 5000;

function hasInFlightDocuments(items) {
  return items?.some((doc) => doc.status !== 'metadata_extracted' && !doc.status.endsWith('_failed'));
}

export function KnowledgeView() {
  const [graphData, setGraphData] = useState(null);
  const [documents, setDocuments] = useState(null);
  const [documentsTotal, setDocumentsTotal] = useState(null);
  const [documentsLoading, setDocumentsLoading] = useState(false);
  const [documentsError, setDocumentsError] = useState(null);
  const autoRefreshRef = useRef(null);

  const loadDocuments = useCallback(async () => {
    setDocumentsLoading(true);
    try {
      const response = await listDocuments({ pageSize: 50 });
      setDocuments(response.items);
      setDocumentsTotal(response.total);
      setDocumentsError(null);
    } catch (err) {
      console.error('[Knowledge] Failed to load documents:', err);
      setDocumentsError(err);
    } finally {
      setDocumentsLoading(false);
    }
  }, []);

  useEffect(() => {
    async function loadInitialData() {
      api.getKnowledgeGraph().then(setGraphData);
      await loadDocuments();
    }
    loadInitialData();
  }, [loadDocuments]);

  // Auto-refresh only while something is actively moving through the pipeline.
  useEffect(() => {
    if (hasInFlightDocuments(documents)) {
      autoRefreshRef.current = setInterval(loadDocuments, AUTO_REFRESH_MS);
      return () => clearInterval(autoRefreshRef.current);
    }
  }, [documents, loadDocuments]);

  return (
    <div className="space-y-6 pb-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 m-0">Universal Knowledge Ingestion</h1>
        <p className="text-slate-500 m-0 mt-1">Ingest unstructured data to automatically populate the industrial knowledge graph.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1">
          <IngestionZone onIngested={loadDocuments} />
        </div>
        <div className="lg:col-span-2 h-[450px]">
          <GraphVisualization data={graphData} />
        </div>
      </div>

      <DocumentTable
        items={documents}
        total={documentsTotal}
        loading={documentsLoading}
        error={documentsError}
        onRefresh={loadDocuments}
      />
    </div>
  );
}
