# MANDI MITRA AI Knowledge Base

The RAG retriever indexes these file types at backend startup:

- `.json` crop guides (the current 11 crop guides are exported from the existing app's `CROP_GUIDES` data)
- `.md` and `.txt` reference notes
- `.pdf` documents (text-extractable PDFs; scanned PDFs need OCR before ingestion)

Add only documents that you have permission to use and that are appropriate for farmer decision support. Prefer official ICAR, State Agricultural University, KVK, or government extension publications. Keep the source organisation, document title, publication date and URL inside the document so retrieved passages can be attributed.

Current included source: `crop_guides.json`, copied from the application's existing built-in crop guides. It is an app-authored knowledge source, not a claim that the contents are an official ICAR publication. The retriever uses local BM25-lite lexical ranking; it does not require a vector database or extra cloud embedding API.

The knowledge index loads on backend startup. Restart the backend after adding or updating documents.
