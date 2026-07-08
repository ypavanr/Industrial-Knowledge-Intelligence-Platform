import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/Tabs';
import { Activity, Settings, Wrench, AlertTriangle, Cpu } from 'lucide-react';

export function AssetDetail({ asset }) {
  if (!asset) return <div className="h-[400px] bg-slate-900 animate-pulse rounded-xl" />;

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-start bg-slate-900 border border-slate-800 p-6 rounded-xl shadow-sm">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <h2 className="text-2xl font-bold text-slate-100 m-0">{asset.name}</h2>
            <Badge variant={asset.status === 'critical' ? 'destructive' : asset.status === 'warning' ? 'warning' : 'success'}>
              {asset.status.toUpperCase()}
            </Badge>
          </div>
          <div className="text-sm font-mono text-slate-400">{asset.id} • {asset.location}</div>
        </div>
        <div className="text-right">
          <div className="text-sm text-slate-400 mb-1">Health Score</div>
          <div className={`text-3xl font-bold font-mono ${asset.healthScore < 50 ? 'text-red-400' : asset.healthScore < 80 ? 'text-amber-400' : 'text-emerald-400'}`}>
            {asset.healthScore}%
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-2">
          <Card className="h-full">
            <CardHeader className="border-b border-slate-800 pb-4">
              <Tabs defaultValue="history">
                <TabsList className="bg-transparent border-b border-slate-800 w-full justify-start rounded-none p-0 h-auto">
                  <TabsTrigger value="history" className="rounded-none border-b-2 border-transparent data-[state=active]:border-blue-500 data-[state=active]:bg-transparent px-4 py-2">History & Findings</TabsTrigger>
                  <TabsTrigger value="params" className="rounded-none border-b-2 border-transparent data-[state=active]:border-blue-500 data-[state=active]:bg-transparent px-4 py-2">Operating Params</TabsTrigger>
                </TabsList>
                
                <TabsContent value="history" className="pt-6">
                  <div className="space-y-4">
                    <HistoryItem icon={AlertTriangle} color="text-amber-400" title="High Vibration Alarm" date="2026-07-06" desc="Trip threshold exceeded on drive-end bearing." />
                    <HistoryItem icon={Wrench} color="text-blue-400" title="PM: Filter Replacement" date="2026-06-15" desc="Replaced lube oil filters as per 4000hr schedule." />
                    <HistoryItem icon={Settings} color="text-slate-400" title="OEM Manual Update" date="2026-01-10" desc="New tightening torques for casing bolts indexed." />
                  </div>
                </TabsContent>
                
                <TabsContent value="params" className="pt-6">
                  <div className="grid grid-cols-2 gap-4">
                    <ParamCard label="Inlet Pressure" value="4.2 bar" status="normal" />
                    <ParamCard label="Discharge Temp" value="142 °C" status="warning" />
                    <ParamCard label="Vibration (DE)" value="12.5 mm/s" status="critical" />
                    <ParamCard label="Lube Oil Press" value="2.1 bar" status="normal" />
                  </div>
                </TabsContent>
              </Tabs>
            </CardHeader>
          </Card>
        </div>

        <div className="md:col-span-1">
          <Card className="border-amber-900/30 bg-amber-950/10 h-full">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-amber-500">
                <Cpu className="h-5 w-5" />
                Predictive Maintenance
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div>
                <div className="text-sm text-slate-400 mb-1">Predicted Failure Window</div>
                <div className="text-lg font-bold text-slate-200">{asset.predictedFailure}</div>
              </div>
              
              <div className="space-y-2">
                <div className="text-sm font-medium text-slate-300">Contributing Factors</div>
                <div className="bg-slate-900 rounded p-3 space-y-2 border border-slate-800">
                  <Factor label="Recent Work Orders" weight="30%" />
                  <Factor label="Vibration Trend" weight="55%" />
                  <Factor label="OEM Service Bulletin" weight="15%" />
                </div>
              </div>

              <div>
                <div className="text-sm font-medium text-slate-300 mb-2">Recommended Action</div>
                <div className="text-sm text-blue-300 bg-blue-950/30 p-3 rounded border border-blue-900/50">
                  Schedule bearing inspection and potential replacement during next planned outage.
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

function HistoryItem({ icon: Icon, color, title, date, desc }) {
  return (
    <div className="flex gap-4 p-3 rounded-lg hover:bg-slate-800/50 transition-colors">
      <div className={`mt-1 bg-slate-900 p-2 rounded border border-slate-700 h-8 w-8 flex items-center justify-center shrink-0 ${color}`}>
        <Icon className="h-4 w-4" />
      </div>
      <div>
        <div className="flex justify-between items-start gap-4">
          <h4 className="text-sm font-medium text-slate-200">{title}</h4>
          <span className="text-xs text-slate-500 font-mono shrink-0">{date}</span>
        </div>
        <p className="text-sm text-slate-400 mt-1">{desc}</p>
      </div>
    </div>
  );
}

function ParamCard({ label, value, status }) {
  return (
    <div className={`p-4 rounded-lg border ${status === 'critical' ? 'border-red-900/50 bg-red-950/20' : status === 'warning' ? 'border-amber-900/50 bg-amber-950/20' : 'border-slate-800 bg-slate-900/50'}`}>
      <div className="text-xs text-slate-400 mb-1">{label}</div>
      <div className={`text-xl font-bold font-mono ${status === 'critical' ? 'text-red-400' : status === 'warning' ? 'text-amber-400' : 'text-slate-200'}`}>{value}</div>
    </div>
  );
}

function Factor({ label, weight }) {
  return (
    <div className="flex justify-between items-center text-xs">
      <span className="text-slate-400">{label}</span>
      <span className="text-slate-500 font-mono">{weight}</span>
    </div>
  );
}
