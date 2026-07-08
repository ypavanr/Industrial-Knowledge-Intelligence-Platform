import React, { useState } from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Plus, BrainCircuit, GitCommit, Search, CheckCircle2 } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';

export function RCABuilder({ investigations }) {
  const [activeTab, setActiveTab] = useState('active');

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div className="flex bg-slate-900 rounded-md p-1 border border-slate-800">
          <Button variant={activeTab === 'active' ? 'secondary' : 'ghost'} size="sm" onClick={() => setActiveTab('active')}>Active RCAs</Button>
          <Button variant={activeTab === 'new' ? 'secondary' : 'ghost'} size="sm" onClick={() => setActiveTab('new')}>New Investigation</Button>
        </div>
        <div className="relative w-64">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-slate-400" />
          <Input placeholder="Search investigations..." className="pl-9 h-9" />
        </div>
      </div>

      {activeTab === 'active' ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {investigations?.map(rca => (
            <Card key={rca.id} className="cursor-pointer hover:border-blue-500 transition-colors">
              <CardHeader className="pb-3">
                <div className="flex justify-between items-start">
                  <div>
                    <CardTitle className="text-base">{rca.title}</CardTitle>
                    <p className="text-xs text-slate-500 font-mono mt-1">{rca.id} • {rca.equipment}</p>
                  </div>
                  <Badge variant={rca.status === 'Completed' ? 'success' : 'warning'}>{rca.status}</Badge>
                </div>
              </CardHeader>
              <CardContent>
                <div className="flex justify-between text-sm text-slate-400">
                  <span>Owner: {rca.owner}</span>
                  <span>{rca.date}</span>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <Card className="border-blue-900/50 shadow-industrial-lg shadow-blue-900/10">
          <CardHeader className="bg-slate-900/50 border-b border-slate-800">
            <div className="flex items-center gap-2">
              <BrainCircuit className="h-5 w-5 text-indigo-400" />
              <CardTitle>AI-Assisted Root Cause Analysis (5-Whys)</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="pt-6 space-y-6">
            <div className="space-y-2">
              <label className="text-sm font-medium text-slate-300">Incident Summary</label>
              <Input placeholder="E.g., Compressor C-204 tripped on high vibration..." />
            </div>
            
            <div className="space-y-4 relative before:absolute before:inset-0 before:ml-4 before:h-full before:w-0.5 before:bg-slate-800">
              <WhyBlock level={1} placeholder="Why did the compressor trip?" value="High vibration on drive end bearing." />
              <WhyBlock level={2} placeholder="Why was there high vibration?" value="Premature bearing wear detected." />
              <WhyBlock level={3} placeholder="Why did the bearing wear prematurely?" aiSuggested="Inadequate lubrication flow during startup sequence." />
              <div className="relative flex items-start gap-4 ml-2 z-10">
                <Button variant="outline" size="sm" className="bg-slate-950 border-dashed">
                  <Plus className="h-4 w-4 mr-2" /> Add "Why"
                </Button>
              </div>
            </div>

            <div className="border-t border-slate-800 pt-6 flex justify-end gap-3">
              <Button variant="ghost">Save Draft</Button>
              <Button>Generate Report</Button>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function WhyBlock({ level, placeholder, value, aiSuggested }) {
  return (
    <div className="relative flex items-start gap-4 z-10">
      <div className="flex items-center justify-center h-8 w-8 rounded bg-slate-900 border border-slate-700 text-slate-400 font-mono text-xs shrink-0 mt-1">
        W{level}
      </div>
      <div className="flex-1 space-y-2">
        {aiSuggested ? (
          <div className="p-3 bg-indigo-950/20 border border-indigo-900/50 rounded-md">
            <div className="flex items-center gap-2 mb-2 text-xs font-semibold text-indigo-400">
              <BrainCircuit className="h-3 w-3" />
              AI Suggested Root Cause
            </div>
            <p className="text-sm text-slate-200">{aiSuggested}</p>
            <div className="mt-3 flex gap-2">
              <Button size="sm" variant="secondary" className="h-7 text-xs bg-indigo-600 hover:bg-indigo-500 text-white"><CheckCircle2 className="h-3 w-3 mr-1" /> Accept</Button>
              <Button size="sm" variant="ghost" className="h-7 text-xs">Reject</Button>
            </div>
          </div>
        ) : (
          <Input defaultValue={value} placeholder={placeholder} className="bg-slate-900" />
        )}
      </div>
    </div>
  );
}
