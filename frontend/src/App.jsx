import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { AppLayout } from './layouts/AppLayout';
import { DashboardView } from './features/dashboard/DashboardView';
import { KnowledgeView } from './features/knowledge/KnowledgeView';
import { CopilotView } from './features/copilot/CopilotView';
import { MaintenanceView } from './features/maintenance/MaintenanceView';
import { ComplianceView } from './features/compliance/ComplianceView';
import { InsightsView } from './features/insights/InsightsView';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<AppLayout />}>
          <Route index element={<DashboardView />} />
          <Route path="knowledge" element={<KnowledgeView />} />
          <Route path="copilot" element={<CopilotView />} />
          <Route path="maintenance" element={<MaintenanceView />} />
          <Route path="compliance" element={<ComplianceView />} />
          <Route path="insights" element={<InsightsView />} />
          <Route path="library" element={<KnowledgeView />} /> {/* Fallback to KnowledgeView for now */}
          <Route path="*" element={<div className="flex h-full items-center justify-center text-slate-500">Page not found</div>} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
