import { useMemo, useState } from 'react';
import { useInfiniteQuery, useMutation, useQuery } from '@tanstack/react-query';
import { BookOpen, ChevronDown, ExternalLink, FileText, Info, Search, ShieldCheck, X } from 'lucide-react';
import { DemoBanner, EmptyState, PageHeader } from '../../components/common/PageHeader';
import { getApiErrorMessage } from '../../services/api';
import {
  getKnowledgeBaseStats,
  getKnowledgeDocument,
  getKnowledgeDocuments,
  searchKnowledgeBase,
} from '../../services/knowledge.service';

function KnowledgeBasePage() {
  const [documentSearch, setDocumentSearch] = useState('');
  const [evidenceQuery, setEvidenceQuery] = useState('');
  const [selectedDocument, setSelectedDocument] = useState<string | null>(null);
  const documentsQuery = useQuery({
    queryKey: ['knowledge-base', 'documents'],
    queryFn: getKnowledgeDocuments,
  });
  const statsQuery = useQuery({
    queryKey: ['knowledge-base', 'stats'],
    queryFn: getKnowledgeBaseStats,
  });
  const searchMutation = useMutation({ mutationFn: (query: string) => searchKnowledgeBase(query) });
  const detailQuery = useInfiniteQuery({
    queryKey: ['knowledge-base', 'document', selectedDocument],
    queryFn: ({ pageParam }) => {
      if (!selectedDocument) throw new Error('No knowledge-base document is selected.');
      return getKnowledgeDocument(selectedDocument, pageParam, 20);
    },
    initialPageParam: 0,
    getNextPageParam: (lastPage) => {
      const nextOffset = lastPage.offset + lastPage.chunks.length;
      return nextOffset < lastPage.chunk_count ? nextOffset : undefined;
    },
    enabled: selectedDocument !== null,
  });

  const documents = documentsQuery.data?.documents;
  const filteredDocuments = useMemo(() => (documents ?? []).filter((document) =>
    `${document.name} ${document.metadata_fields.join(' ')}`.toLowerCase().includes(documentSearch.trim().toLowerCase())),
  [documents, documentSearch]);
  const documentDetail = detailQuery.data?.pages[0];
  const chunks = detailQuery.data?.pages.flatMap((page) => page.chunks) ?? [];
  const hasMoreChunks = detailQuery.hasNextPage;

  function submitEvidenceSearch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const query = evidenceQuery.trim();
    if (query.length >= 2) searchMutation.mutate(query);
  }

  function openDocument(name: string) {
    setSelectedDocument(name);
  }

  function closeDocument() {
    setSelectedDocument(null);
  }

  return (
    <div className="page-stack">
      <PageHeader
        title="Knowledge base"
        description="Browse indexed medical sources and search retrieved evidence."
        action={<DemoBanner>{documentsQuery.isSuccess ? 'Connected · ChromaDB' : 'Knowledge-base API'}</DemoBanner>}
      />

      <div className="knowledge-stat-grid">
        <article className="card knowledge-stat">
          <span className="stat-icon blue"><FileText size={18} /></span>
          <div>
            <strong>{statsQuery.isLoading ? '…' : statsQuery.data?.document_count ?? '—'}</strong>
            <span>Indexed documents</span>
          </div>
        </article>
        <article className="card knowledge-stat">
          <span className="stat-icon sky"><BookOpen size={18} /></span>
          <div>
            <strong>{statsQuery.isLoading ? '…' : statsQuery.data?.chunk_count ?? '—'}</strong>
            <span>Indexed evidence chunks</span>
          </div>
        </article>
        <article className="card knowledge-stat">
          <span className="stat-icon green"><ShieldCheck size={18} /></span>
          <div>
            <strong>{statsQuery.isLoading ? '…' : statsQuery.data?.metadata_fields.length ?? '—'}</strong>
            <span>Available metadata fields</span>
          </div>
        </article>
      </div>
      {statsQuery.isError && (
        <div className="inline-error" role="alert">
          <Info size={15} />
          <span><strong>Statistics unavailable</strong>{getApiErrorMessage(statsQuery.error)}</span>
          <button className="btn" onClick={() => void statsQuery.refetch()}>Retry</button>
        </div>
      )}

      <div className="notice knowledge-notice">
        <Info size={16} />
        <span>Document counts and evidence below are read from the configured ChromaDB collection. Search scores rank retrieved results; they are not clinical measures. No patient records are shown.</span>
      </div>

      <section className="card evidence-search-card">
        <div className="card-header">
          <div>
            <h3 className="section-title">Search indexed evidence</h3>
            <p className="section-subtitle">Search uses the existing hybrid retrieval and reranking service.</p>
          </div>
        </div>
        <form className="table-tools evidence-search-form" onSubmit={submitEvidenceSearch}>
          <label className="table-search">
            <Search size={15} />
            <input
              aria-label="Search medical evidence"
              placeholder="Search CKD evidence..."
              value={evidenceQuery}
              onChange={(event) => setEvidenceQuery(event.target.value)}
              minLength={2}
              maxLength={2000}
            />
          </label>
          <button className="btn btn-primary" type="submit" disabled={evidenceQuery.trim().length < 2 || searchMutation.isPending}>
            <Search size={14} />{searchMutation.isPending ? 'Searching…' : 'Search evidence'}
          </button>
          {searchMutation.data && <button className="btn" type="button" onClick={() => searchMutation.reset()}>Clear results</button>}
        </form>
        {searchMutation.isError && (
          <div className="inline-error" role="alert">
            <Info size={15} />
            <span><strong>Evidence search failed</strong>{getApiErrorMessage(searchMutation.error)}</span>
            <button className="btn" onClick={() => { const query = evidenceQuery.trim(); if (query.length >= 2) searchMutation.mutate(query); }}>Retry</button>
          </div>
        )}
        {searchMutation.isPending && <div className="route-loading" role="status">Retrieving relevant evidence…</div>}
        {searchMutation.data && (
          <div className="evidence-results" aria-live="polite">
            {searchMutation.data.results.map((result, index) => (
              <article className="evidence-result" key={`${result.source}-${result.chunk_index}-${index}`}>
                <div className="evidence-result-head">
                  <span><FileText size={14} />{result.source}</span>
                  <div>
                    <span className="pill pill-blue">Chunk {result.chunk_index ?? '—'}</span>
                    {result.score !== null && <span className="relevance-score">Relevance {result.score.toFixed(3)}</span>}
                  </div>
                </div>
                <p>{result.content}</p>
              </article>
            ))}
            {searchMutation.data.results.length === 0 && (
              <EmptyState title="No matching evidence" description="Try a different query or broader CKD research terms." />
            )}
          </div>
        )}
      </section>

      <section className="card document-library">
        <div className="card-header">
          <div>
            <h3 className="section-title">Indexed documents</h3>
            <p className="section-subtitle">Document names and chunk counts reported by ChromaDB.</p>
          </div>
          <span className="document-count">
            {documentsQuery.isLoading ? 'Loading…' : `${documentsQuery.data?.total ?? 0} documents`}
          </span>
        </div>
        <div className="table-tools">
          <label className="table-search">
            <Search size={15} />
            <input
              placeholder="Search document names or metadata..."
              value={documentSearch}
              onChange={(event) => setDocumentSearch(event.target.value)}
              aria-label="Search indexed documents"
            />
          </label>
        </div>
        {documentsQuery.isLoading && <div className="route-loading" role="status">Loading indexed documents…</div>}
        {documentsQuery.isError && (
          <div className="inline-error" role="alert">
            <Info size={15} />
            <span><strong>Documents unavailable</strong>{getApiErrorMessage(documentsQuery.error)}</span>
            <button className="btn" onClick={() => void documentsQuery.refetch()}>Retry</button>
          </div>
        )}
        {documentsQuery.isSuccess && (
          <>
            <div className="document-grid">
              {filteredDocuments.map((document) => (
                <article className="document-card" key={document.name}>
                  <div className="document-card-head">
                    <span className="document-file-icon"><FileText size={18} /></span>
                    <span className="file-format">INDEXED</span>
                  </div>
                  <h4>{document.name}</h4>
                  <p className="document-publisher">{document.chunk_count.toLocaleString()} indexed chunks</p>
                  <div className="document-metadata">
                    <span>Metadata fields</span>
                    <div>{document.metadata_fields.length
                      ? document.metadata_fields.map((field) => <span className="metadata-chip" key={field}>{field}</span>)
                      : <small>No metadata fields available</small>}</div>
                  </div>
                  <div className="document-card-foot">
                    <span><span className="local-dot" />ChromaDB</span>
                    <button className="text-link" onClick={() => openDocument(document.name)}>View chunks <ExternalLink size={13} /></button>
                  </div>
                </article>
              ))}
            </div>
            {filteredDocuments.length === 0 && (
              <EmptyState
                title={(documents?.length ?? 0) ? 'No matching documents' : 'Knowledge base is empty'}
                description={(documents?.length ?? 0) ? 'Try a different document name or metadata term.' : 'No documents are currently indexed in the ChromaDB collection.'}
              />
            )}
          </>
        )}
      </section>

      {selectedDocument && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) closeDocument(); }}>
          <section className="modal document-modal" role="dialog" aria-modal="true" aria-labelledby="document-dialog-title">
            <div className="modal-head">
              <div>
                <h3 id="document-dialog-title">{selectedDocument}</h3>
                <p className="section-subtitle">Indexed document chunks and available metadata</p>
              </div>
              <button className="icon-button" aria-label="Close document details" onClick={closeDocument}><X size={17} /></button>
            </div>
            {detailQuery.isLoading && <div className="route-loading" role="status">Loading document chunks…</div>}
            {detailQuery.isError && (
              <div className="inline-error" role="alert">
                <Info size={15} />
                <span><strong>Document details unavailable</strong>{getApiErrorMessage(detailQuery.error)}</span>
                <button className="btn" onClick={() => void detailQuery.refetch()}>Retry</button>
              </div>
            )}
            {detailQuery.isSuccess && documentDetail && (
              <>
                <div className="document-detail-overview">
                  <div><span>Total indexed chunks</span><strong>{documentDetail.chunk_count.toLocaleString()}</strong></div>
                  <div><span>Metadata fields</span><strong>{documentDetail.metadata_fields.join(', ') || 'None'}</strong></div>
                </div>
                <div className="document-chunks">
                  {chunks.map((chunk, index) => (
                    <article className="evidence-result document-chunk" key={`${chunk.chunk_index}-${index}`}>
                      <div className="evidence-result-head">
                        <span><BookOpen size={14} />Chunk {chunk.chunk_index ?? '—'}</span>
                        <span className="file-format">SOURCE TEXT</span>
                      </div>
                      <p>{chunk.content}</p>
                      {Object.entries(chunk.metadata).length > 0 && (
                        <div className="chunk-metadata">{Object.entries(chunk.metadata).map(([key, value]) => (
                          <span key={key}><b>{key}:</b> {String(value)}</span>
                        ))}</div>
                      )}
                    </article>
                  ))}
                </div>
                {chunks.length === 0 && <EmptyState title="No chunks found" description="This document has no readable indexed chunks." />}
                {hasMoreChunks && (
                  <button className="btn load-more-chunks" disabled={detailQuery.isFetchingNextPage} onClick={() => void detailQuery.fetchNextPage()}>
                    <ChevronDown size={14} />{detailQuery.isFetchingNextPage ? 'Loading…' : `Load more chunks (${chunks.length} of ${documentDetail.chunk_count})`}
                  </button>
                )}
              </>
            )}
            <div className="modal-actions"><button className="btn" onClick={closeDocument}>Close</button></div>
          </section>
        </div>
      )}
    </div>
  );
}

export default KnowledgeBasePage;
