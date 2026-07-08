import React from 'react';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/Table';
import { Card, CardContent, CardHeader, CardTitle } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { FileText, FileSpreadsheet, Mail } from 'lucide-react';

export function DocumentTable({ documents }) {
  if (!documents) return <div className="h-64 bg-slate-900 animate-pulse rounded-xl" />;

  const getIcon = (type) => {
    switch(type) {
      case 'PDF': return <FileText className="h-4 w-4 text-red-400" />;
      case 'Spreadsheet': return <FileSpreadsheet className="h-4 w-4 text-emerald-400" />;
      case 'Email': return <Mail className="h-4 w-4 text-blue-400" />;
      default: return <FileText className="h-4 w-4 text-slate-400" />;
    }
  }

  return (
    <Card className="mt-6">
      <CardHeader>
        <CardTitle>Document Library</CardTitle>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-[300px]">Document</TableHead>
              <TableHead>Source</TableHead>
              <TableHead>Date</TableHead>
              <TableHead>Extracted Entities</TableHead>
              <TableHead className="text-right">Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {documents.map((doc) => (
              <TableRow key={doc.id}>
                <TableCell className="font-medium">
                  <div className="flex items-center gap-2">
                    {getIcon(doc.type)}
                    <div>
                      <div className="text-slate-200">{doc.title}</div>
                      <div className="text-xs text-slate-500 font-mono mt-0.5">{doc.id}</div>
                    </div>
                  </div>
                </TableCell>
                <TableCell>{doc.source}</TableCell>
                <TableCell className="font-mono text-xs">{doc.date}</TableCell>
                <TableCell>
                  <div className="flex flex-wrap gap-1">
                    {doc.entities.map(e => (
                      <Badge key={e} variant="outline" className="text-[10px] bg-slate-800/50">{e}</Badge>
                    ))}
                  </div>
                </TableCell>
                <TableCell className="text-right">
                  <Badge variant={doc.status === 'Indexed' ? 'success' : 'warning'}>
                    {doc.status}
                  </Badge>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}
