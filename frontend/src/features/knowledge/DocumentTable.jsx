import React, { useEffect, useState } from 'react';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/Table';
import { Card, CardContent, CardHeader, CardTitle } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { FileText, FileSpreadsheet, Mail, Image as ImageIcon, File, ChevronDown, ChevronRight, RefreshCw, AlertCircle, Trash2 } from 'lucide-react';
import { StatusBadge } from './StatusBadge';
import { DocumentDetail } from './DocumentDetail';
import { getDocument, clearAllDocuments } from '../../services/backendApi';

function getIcon(mimeType) {
  if (!mimeType) return <File className="h-4 w-4 text-slate-500" />;
  if (mimeType === 'application/pdf') return <FileText className="h-4 w-4 text-red-600" />;
  if (mimeType.includes('spreadsheet') || mimeType === 'text/csv')
    return <FileSpreadsheet className="h-4 w-4 text-emerald-600" />;
  if (mimeType === 'message/rfc822') return <Mail className="h-4 w-4 text-blue-600" />;
  if (mimeType.startsWith('image/')) return <ImageIcon className="h-4 w-4 text-purple-600" />;
  return <FileText className="h-4 w-4 text-slate-500" />;
}

function formatTimestamp(iso) {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
}

export function DocumentTable({ items, total, loading, error, onRefresh }) {
  const [expandedId, setExpandedId] = useState(null);
  const [detailCache, setDetailCache] = useState({});
  const [detailLoading, setDetailLoading] = useState(null);
  const [detailError, setDetailError] = useState(null);
  const [clearing, setClearing] = useState(false);
  const [clearError, setClearError] = useState(null);

  const fetchDetail = async (documentId) => {
    setDetailLoading(documentId);
    setDetailError(null);
    try {
      const detail = await getDocument(documentId);
      setDetailCache((prev) => ({ ...prev, [documentId]: detail }));
    } catch (err) {
      console.error(`[Knowledge] Failed to load document detail for ${documentId}:`, err);
      setDetailError(err);
    } finally {
      setDetailLoading(null);
    }
  };

  const toggleRow = (documentId) => {
    if (expandedId === documentId) {
      setExpandedId(null);
      return;
    }
    setExpandedId(documentId);
    if (!detailCache[documentId]) {
      fetchDetail(documentId);
    }
  };

  // While a row is expanded, re-fetch its detail whenever the list refresh
  // reports a different status — otherwise the detail panel (pipeline
  // history, metadata) would freeze at whatever it was when first opened,
  // even while the pipeline keeps moving in the background.
  useEffect(() => {
    async function refetchIfStatusChanged() {
      if (!expandedId) return;
      const summary = items?.find((d) => d.document_id === expandedId);
      const cached = detailCache[expandedId];
      if (summary && cached && summary.status !== cached.status && detailLoading !== expandedId) {
        await fetchDetail(expandedId);
      }
    }
    refetchIfStatusChanged();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [items, expandedId]);

  const handleClear = async () => {
    if (!items || items.length === 0) return;
    const confirmed = window.confirm(
      `Delete all ${total ?? items.length} document(s)? This permanently erases every document row, pipeline history, ` +
        `and extracted metadata from the database, plus every stored file. This cannot be undone.`
    );
    if (!confirmed) return;

    setClearing(true);
    setClearError(null);
    try {
      await clearAllDocuments();
      setExpandedId(null);
      setDetailCache({});
      await onRefresh();
    } catch (err) {
      console.error('[Knowledge] Failed to clear document library:', err);
      setClearError(err);
    } finally {
      setClearing(false);
    }
  };

  return (
    <Card className="mt-6">
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle>Document Library {total != null && <span className="text-slate-400 font-normal text-sm ml-1">({total})</span>}</CardTitle>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={onRefresh} disabled={loading}>
            <RefreshCw className={`h-3.5 w-3.5 mr-1.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
          <Button
            variant="destructive"
            size="sm"
            onClick={handleClear}
            disabled={clearing || !items || items.length === 0}
          >
            <Trash2 className={`h-3.5 w-3.5 mr-1.5 ${clearing ? 'animate-pulse' : ''}`} />
            {clearing ? 'Clearing…' : 'Clear Library'}
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        {clearError && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md flex items-start gap-2 text-sm text-red-700">
            <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
            <div>
              <div className="font-medium">Could not clear the document library</div>
              <div className="text-xs mt-0.5">{clearError.message}</div>
            </div>
          </div>
        )}

        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md flex items-start gap-2 text-sm text-red-700">
            <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
            <div>
              <div className="font-medium">Could not load documents</div>
              <div className="text-xs mt-0.5">{error.message}</div>
            </div>
          </div>
        )}

        {!items ? (
          <div className="h-64 bg-slate-100 animate-pulse rounded-xl" />
        ) : items.length === 0 ? (
          <div className="h-32 flex items-center justify-center text-slate-400 text-sm">
            No documents uploaded yet. Try the ingestion zone above.
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-8"></TableHead>
                <TableHead className="w-[320px]">Document</TableHead>
                <TableHead>Uploaded</TableHead>
                <TableHead>Classification</TableHead>
                <TableHead className="text-right">Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {items.map((doc) => (
                <React.Fragment key={doc.document_id}>
                  <TableRow className="cursor-pointer" onClick={() => toggleRow(doc.document_id)}>
                    <TableCell>
                      {expandedId === doc.document_id ? (
                        <ChevronDown className="h-4 w-4 text-slate-400" />
                      ) : (
                        <ChevronRight className="h-4 w-4 text-slate-400" />
                      )}
                    </TableCell>
                    <TableCell className="font-medium">
                      <div className="flex items-center gap-2">
                        {getIcon(doc.mime_type)}
                        <div className="min-w-0">
                          <div className="text-slate-900 truncate">{doc.filename}</div>
                          <div className="text-xs text-slate-500 font-mono mt-0.5">{doc.document_id}</div>
                        </div>
                      </div>
                    </TableCell>
                    <TableCell className="font-mono text-xs">{formatTimestamp(doc.uploaded_at)}</TableCell>
                    <TableCell>{doc.classification || <span className="text-slate-400">pending</span>}</TableCell>
                    <TableCell className="text-right">
                      <StatusBadge status={doc.status} />
                    </TableCell>
                  </TableRow>
                  {expandedId === doc.document_id && (
                    <TableRow>
                      <TableCell colSpan={5} className="p-0">
                        <DocumentDetail
                          detail={detailCache[doc.document_id]}
                          loading={detailLoading === doc.document_id}
                          error={detailError && expandedId === doc.document_id ? detailError : null}
                        />
                      </TableCell>
                    </TableRow>
                  )}
                </React.Fragment>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
}
