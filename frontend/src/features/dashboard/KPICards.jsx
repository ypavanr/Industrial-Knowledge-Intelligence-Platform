import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../../components/ui/Card';
import { FileText, Share2, ShieldAlert, AlertTriangle, Clock } from 'lucide-react';
import { cn } from '../../utils/classnames';

export function KPICards({ data }) {
  if (!data) return <div className="grid grid-cols-2 md:grid-cols-5 gap-4 animate-pulse"><div className="h-24 bg-slate-100 rounded-xl col-span-1"></div></div>;

  const kpis = [
    { title: 'Ingested Docs', value: data.totalDocuments.toLocaleString(), icon: FileText, color: 'text-blue-600' },
    { title: 'KG Entities', value: data.kgEntities.toLocaleString(), icon: Share2, color: 'text-indigo-600' },
    { title: 'Compliance Gaps', value: data.openComplianceGaps, icon: ShieldAlert, color: 'text-red-600' },
    { title: 'Active RCAs', value: data.activeRCA, icon: AlertTriangle, color: 'text-amber-600' },
    { title: 'Unplanned Downtime', value: `${data.unplannedDowntimeHours}h`, sub: `${data.downtimeTrend}%`, icon: Clock, color: 'text-emerald-600' }
  ];

  return (
    <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
      {kpis.map((kpi, idx) => (
        <Card key={idx} className="bg-white border-slate-200 shadow-sm">
          <CardHeader className="flex flex-row items-center justify-between pb-2 pt-4 px-4 space-y-0">
            <CardTitle className="text-sm font-medium text-slate-500">{kpi.title}</CardTitle>
            <kpi.icon className={cn("h-4 w-4", kpi.color)} />
          </CardHeader>
          <CardContent className="px-4 pb-4">
            <div className="text-2xl font-bold font-mono text-slate-900">{kpi.value}</div>
            {kpi.sub && (
              <p className="text-xs text-slate-500 mt-1">
                <span className={kpi.downtimeTrend > 0 ? 'text-red-600' : 'text-emerald-600'}>{kpi.sub}</span> from last month
              </p>
            )}
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
