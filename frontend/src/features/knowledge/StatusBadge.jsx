import React from 'react';
import { Badge } from '../../components/ui/Badge';

const STATUS_LABELS = {
  uploaded: 'Uploaded',
  parsed: 'Parsed',
  needs_ocr: 'Needs OCR',
  ocr_complete: 'OCR Complete',
  classified: 'Classified',
  metadata_extracted: 'Metadata Extracted',
  parse_failed: 'Parse Failed',
  ocr_failed: 'OCR Failed',
  classification_failed: 'Classification Failed',
  metadata_extraction_failed: 'Metadata Extraction Failed',
  failed: 'Failed',
};

/** Maps a real backend document/pipeline status string to a readable, color-coded badge. */
export function StatusBadge({ status }) {
  if (!status) return <Badge variant="outline">Unknown</Badge>;

  const label = STATUS_LABELS[status] || status;
  let variant = 'warning'; // default: some in-progress stage
  if (status === 'metadata_extracted') variant = 'success';
  else if (status.endsWith('_failed')) variant = 'destructive';

  return <Badge variant={variant}>{label}</Badge>;
}
