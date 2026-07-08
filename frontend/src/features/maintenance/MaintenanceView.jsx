import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api } from '../../mocks/api';
import { AssetDetail } from './AssetDetail';
import { RCABuilder } from './RCABuilder';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/Tabs';

export function MaintenanceView() {
  const [searchParams] = useSearchParams();
  const assetId = searchParams.get('asset') || 'EQ-COMP-C204';
  
  const [asset, setAsset] = useState(null);
  const [rcas, setRCAs] = useState(null);

  useEffect(() => {
    async function loadData() {
      const [eq, rcaData] = await Promise.all([
        api.getEquipmentById(assetId),
        api.getRCAInvestigations()
      ]);
      setAsset(eq);
      setRCAs(rcaData);
    }
    loadData();
  }, [assetId]);

  return (
    <div className="space-y-6 pb-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-100 m-0">Maintenance & RCA</h1>
        <p className="text-slate-400 m-0 mt-1">Asset intelligence, predictive maintenance, and root cause analysis.</p>
      </div>

      <Tabs defaultValue="asset" className="w-full">
        <TabsList className="mb-4">
          <TabsTrigger value="asset">Asset Overview</TabsTrigger>
          <TabsTrigger value="rca">Root Cause Analysis</TabsTrigger>
          <TabsTrigger value="schedule">Maintenance Schedule</TabsTrigger>
        </TabsList>
        
        <TabsContent value="asset">
          <AssetDetail asset={asset} />
        </TabsContent>
        
        <TabsContent value="rca">
          <RCABuilder investigations={rcas} />
        </TabsContent>
        
        <TabsContent value="schedule">
          <div className="h-64 flex items-center justify-center border border-dashed border-slate-700 rounded-xl bg-slate-900/50">
            <p className="text-slate-400">Maintenance schedule Gantt view simulation...</p>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
