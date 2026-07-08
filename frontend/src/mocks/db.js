export const equipment = [
  { id: 'EQ-COMP-C204', name: 'Compressor C-204', type: 'Compressor', status: 'critical', healthScore: 42, lastMaintenance: '2026-06-15', location: 'Plant A, Unit 2', predictedFailure: '3 days' },
  { id: 'EQ-PUMP-P101', name: 'Feed Pump P-101', type: 'Pump', status: 'warning', healthScore: 78, lastMaintenance: '2026-07-01', location: 'Plant A, Unit 1', predictedFailure: '14 days' },
  { id: 'EQ-HEAT-H305', name: 'Heat Exchanger H-305', type: 'Exchanger', status: 'healthy', healthScore: 95, lastMaintenance: '2026-02-10', location: 'Plant B, Unit 3', predictedFailure: '120 days' },
  { id: 'EQ-TURB-T001', name: 'Gas Turbine T-001', type: 'Turbine', status: 'healthy', healthScore: 88, lastMaintenance: '2026-05-20', location: 'Plant A, Unit 1', predictedFailure: '65 days' },
  { id: 'EQ-VALV-V220', name: 'Control Valve V-220', type: 'Valve', status: 'warning', healthScore: 65, lastMaintenance: '2025-11-05', location: 'Plant A, Unit 2', predictedFailure: '21 days' },
  { id: 'EQ-MOTR-M404', name: 'Induction Motor M-404', type: 'Motor', status: 'healthy', healthScore: 92, lastMaintenance: '2026-04-12', location: 'Plant C, Unit 1', predictedFailure: '90 days' },
  { id: 'EQ-BLOW-B102', name: 'Air Blower B-102', type: 'Blower', status: 'critical', healthScore: 35, lastMaintenance: '2025-08-30', location: 'Plant B, Unit 2', predictedFailure: '1 day' },
  { id: 'EQ-REAC-R501', name: 'Primary Reactor R-501', type: 'Reactor', status: 'healthy', healthScore: 98, lastMaintenance: '2026-01-15', location: 'Plant A, Unit 3', predictedFailure: '150 days' },
  { id: 'EQ-CONV-C901', name: 'Belt Conveyor C-901', type: 'Conveyor', status: 'warning', healthScore: 72, lastMaintenance: '2026-06-25', location: 'Plant C, Unit 2', predictedFailure: '30 days' },
  { id: 'EQ-FILT-F302', name: 'Gas Filter F-302', type: 'Filter', status: 'healthy', healthScore: 85, lastMaintenance: '2026-05-01', location: 'Plant A, Unit 1', predictedFailure: '45 days' },
  { id: 'EQ-COMP-C205', name: 'Compressor C-205', type: 'Compressor', status: 'healthy', healthScore: 91, lastMaintenance: '2026-06-10', location: 'Plant A, Unit 2', predictedFailure: '100 days' },
  { id: 'EQ-PUMP-P102', name: 'Feed Pump P-102', type: 'Pump', status: 'healthy', healthScore: 89, lastMaintenance: '2026-07-02', location: 'Plant A, Unit 1', predictedFailure: '110 days' },
  { id: 'EQ-BOIL-B001', name: 'Steam Boiler B-001', type: 'Boiler', status: 'warning', healthScore: 68, lastMaintenance: '2025-12-15', location: 'Plant B, Unit 1', predictedFailure: '18 days' },
  { id: 'EQ-CHIL-C401', name: 'Chiller Unit C-401', type: 'Chiller', status: 'critical', healthScore: 48, lastMaintenance: '2026-03-22', location: 'Plant C, Unit 3', predictedFailure: '5 days' },
  { id: 'EQ-GENR-G101', name: 'Backup Generator G-101', type: 'Generator', status: 'healthy', healthScore: 99, lastMaintenance: '2026-07-05', location: 'Plant A, Unit 4', predictedFailure: '200 days' },
];

export const documents = [
  { id: 'DOC-2026-081', title: 'Compressor C-204 Vibration Analysis Report', type: 'PDF', source: 'Maintenance CMS', date: '2026-07-06', status: 'Indexed', entities: ['EQ-COMP-C204', 'Vibration', 'Bearing Wear'] },
  { id: 'DOC-2026-082', title: 'OEM Manual: Feed Pump Series P', type: 'PDF', source: 'SharePoint', date: '2026-01-15', status: 'Indexed', entities: ['EQ-PUMP-P101', 'EQ-PUMP-P102', 'Seal Replacement'] },
  { id: 'DOC-2026-083', title: 'Q2 Environmental Audit - Plant A', type: 'Spreadsheet', source: 'Compliance Portal', date: '2026-06-30', status: 'Indexed', entities: ['Plant A', 'Emissions', 'Factory Act'] },
  { id: 'DOC-2026-084', title: 'Incident Report: Blower B-102 Trip', type: 'Email', source: 'Outlook Archive', date: '2026-07-07', status: 'Processing', entities: ['EQ-BLOW-B102', 'Trip', 'Electrical Fault'] },
  { id: 'DOC-2026-085', title: 'SOP: Heat Exchanger Cleaning', type: 'Word', source: 'Document Control', date: '2025-11-20', status: 'Indexed', entities: ['EQ-HEAT-H305', 'Maintenance', 'Cleaning procedure'] },
];

