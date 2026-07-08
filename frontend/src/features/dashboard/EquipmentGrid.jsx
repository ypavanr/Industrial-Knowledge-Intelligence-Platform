import React from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { cn } from '../../utils/classnames';
import { Link } from 'react-router-dom';
import { Activity } from 'lucide-react';

export function EquipmentGrid({ equipment }) {
  if (!equipment) return null;

  return (
    <Card className="mt-6">
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle>Asset Health Heatmap</CardTitle>
        <Badge variant="outline" className="font-mono text-xs">{equipment.length} Assets Tracked</Badge>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-3">
          {equipment.map(eq => (
            <Link key={eq.id} to={`/maintenance?asset=${eq.id}`}>
              <div 
                className={cn(
                  "flex flex-col p-3 rounded-md border transition-all hover:-translate-y-1 hover:shadow-md group",
                  eq.status === 'critical' ? 'bg-red-950/30 border-red-900/50 hover:border-red-500' :
                  eq.status === 'warning' ? 'bg-amber-950/30 border-amber-900/50 hover:border-amber-500' :
                  'bg-emerald-950/30 border-emerald-900/50 hover:border-emerald-500'
                )}
              >
                <div className="flex justify-between items-start mb-2">
                  <span className="text-xs font-mono text-slate-400 group-hover:text-slate-300">{eq.id}</span>
                  <Activity className={cn(
                    "h-3 w-3",
                    eq.status === 'critical' ? 'text-red-400' :
                    eq.status === 'warning' ? 'text-amber-400' : 'text-emerald-400'
                  )} />
                </div>
                <div className="text-sm font-semibold text-slate-200 truncate">{eq.name}</div>
                <div className="mt-2 flex justify-between items-end">
                  <span className="text-xs text-slate-500">Score</span>
                  <span className={cn(
                    "font-bold font-mono",
                    eq.healthScore < 50 ? 'text-red-400' :
                    eq.healthScore < 80 ? 'text-amber-400' : 'text-emerald-400'
                  )}>
                    {eq.healthScore}%
                  </span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
