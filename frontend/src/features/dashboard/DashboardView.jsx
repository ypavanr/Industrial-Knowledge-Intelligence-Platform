import React, { useEffect, useState } from 'react';
import { api } from '../../mocks/api';
import { KPICards } from './KPICards';
import { TrendCharts } from './TrendCharts';
import { EquipmentGrid } from './EquipmentGrid';
import { Button } from '../../components/ui/Button';
import { Sparkles } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export function DashboardView() {
  const [data, setData] = useState(null);
  const [equipment, setEquipment] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    async function loadData() {
      const [dbData, eqData] = await Promise.all([
        api.getDashboardKPIs(),
        api.getEquipmentStatus()
      ]);
      setData(dbData);
      setEquipment(eqData);
    }
    loadData();
  }, []);

  return (
    <div className="space-y-6 pb-8">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-100 m-0">Plant Overview</h1>
          <p className="text-slate-400 m-0 mt-1">UnifiedAsset operational intelligence dashboard.</p>
        </div>
        <Button onClick={() => navigate('/copilot')} className="gap-2 shrink-0 shadow-industrial-lg shadow-blue-500/20">
          <Sparkles className="h-4 w-4" />
          Ask Expert Copilot
        </Button>
      </div>

      <KPICards data={data?.kpis} />
      
      <TrendCharts 
        downtime={data?.downtimeTrend} 
        ingestion={data?.ingestionTrend} 
      />
      
      <EquipmentGrid equipment={equipment} />
    </div>
  );
}
