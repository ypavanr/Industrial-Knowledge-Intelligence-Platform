import React, { useEffect, useState } from 'react';
import { api } from '../../mocks/api';
import { IngestionZone } from './IngestionZone';
import { GraphVisualization } from './GraphVisualization';
import { DocumentTable } from './DocumentTable';

export function KnowledgeView() {
  const [graphData, setGraphData] = useState(null);
  const [documents, setDocuments] = useState(null);

  useEffect(() => {
    async function loadData() {
      const [gd, docs] = await Promise.all([
        api.getKnowledgeGraph(),
        api.getDocuments()
      ]);
      setGraphData(gd);
      setDocuments(docs);
    }
    loadData();
  }, []);

  return (
    <div className="space-y-6 pb-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 m-0">Universal Knowledge Ingestion</h1>
        <p className="text-slate-500 m-0 mt-1">Ingest unstructured data to automatically populate the industrial knowledge graph.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1">
          <IngestionZone />
        </div>
        <div className="lg:col-span-2 h-[450px]">
          <GraphVisualization data={graphData} />
        </div>
      </div>

      <DocumentTable documents={documents} />
    </div>
  );
}
