# Required Documents for Industrial Knowledge Intelligence Platform

Based on the problem statement and the provided list of document categories, the platform must be capable of ingesting a wide variety of heterogeneous documents across structured and unstructured formats. 

## 1. Supported File Formats
To handle the diverse landscape of industrial documentation, the ingestion pipeline must support the following formats:
- **PDFs**: Standard text PDFs, scanned PDFs (requires OCR), and vector-based PDFs.
- **Spreadsheets**: Excel files (`.xlsx`, `.xls`, `.csv`) containing tabular data like equipment lists, sensor logs, and maintenance schedules.
- **Images & Scans**: Scanned forms, hand-written logs, and photos (`.jpg`, `.png`, `.tiff`).
- **CAD/Engineering Formats**: Specialized formats for P&IDs (Piping and Instrumentation Diagrams) and engineering drawings (e.g., AutoCAD, `.dwg`, `.dxf` or exported vector PDFs).
- **Text & Word Documents**: Standard documentation (`.docx`, `.txt`, `.rtf`).
- **Emails**: Email archives and threads (`.eml`, `.msg`, `.pst`) containing regulatory submissions and vendor communications.
- **Multimedia**: Training videos, audio logs, and instructional recordings.

## 2. Core Industrial Document Types
The platform must specifically understand and extract entities from these core operational documents:
- **Engineering Drawings & P&IDs**: Connecting equipment tags to visual representations.
- **Maintenance Records & Work Orders**: Historical repair data, technician notes, and failure reports.
- **Operating Instructions & Procedures (SOPs)**: Step-by-step operational manuals and guidelines.
- **Inspection Reports**: Routine safety, quality, and compliance checklists.
- **Safety Procedures**: Lockout/tagout (LOTO) procedures, hazard assessments, and incident reports.
- **Project Files**: OEM (Original Equipment Manufacturer) manuals, project commissioning reports.

## 3. Broad Document Categorization
The platform should organize the ingested knowledge into the following high-level categories:

* **Agreements**: Vendor contracts, service level agreements (SLAs), and licensing.
* **Drawings and Schematics**: P&IDs, electrical single-line diagrams, isometric drawings.
* **General**: Administrative records and internal memos.
* **Guidelines and Processes**: Corporate standards, quality assurance (QA) frameworks, and compliance guidelines.
* **Instructions and Manuals**: OEM manuals, operating manuals, and maintenance guides.
* **Lists**: Equipment tag registries, spare parts inventories, and bill of materials (BOM).
* **Multimedia**: Site walkthroughs, training videos, and recorded expert sessions.
* **Notifications**: Change requests, safety bulletins, and operational alerts.
* **Presentation**: Strategy decks, performance reviews, and safety training slides.
* **Product Data and Specifications**: Material Safety Data Sheets (MSDS), equipment specs, and data sheets.
* **Promotional Material**: Vendor brochures and equipment catalogs.
* **Publications**: Industry standards (e.g., ISO, API), whitepapers, and regulatory updates.
* **Reports**: Shift handover logs, root cause analysis (RCA) reports, and predictive maintenance analyses.
* **Software**: PLC logic printouts, software configuration files, and control system backups.
* **Training and Support**: Operator onboarding material, troubleshooting guides, and FAQs.

## 4. Key Entities to Extract
Regardless of the document type or format, the AI pipeline must extract and link the following entities to build the unified Knowledge Graph:
- **Equipment Tags** (e.g., P-101A, V-205)
- **Process Parameters** (e.g., temperature ranges, pressure limits)
- **Regulatory References** (e.g., OSHA, ISO standards)
- **Personnel** (e.g., technician names, approvals, domain experts)
- **Dates & Timestamps** (e.g., installation dates, last maintenance date, failure events)
