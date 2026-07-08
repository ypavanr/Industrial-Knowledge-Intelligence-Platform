import React, { useEffect, useState } from 'react';
import { api } from '../../mocks/api';
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Lightbulb, Send, Activity, ShieldAlert, GitMerge } from 'lucide-react';
import { Button } from '../../components/ui/Button';

export function InsightsView() {
  const [insights, setInsights] = useState(null);

  useEffect(() => {
    async function loadData() {
      const data = await api.getLessonsLearned();
      setInsights(data);
    }
    loadData();
  }, []);

  return (
    <div className="space-y-6 pb-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 m-0">Lessons Learned & Insights</h1>
        <p className="text-slate-500 m-0 mt-1">AI-surfaced systemic patterns across incident reports and near-misses.</p>
      </div>

      {!insights ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 animate-pulse">
          <div className="h-64 bg-slate-100 rounded-xl"></div>
          <div className="h-64 bg-slate-100 rounded-xl"></div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {insights.map(insight => (
            <Card key={insight.id} className="flex flex-col border-indigo-200 bg-indigo-50">
              <CardHeader className="pb-2">
                <div className="flex justify-between items-start">
                  <div className="flex items-center gap-2 text-indigo-700 mb-2">
                    <Lightbulb className="h-5 w-5" />
                    <span className="text-sm font-semibold tracking-wide uppercase">Systemic Pattern Detected</span>
                  </div>
                  <Badge variant="outline" className="font-mono text-xs">{insight.id}</Badge>
                </div>
                <CardTitle className="text-xl leading-snug">{insight.title}</CardTitle>
              </CardHeader>
              
              <CardContent className="flex-1 space-y-4">
                <div className="bg-white p-3 rounded-lg border border-slate-200 text-sm text-slate-700">
                  <span className="text-slate-500 font-medium block mb-1">Pattern</span>
                  {insight.pattern}
                </div>
                
                <div className="flex flex-wrap gap-2">
                  <span className="text-xs text-slate-500 my-auto mr-2">Affected Types:</span>
                  {insight.equipmentTypes.map(type => (
                    <Badge key={type} variant="secondary" className="bg-slate-200 hover:bg-slate-300">{type}</Badge>
                  ))}
                </div>

                <div className="flex items-start gap-3 bg-blue-50 border border-blue-200 p-3 rounded-lg">
                  <GitMerge className="h-4 w-4 text-blue-700 shrink-0 mt-0.5" />
                  <div>
                    <span className="text-blue-700 text-xs font-semibold block mb-1">Recommendation</span>
                    <span className="text-slate-700 text-sm">{insight.recommendation}</span>
                  </div>
                </div>
              </CardContent>
              
              <CardFooter className="pt-0 justify-between">
                <div className="flex -space-x-2">
                  <div className="h-8 w-8 rounded-full border-2 border-white bg-slate-200 flex items-center justify-center text-[10px] text-slate-500">RCA</div>
                  <div className="h-8 w-8 rounded-full border-2 border-white bg-slate-200 flex items-center justify-center text-[10px] text-slate-500">WO</div>
                  <div className="h-8 w-8 rounded-full border-2 border-white bg-slate-200 flex items-center justify-center text-[10px] text-slate-500">+3</div>
                </div>
                <Button size="sm" className="gap-2">
                  <Send className="h-3 w-3" />
                  Push to Operations
                </Button>
              </CardFooter>
            </Card>
          ))}
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Historical Incident & Near-Miss Archive</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="h-48 flex flex-col items-center justify-center border border-dashed border-slate-300 rounded-xl bg-slate-50">
            <Activity className="h-8 w-8 text-slate-400 mb-2" />
            <p className="text-slate-500 text-sm">Browsable incident archive table...</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
