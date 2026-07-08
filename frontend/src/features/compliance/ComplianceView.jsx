import React, { useEffect, useState } from 'react';
import { api } from '../../mocks/api';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/Table';
import { AlertCircle, FileCheck, ShieldAlert, Download } from 'lucide-react';
import { Button } from '../../components/ui/Button';

export function ComplianceView() {
  const [gaps, setGaps] = useState(null);

  useEffect(() => {
    async function loadData() {
      const data = await api.getComplianceGaps();
      setGaps(data);
    }
    loadData();
  }, []);

  return (
    <div className="space-y-6 pb-8">
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 m-0">Quality & Regulatory Compliance</h1>
          <p className="text-slate-500 m-0 mt-1">Continuous compliance monitoring and gap analysis.</p>
        </div>
        <Button className="gap-2 shrink-0">
          <FileCheck className="h-4 w-4" />
          Generate Evidence Package
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <Card>
            <CardHeader>
              <CardTitle>Compliance Gap Details</CardTitle>
            </CardHeader>
            <CardContent>
              {!gaps ? (
                <div className="h-64 animate-pulse bg-slate-100 rounded-xl" />
              ) : (
                <div className="space-y-4">
                  {gaps.map((gap) => (
                    <div key={gap.id} className="border border-slate-200 rounded-lg p-4 bg-slate-50 hover:bg-slate-100 transition-colors">
                      <div className="flex justify-between items-start mb-3">
                        <div className="flex items-center gap-2">
                          <ShieldAlert className={`h-5 w-5 ${gap.severity === 'High' ? 'text-red-600' : gap.severity === 'Medium' ? 'text-amber-600' : 'text-blue-600'}`} />
                          <h3 className="font-semibold text-slate-900">{gap.regulation}</h3>
                        </div>
                        <Badge variant={gap.severity === 'High' ? 'destructive' : gap.severity === 'Medium' ? 'warning' : 'primary'}>
                          {gap.severity} Risk
                        </Badge>
                      </div>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm mb-4">
                        <div>
                          <div className="text-slate-500 mb-1">Equipment / Scope</div>
                          <div className="text-slate-700 font-medium">{gap.equipment}</div>
                        </div>
                        <div>
                          <div className="text-slate-500 mb-1">Status</div>
                          <div className="text-slate-700">{gap.status}</div>
                        </div>
                      </div>
                      
                      <div className="bg-white rounded p-3 mb-4 border border-slate-200 text-sm">
                        <div className="text-slate-500 mb-1">Deviation</div>
                        <div className="text-slate-900">{gap.deviation}</div>
                      </div>

                      <div className="bg-indigo-50 rounded p-3 border border-indigo-200 text-sm flex gap-3 items-start">
                        <AlertCircle className="h-4 w-4 text-indigo-600 shrink-0 mt-0.5" />
                        <div>
                          <div className="text-indigo-600 font-medium mb-1">AI Remediation Suggestion</div>
                          <div className="text-slate-700">{gap.remediation}</div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        <div className="lg:col-span-1 space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Regulation Heatmap</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <HeatmapRow label="OSHA 1910.119 (PSM)" score={82} />
                <HeatmapRow label="EPA Clean Air Act" score={95} />
                <HeatmapRow label="ISO 9001:2015" score={68} />
                <HeatmapRow label="Factory Act" score={100} />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent Audit Evidence</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <EvidenceDoc title="Q2 Emissions Report" date="2026-06-30" />
              <EvidenceDoc title="Safety Valve Certs (Plant A)" date="2026-05-15" />
              <EvidenceDoc title="Operator Training Logs" date="2026-04-20" />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

function HeatmapRow({ label, score }) {
  const getGradient = (s) => {
    if (s === 100) return 'from-emerald-600 to-emerald-400';
    if (s > 80) return 'from-emerald-500 to-amber-500';
    return 'from-amber-500 to-red-500';
  };

  return (
    <div>
      <div className="flex justify-between text-sm mb-1">
        <span className="text-slate-700">{label}</span>
        <span className="font-mono text-slate-500">{score}%</span>
      </div>
      <div className="h-2 w-full bg-slate-200 rounded-full overflow-hidden">
        <div 
          className={`h-full bg-gradient-to-r ${getGradient(score)}`} 
          style={{ width: `${score}%` }}
        />
      </div>
    </div>
  );
}

function EvidenceDoc({ title, date }) {
  return (
    <div className="flex justify-between items-center p-2 hover:bg-slate-50 rounded transition-colors group cursor-pointer border border-transparent hover:border-slate-200">
      <div>
        <div className="text-sm font-medium text-slate-800">{title}</div>
        <div className="text-xs text-slate-500 font-mono">{date}</div>
      </div>
      <Button variant="ghost" size="icon" className="h-8 w-8 text-slate-400 opacity-0 group-hover:opacity-100 transition-opacity">
        <Download className="h-4 w-4" />
      </Button>
    </div>
  );
}
