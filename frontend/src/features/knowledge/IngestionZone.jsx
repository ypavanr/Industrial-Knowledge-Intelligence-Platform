import React, { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../../components/ui/Card';
import { UploadCloud, File, CheckCircle2, Loader2 } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { api } from '../../mocks/api';

export function IngestionZone() {
  const [isDragging, setIsDragging] = useState(false);
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState('idle'); // idle, uploading, processing, complete

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleFile = async (selectedFile) => {
    setFile(selectedFile);
    setStatus('uploading');
    
    // Simulate upload delay
    await new Promise(r => setTimeout(r, 1000));
    setStatus('processing');
    
    // Simulate processing pipeline (OCR -> Extraction -> Indexing)
    await api.uploadDocument(selectedFile);
    setStatus('complete');
    
    setTimeout(() => {
      setFile(null);
      setStatus('idle');
    }, 3000);
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Universal Document Ingestion</CardTitle>
      </CardHeader>
      <CardContent>
        {status === 'idle' && (
          <div 
            className={`border-2 border-dashed rounded-lg p-12 text-center transition-colors cursor-pointer
              ${isDragging ? 'border-blue-500 bg-blue-50' : 'border-slate-300 hover:border-slate-400 bg-slate-50'}`}
            onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            onClick={() => document.getElementById('file-upload').click()}
          >
            <UploadCloud className="mx-auto h-12 w-12 text-slate-500 mb-4" />
            <h3 className="text-lg font-medium text-slate-800">Drag & Drop Files</h3>
            <p className="text-sm text-slate-500 mt-2">Supports PDF, Images, Spreadsheets, and Email Archives</p>
            <input 
              id="file-upload" 
              type="file" 
              className="hidden" 
              onChange={(e) => e.target.files && handleFile(e.target.files[0])}
            />
            <Button variant="outline" className="mt-6">Browse Files</Button>
          </div>
        )}

        {status !== 'idle' && file && (
          <div className="border border-slate-200 rounded-lg p-6 bg-slate-50">
            <div className="flex items-center gap-4 mb-6">
              <div className="h-10 w-10 rounded bg-blue-100 flex items-center justify-center text-blue-600">
                <File className="h-5 w-5" />
              </div>
              <div className="flex-1 min-w-0">
                <h4 className="text-sm font-medium text-slate-800 truncate">{file.name}</h4>
                <p className="text-xs text-slate-500">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
              </div>
            </div>

            <div className="space-y-4 relative before:absolute before:inset-0 before:ml-3 before:-translate-x-px md:before:mx-auto md:before:translate-x-0 before:h-full before:w-0.5 before:bg-gradient-to-b before:from-transparent before:via-slate-300 before:to-transparent">
              <Step 
                title="Uploading" 
                active={status === 'uploading'} 
                done={status === 'processing' || status === 'complete'} 
              />
              <Step 
                title="OCR & Entity Extraction" 
                active={status === 'processing'} 
                done={status === 'complete'} 
              />
              <Step 
                title="Knowledge Graph Linking" 
                active={false} 
                done={status === 'complete'} 
              />
            </div>
            
            {status === 'complete' && (
              <div className="mt-6 p-4 bg-emerald-50 border border-emerald-200 rounded-md flex items-start gap-3">
                <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0 mt-0.5" />
                <div>
                  <h5 className="text-sm font-medium text-emerald-700">Ingestion Complete</h5>
                  <p className="text-xs text-emerald-600 mt-1">Found 14 entities and created 6 graph relationships.</p>
                </div>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function Step({ title, active, done }) {
  return (
    <div className="relative flex items-center justify-between md:justify-normal md:odd:flex-row-reverse group is-active">
      <div className="flex items-center justify-center w-6 h-6 rounded-full border-2 border-slate-300 bg-white text-slate-400 shrink-0 md:order-1 md:group-odd:-translate-x-1/2 md:group-even:translate-x-1/2 shadow-sm z-10">
        {done ? <CheckCircle2 className="h-4 w-4 text-emerald-500" /> : active ? <Loader2 className="h-3 w-3 text-blue-600 animate-spin" /> : <div className="h-2 w-2 rounded-full bg-slate-300" />}
      </div>
      <div className="w-[calc(100%-3rem)] md:w-[calc(50%-1.5rem)] p-2 rounded border border-slate-200 bg-white shadow-sm ml-4 md:ml-0 md:group-even:ml-6 md:group-odd:mr-6">
        <h4 className={`text-sm font-semibold ${active ? 'text-blue-600' : done ? 'text-slate-800' : 'text-slate-500'}`}>{title}</h4>
      </div>
    </div>
  );
}
