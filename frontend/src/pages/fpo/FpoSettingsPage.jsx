import React, { useEffect, useState } from 'react';
import { Settings, BookOpen, RefreshCw } from 'lucide-react';
import { api } from '../../services/api';

export default function FpoSettingsPage() {
  const [status, setStatus] = useState(null);
  const [docs, setDocs] = useState([]);
  const [reindexMsg, setReindexMsg] = useState('');

  const loadAll = async () => {
    const [st, docList] = await Promise.all([api.getSettingsStatus(), api.listKnowledgeDocs()]);
    setStatus(st);
    setDocs(docList);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleReindex = async () => {
    const res = await api.reindexKnowledge();
    setReindexMsg(`Re-indexed ${res.documents_ingested} documents and ${res.chunks_created} chunks.`);
    loadAll();
  };

  if (!status) return <div className="card text-sm text-uzhavan-muted">Loading system configuration...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-uzhavan-text flex items-center gap-2">
          <Settings className="h-5 w-5 text-uzhavan-primary" />
          <span>System Settings & Model Configuration</span>
        </h1>
        <p className="text-xs text-uzhavan-muted">
          Configured runtime providers for NLP (Qwen/Qwen3-8B), ASR, TTS, database backend, and verified knowledge base.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <div className="card space-y-1.5 text-xs">
          <div className="font-semibold text-sm text-uzhavan-text">NLP Engine</div>
          <div>
            Provider: <span className="font-medium text-uzhavan-text">{status.nlp.provider}</span>
          </div>
          <div>
            Model: <span className="font-medium text-uzhavan-text">{status.nlp.model}</span>
          </div>
          <div>
            Endpoint:{' '}
            <span className={`font-medium ${status.nlp.live_configured ? 'text-uzhavan-primary' : 'text-uzhavan-muted'}`}>
              {status.nlp.live_configured ? 'Configured' : 'Not configured (Demo fallback active)'}
            </span>
          </div>
        </div>

        <div className="card space-y-1.5 text-xs">
          <div className="font-semibold text-sm text-uzhavan-text">Voice (ASR & TTS)</div>
          <div>
            ASR Mode: <span className="font-medium text-uzhavan-text">{status.voice.asr.mode}</span>
          </div>
          <div>
            ASR Model: <span className="font-medium text-uzhavan-text">{status.voice.asr.candidate_model}</span>
          </div>
          <div>
            TTS Mode: <span className="font-medium text-uzhavan-text">{status.voice.tts.mode}</span>
          </div>
          <div>
            TTS Model: <span className="font-medium text-uzhavan-text">{status.voice.tts.candidate_model}</span>
          </div>
        </div>

        <div className="card space-y-1.5 text-xs">
          <div className="font-semibold text-sm text-uzhavan-text">Infrastructure</div>
          <div>
            Database: <span className="font-medium text-uzhavan-text">{status.database_dialect}</span>
          </div>
          <div>
            Demo Auth Selector:{' '}
            <span className="font-medium text-uzhavan-text">{status.demo_auth_enabled ? 'Enabled' : 'Disabled'}</span>
          </div>
          <div>
            Payment Mode: <span className="font-medium text-uzhavan-text">{status.payment_provider}</span>
          </div>
          <div>
            Verified KB Docs: <span className="font-medium text-uzhavan-text">{status.knowledge_documents_count}</span>
          </div>
        </div>
      </div>

      <section className="card space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-uzhavan-border">
          <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-uzhavan-primary" />
            <span>Verified Agricultural Knowledge Base ({docs.length} Documents)</span>
          </h2>
          <button type="button" onClick={handleReindex} className="btn-secondary text-xs py-2 min-h-[38px]">
            <RefreshCw className="h-4 w-4" />
            <span>Re-index Knowledge Chunks</span>
          </button>
        </div>

        {reindexMsg && (
          <div className="rounded-lg bg-uzhavan-leaf-soft px-3 py-2 text-xs text-uzhavan-primary font-medium">
            {reindexMsg}
          </div>
        )}

        <ul className="divide-y divide-uzhavan-border">
          {docs.map((d) => (
            <li key={d.doc_code} className="py-2.5 first:pt-0 last:pb-0 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-medium text-uzhavan-text">
                  {d.doc_code}: {d.title}
                </span>
                <span className="text-uzhavan-primary font-medium">
                  {d.crop} • {d.verification_status}
                </span>
              </div>
              <div className="text-uzhavan-muted mt-0.5">
                {d.issuing_organization} • {d.publication_date}
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
