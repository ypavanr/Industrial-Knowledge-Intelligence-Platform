import {
  equipment,
  documents,
  dashboardKPIs,
  downtimeTrendData,
  ingestionTrendData,
  complianceGaps,
  lessonsLearned,
  rcaInvestigations,
  knowledgeGraphData
} from './db';

const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));

export const api = {
  // Dashboard
  getDashboardKPIs: async () => {
    await delay(600);
    return {
      kpis: dashboardKPIs,
      downtimeTrend: downtimeTrendData,
      ingestionTrend: ingestionTrendData
    };
  },

  // Equipment / Maintenance
  getEquipmentStatus: async () => {
    await delay(800);
    return equipment;
  },
  
  getEquipmentById: async (id) => {
    await delay(400);
    return equipment.find(e => e.id === id);
  },

  // Documents
  getDocuments: async () => {
    await delay(900);
    return documents;
  },

  uploadDocument: async (file) => {
    await delay(2000);
    return { success: true, message: 'Document ingested successfully', id: 'DOC-NEW' };
  },

  // Knowledge Graph
  getKnowledgeGraph: async () => {
    await delay(1200);
    return knowledgeGraphData;
  },

  // Copilot (RAG Chat)
  askCopilot: async (query, context = {}) => {
    await delay(1500); // Simulate AI generation time
    
    // Simple mock routing based on keywords
    const lowerQuery = query.toLowerCase();
    
    if (lowerQuery.includes('compressor') || lowerQuery.includes('c-204')) {
      return {
        answer: "Based on the recent vibration analysis report from July 6th, Compressor C-204 experienced a high vibration trip due to premature bearing wear. An RCA is currently in progress (RCA-1042). I recommend reviewing the alignment and lubrication records.",
        confidence: 0.92,
        citations: [
          { id: 'DOC-2026-081', title: 'Compressor C-204 Vibration Analysis Report', snippet: '...high vibration trip recorded at 14:32. Preliminary inspection shows bearing wear...' },
          { id: 'RCA-1042', title: 'Compressor C-204 High Vibration Trip (In Progress)' }
        ]
      };
    }
    
    if (lowerQuery.includes('compliance') || lowerQuery.includes('gap')) {
      return {
        answer: "There are currently 3 open compliance gaps. The most critical one is a missing annual relief valve testing record for Primary Reactor R-501 (OSHA 1910.119 PSM).",
        confidence: 0.95,
        citations: [
          { id: 'GAP-001', title: 'Missing RV test record for R-501' }
        ]
      };
    }

    // Default response
    return {
      answer: "I can help you analyze equipment health, retrieve documents, and troubleshoot issues. Could you provide a specific equipment ID or document you're looking for?",
      confidence: 0.85,
      citations: []
    };
  },

  // Compliance
  getComplianceGaps: async () => {
    await delay(700);
    return complianceGaps;
  },

  // Insights / Lessons Learned
  getLessonsLearned: async () => {
    await delay(800);
    return lessonsLearned;
  },

  // RCA
  getRCAInvestigations: async () => {
    await delay(700);
    return rcaInvestigations;
  }
};
