import { useEffect, useRef, useState, useCallback } from 'react';
import { useMutation } from '@tanstack/react-query';
import { useLocation } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  BookOpen, Check, ChevronRight, CircleHelp, Clock, Copy,
  Eraser, FileText, FlaskConical, Send, ShieldCheck,
} from 'lucide-react';
import { DemoBanner, PageHeader } from '../../components/common/PageHeader';
import { askAssistant } from '../../services/assistant.service';
import { getApiErrorMessage } from '../../services/api';
import type { AssistantSource } from '../../types';

interface ChatMessage {
  id: number;
  role: 'user' | 'assistant';
  text: string;
  sources?: AssistantSource[];
  intent?: string | null;
  status?: string;
  generationTimeMs?: number | null;
}

const suggestedQuestions = [
  'What are the KDIGO criteria for chronic kidney disease?',
  'How is albuminuria used in CKD assessment?',
  'What does eGFR indicate in kidney health research?',
  'What are the GFR categories in CKD classification?',
  'How is serum creatinine used in GFR estimation?',
];

function sourceText(source: AssistantSource, key: 'source' | 'chunk_index', fallback: string): string {
  const value = key === 'source' ? source.source : source.chunk_index;
  return typeof value === 'string' || typeof value === 'number' ? String(value) : fallback;
}

function statusLabel(status: string | undefined): { label: string; tone: string } {
  switch (status) {
    case 'completed': return { label: 'Evidence-grounded', tone: 'green' };
    case 'completed_with_warnings': return { label: 'Completed with warnings', tone: 'amber' };
    case 'validation_failed': return { label: 'Validation flagged', tone: 'red' };
    case 'incomplete': return { label: 'Incomplete response', tone: 'amber' };
    default: return { label: status || 'Unknown', tone: 'muted' };
  }
}