export const dashboardKPIs = {
  totalDocuments: 14253,
  kgEntities: 58920,
  kgRelationships: 134500,
  openComplianceGaps: 12,
  activeRCA: 4,
  unplannedDowntimeHours: 42,
  downtimeTrend: -15, // percent
  avgQueryTimeMs: 450,
};

export const downtimeTrendData = [
  { month: 'Jan', hours: 65 },
  { month: 'Feb', hours: 59 },
  { month: 'Mar', hours: 80 },
  { month: 'Apr', hours: 55 },
  { month: 'May', hours: 48 },
  { month: 'Jun', hours: 42 },
];

export const ingestionTrendData = [
  { day: 'Mon', count: 120 },
  { day: 'Tue', count: 250 },
  { day: 'Wed', count: 180 },
  { day: 'Thu', count: 310 },
  { day: 'Fri', count: 290 },
  { day: 'Sat', count: 45 },
  { day: 'Sun', count: 60 },
];

export const complianceGaps = [
  { id: 'GAP-001', regulation: 'OSHA 1910.119 (PSM)', equipment: 'Primary Reactor R-501', deviation: 'Missing annual relief valve testing record', severity: 'High', status: 'Open', remediation: 'Schedule RV test immediately and upload certification.' },
  { id: 'GAP-002', regulation: 'EPA Clean Air Act', equipment: 'Gas Turbine T-001', deviation: 'NOx emissions exceeded 15ppm limit for 2 hours', severity: 'Medium', status: 'Under Review', remediation: 'Inspect combustion tuning parameters.' },
  { id: 'GAP-003', regulation: 'ISO 9001:2015', equipment: 'Control Valve V-220', deviation: 'Calibration certificate expired', severity: 'Low', status: 'Open', remediation: 'Perform recalibration.' },
];

export const lessonsLearned = [
  { id: 'LL-2026-42', title: 'Seal failures in high-temp pumps', pattern: '3 premature seal failures in past 6 months on P-series pumps handling fluid >150C.', equipmentTypes: ['Pump'], recommendation: 'Upgrade to API Plan 53B seal flush system.' },
  { id: 'LL-2026-43', title: 'False trips during thunder storms', pattern: 'Voltage dips causing Blower VFDs to trip on under-voltage.', equipmentTypes: ['Blower', 'VFD'], recommendation: 'Adjust VFD ride-through parameter from 0.5s to 2.0s.' },
];

export const rcaInvestigations = [
  { id: 'RCA-1042', title: 'Compressor C-204 High Vibration Trip', status: 'In Progress', owner: 'J. Smith', date: '2026-07-06', equipment: 'EQ-COMP-C204' },
  { id: 'RCA-1038', title: 'Chiller Unit C-401 Loss of Cooling', status: 'Completed', owner: 'M. Chen', date: '2026-06-22', equipment: 'EQ-CHIL-C401' },
];

export const knowledgeGraphData = {
  nodes: [
    { id: 'EQ-COMP-C204', group: 'Equipment', label: 'Compressor C-204', val: 20 },
    { id: 'DOC-2026-081', group: 'Document', label: 'Vibration Report', val: 10 },
    { id: 'RCA-1042', group: 'RCA', label: 'C-204 Trip', val: 15 },
    { id: 'J. Smith', group: 'Person', label: 'J. Smith', val: 5 },
    { id: 'Bearing Wear', group: 'Concept', label: 'Bearing Wear', val: 8 },
    { id: 'High Vibration', group: 'Concept', label: 'High Vibration', val: 8 },
  ],
  links: [
    { source: 'DOC-2026-081', target: 'EQ-COMP-C204', label: 'REFERENCES' },
    { source: 'RCA-1042', target: 'EQ-COMP-C204', label: 'INVESTIGATES' },
    { source: 'J. Smith', target: 'RCA-1042', label: 'OWNS' },
    { source: 'DOC-2026-081', target: 'Bearing Wear', label: 'MENTIONS' },
    { source: 'RCA-1042', target: 'High Vibration', label: 'IDENTIFIES' },
    { source: 'High Vibration', target: 'Bearing Wear', label: 'CAUSED_BY' }
  ]
};