function AssistantPage() {
  const location = useLocation();
  const initialQuestion = (location.state as { question?: string } | null)?.question ?? '';
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState(initialQuestion);
  const [error, setError] = useState('');
  const [copiedId, setCopiedId] = useState<number | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const abortRef = useRef<AbortController | null>(null);
  const mutation = useMutation({
    mutationFn: (questionText: string) => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;
      return askAssistant(questionText, controller.signal);
    },
  });

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages, mutation.isPending]);

  useEffect(() => () => {
    abortRef.current?.abort();
  }, []);

  // Auto-submit if initial question was provided via navigation state
  useEffect(() => {
    if (initialQuestion.trim().length >= 2) {
      void sendQuestion(initialQuestion);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const sendQuestion = useCallback(async (text = question) => {
    const trimmed = text.trim();
    if (trimmed.length < 2 || mutation.isPending) return;
    setError('');
    setQuestion('');
    setMessages((current) => [...current, { id: Date.now(), role: 'user', text: trimmed }]);
    try {
      const response = await mutation.mutateAsync(trimmed);
      setMessages((current) => [...current, {
        id: Date.now() + 1,
        role: 'assistant',
        text: response.answer,
        sources: Array.isArray(response.sources) ? response.sources : [],
        intent: response.intent,
        status: response.status,
        generationTimeMs: (response as { generation_time_ms?: number }).generation_time_ms ?? null,
      }]);
    } catch (requestError) {
      if (requestError instanceof DOMException && requestError.name === 'AbortError') return;
      if (typeof requestError === 'object' && requestError !== null &&
        'code' in requestError && requestError.code === 'ERR_CANCELED') return;
      setError(getApiErrorMessage(requestError));
    }
  }, [question, mutation]);

  const copyMessage = useCallback(async (message: ChatMessage) => {
    try {
      await navigator.clipboard.writeText(message.text);
      setCopiedId(message.id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch {
      // Clipboard not available
    }
  }, []);

  function clearConversation() {
    abortRef.current?.abort();
    abortRef.current = null;
    mutation.reset();
    setMessages([]);
    setError('');
    setQuestion('');
  }

  return (
    <div className="page-stack">
      <PageHeader
        title="AI Research Assistant"
        description="Explore CKD research with answers grounded in retrieved medical evidence."
        action={<DemoBanner>Live assistant · Backend connection required</DemoBanner>}
      />
      <div className="assistant-layout">
        <section className="card chat-panel">
          <div className="chat-panel-header">
            <div className="chat-brand">
              <span className="assistant-brand-icon"><FlaskConical size={16} strokeWidth={1.5} /></span>
              <div>
                <h3 className="section-title">NephroAI research assistant</h3>
                <p className="section-subtitle">
                  <span className="online-indicator" /> Ready to research
                </p>
              </div>
            </div>
            <button
              className="btn btn-ghost clear-chat"
              onClick={clearConversation}
              disabled={!messages.length && !error}
            >
              <Eraser size={14} strokeWidth={1.5} /> Clear conversation
            </button>
          </div>

          <div className="chat-scroll" ref={scrollRef} aria-live="polite">
            {!messages.length && (
              <div className="chat-welcome">
                <span className="welcome-spark"><FlaskConical size={20} strokeWidth={1.5} /></span>
                <h2>What are you researching</h2>
                <p>
                  Ask a CKD research question. The assistant retrieves evidence from indexed
                  medical documents and shows source references for each response.
                </p>
                <div className="suggested-list">
                  {suggestedQuestions.map((item) => (
                    <button
                      key={item}
                      className="suggestion"
                      onClick={() => { setQuestion(item); void sendQuestion(item); }}
                    >
                      {item}
                      <ChevronRight size={14} strokeWidth={1.5} />
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((message) => {
              const { label: sLabel, tone: sTone } = statusLabel(message.status);
              return (
                <div key={message.id} className={`chat-message-wrap ${message.role}`}>
                  <div className={`chat-message ${message.role}`}>
                    {message.role === 'assistant' && (
                      <span className="message-label"><FlaskConical size={13} strokeWidth={1.5} /> NephroAI</span>
                    )}
                    <div className="message-body">
                      {message.role === 'assistant' ? (
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {message.text}
                        </ReactMarkdown>
                      ) : (
                        message.text
                      )}
                    </div>
                    {message.role === 'assistant' && (
                      <div className="message-actions-row">
                        <div className="answer-footnote">
                          <ShieldCheck size={13} /> Research support only · Verify evidence with cited source
                        </div>
                        <div className="message-action-btns">
                          {message.generationTimeMs && (
                            <span className="gen-time-badge">
                              <Clock size={10} /> {(message.generationTimeMs / 1000).toFixed(1)}s
                            </span>
                          )}
                          <button
                            className="copy-btn"
                            title="Copy response"
                            onClick={() => void copyMessage(message)}
                          >
                            {copiedId === message.id ? <Check size={12} /> : <Copy size={12} />}
                            {copiedId === message.id ? 'Copied' : 'Copy'}
                          </button>
                        </div>
                      </div>
                    )}
                  </div>

                  {message.role === 'assistant' && (
                    <div className="response-meta">
                      <span className={`status-pill status-${sTone}`}>{sLabel}</span>
                      {message.intent && (
                        <span>Intent: {message.intent}</span>
                      )}
                    </div>
                  )}

                  {message.role === 'assistant' && message.sources && message.sources.length > 0 && (
                    <div className="citation-list">
                      <strong>
                        <BookOpen size={13} /> Retrieved sources ({message.sources.length})
                      </strong>
                      {message.sources.map((source, index) => (
                        <div
                          className="citation-item"
                          key={`${sourceText(source, 'source', 'source')}-${sourceText(source, 'chunk_index', String(index))}-${index}`}
                        >
                          <FileText size={14} />
                          <span>
                            <b>{sourceText(source, 'source', 'Retrieved medical source')}</b>
                            <small>Chunk {sourceText(source, 'chunk_index', 'not specified')}</small>
                          </span>
                          <Check size={13} className="citation-check" />
                        </div>
                      ))}
                    </div>
                  )}

                  {message.role === 'assistant' && (!message.sources || message.sources.length === 0) && (
                    <div className="citation-empty">
                      <CircleHelp size={13} /> No source references were returned for this response.
                    </div>
                  )}
                </div>
              );
            })}

            {mutation.isPending && (
              <div className="chat-message assistant loading-answer">
                <span className="message-label"><FlaskConical size={13} strokeWidth={1.5} /> NephroAI</span>
                <div className="typing-indicator">
                  <i /><i /><i /> Searching evidence and preparing a response…
                </div>
              </div>
            )}

            {error && (
              <div className="inline-error" role="alert">
                <CircleHelp size={16} />
                <span>
                  <strong>Unable to get a response</strong>
                  {error}
                </span>
                <button
                  className="btn"
                  onClick={() => void sendQuestion(
                    messages.at(-1)?.role === 'user' ? messages.at(-1)?.text : question
                  )}
                >
                  Try again
                </button>
              </div>
            )}
          </div>

          <div className="chat-composer">
            <label className="sr-only" htmlFor="assistant-question">Your research question</label>
            <textarea
              id="assistant-question"
              ref={textareaRef}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey) {
                  event.preventDefault();
                  void sendQuestion();
                }
              }}
              placeholder="Ask a research question… (Enter to send, Shift+Enter for a new line)"
            />
            <button
              className="btn btn-primary chat-send"
              aria-label="Send research question"
              disabled={question.trim().length < 2 || mutation.isPending}
              onClick={() => void sendQuestion()}
            >
              <Send size={15} /><span>Send</span>
            </button>
          </div>
          <div className="chat-disclaimer">
            <ShieldCheck size={13} /> Responses support research and are not medical advice or a diagnosis.
          </div>
        </section>

        <aside className="assistant-aside">
          <section className="card aside-card">
            <div className="aside-heading">
              <span className="aside-icon"><FlaskConical size={17} /></span>
              <div>
                <h3 className="section-title">Evidence-first answers</h3>
                <p className="section-subtitle">How the assistant works</p>
              </div>
            </div>
            <div className="evidence-step">
              <span>01</span>
              <div>
                <strong>Ask a focused question</strong>
                <p>Specific research questions help retrieve relevant documents.</p>
              </div>
            </div>
            <div className="evidence-step">
              <span>02</span>
              <div>
                <strong>Hybrid RAG retrieval</strong>
                <p>BM25 + vector search + cross-encoder reranking finds the best evidence.</p>
              </div>
            </div>
            <div className="evidence-step">
              <span>03</span>
              <div>
                <strong>Review retrieved sources</strong>
                <p>Source references appear below each answer from the knowledge base.</p>
              </div>
            </div>
            <div className="evidence-step">
              <span>04</span>
              <div>
                <strong>Verify the evidence</strong>
                <p>Always consult the original guideline or publication.</p>
              </div>
            </div>
          </section>

          <section className="card safety-card">
            <ShieldCheck size={18} />
            <div>
              <strong>Research use only</strong>
              <p>NephroAI does not replace professional medical judgment. Do not enter identifiable patient information.</p>
            </div>
          </section>

          <section className="card aside-card">
            <h3 className="section-title">Try a research topic</h3>
            <div className="topic-links">
              {suggestedQuestions.map((item) => (
                <button
                  key={item}
                  onClick={() => { setQuestion(item); void sendQuestion(item); }}
                >
                  {item}
                  <ChevronRight size={13} />
                </button>
              ))}
            </div>
          </section>
        </aside>
      </div>
    </div>
  );
}

export default AssistantPage;
