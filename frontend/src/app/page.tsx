"use client";

import {useState} from "react";

import {GraphView} from "@/components/graph/GraphView";
import {
    type AnalysisReport,
    generateReport,
    ingestSource,
    search,
    type SearchResult,
} from "@/lib/api";

const errText = (e: unknown) => (e instanceof Error ? e.message : String(e));

export default function Home() {
    const [sourceType, setSourceType] = useState("text");
    const [source, setSource] = useState("");
    const [query, setQuery] = useState("");
    const [status, setStatus] = useState("");
    const [results, setResults] = useState<SearchResult[]>([]);
    const [report, setReport] = useState<AnalysisReport | null>(null);
    const [graphKey, setGraphKey] = useState(0);
    const [busy, setBusy] = useState(false);

    async function handleIngest() {
        setBusy(true);
        setStatus("Ingesting…");

        try {
            const res = await ingestSource(sourceType, source, "manual");
            const doc = res.documents[0];

            setStatus(
                `Ingested ${res.documents.length} doc(s): ${doc?.chunk_count ?? 0} chunks, ` +
                `${doc?.entity_count ?? 0} entities.`,
            );
            setGraphKey((k) => k + 1);
        } catch (e) {
            setStatus(`Error: ${errText(e)}`);
        } finally {
            setBusy(false);
        }
    }

    async function handleSearch() {
        setBusy(true);

        try {
            setResults(await search(query));
        } catch (e) {
            setStatus(`Error: ${errText(e)}`);
        } finally {
            setBusy(false);
        }
    }

    async function handleReport() {
        setBusy(true);
        setStatus("Generating report…");

        try {
            setReport(await generateReport(query));
            setStatus("");
        } catch (e) {
            setStatus(`Error: ${errText(e)}`);
        } finally {
            setBusy(false);
        }
    }

    const inputCls = "rounded border border-slate-800 bg-slate-900 px-3 py-2 text-sm";
    const label = "text-xs font-semibold uppercase tracking-wider text-slate-400";

    return (
        <main className="mx-auto max-w-5xl space-y-8 p-8">
            <header>
                <h1 className="text-2xl font-bold tracking-tight">OSINT Analyzer</h1>
                <p className="text-sm text-slate-400">
                    Ingest sources → extract entities → semantic search → AI analysis with citations.
                </p>
            </header>

            <section className="space-y-2">
                <h2 className={label}>Ingest</h2>
                <div className="flex gap-2">
                    <select
                        value={sourceType}
                        onChange={(e) => setSourceType(e.target.value)}
                        className={inputCls}
                    >
                        <option value="text">text</option>
                        <option value="url">url</option>
                        <option value="rss">rss</option>
                    </select>
                    <input
                        value={source}
                        onChange={(e) => setSource(e.target.value)}
                        placeholder="Paste text or a URL…"
                        className={`flex-1 ${inputCls}`}
                    />
                    <button
                        onClick={handleIngest}
                        disabled={busy}
                        className="rounded bg-sky-600 px-4 text-sm font-medium hover:bg-sky-500 disabled:opacity-50"
                    >
                        Ingest
                    </button>
                </div>
                {status && <p className="text-xs text-slate-400">{status}</p>}
            </section>

            <section className="space-y-2">
                <h2 className={label}>Analyze</h2>
                <div className="flex gap-2">
                    <input
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        placeholder="Query…"
                        className={`flex-1 ${inputCls}`}
                    />
                    <button
                        onClick={handleSearch}
                        disabled={busy}
                        className="rounded bg-slate-700 px-4 text-sm hover:bg-slate-600 disabled:opacity-50"
                    >
                        Search
                    </button>
                    <button
                        onClick={handleReport}
                        disabled={busy}
                        className="rounded bg-emerald-600 px-4 text-sm font-medium hover:bg-emerald-500 disabled:opacity-50"
                    >
                        Report
                    </button>
                </div>
                {results.map((r) => (
                    <div
                        key={`${r.document_id}:${r.excerpt.slice(0, 12)}`}
                        className="rounded border border-slate-800 bg-slate-900/50 p-3 text-sm"
                    >
                        <div className="flex justify-between">
                            <span className="text-slate-300">{r.source_uri || "inline"}</span>
                            <span className="text-xs text-slate-500">score {r.score.toFixed(3)}</span>
                        </div>
                        <p className="mt-1 text-slate-400">{r.excerpt}</p>
                    </div>
                ))}
            </section>

            {report && (
                <section className="space-y-3 rounded border border-slate-800 bg-slate-900/50 p-4">
                    <h2 className={label}>Report</h2>
                    <p className="text-slate-200">{report.summary}</p>
                    {report.key_entities.length > 0 && (
                        <div>
                            <p className="mb-1 text-xs uppercase text-slate-500">Key entities</p>
                            <div className="flex flex-wrap gap-1">
                                {report.key_entities.map((e, i) => (
                                    <span
                                        key={`${i}:${e}`}
                                        className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-300"
                                    >
                                        {e}
                                    </span>
                                ))}
                            </div>
                        </div>
                    )}
                    {report.citations.length > 0 && (
                        <div>
                            <p className="mb-1 text-xs uppercase text-slate-500">Citations</p>
                            <ul className="space-y-1">
                                {report.citations.map((c, i) => (
                                    <li key={`${c.source_uri}:${i}`} className="text-xs text-slate-400">
                                        <span className="text-slate-300">{c.source_uri || "inline"}</span> — {c.excerpt}
                                    </li>
                                ))}
                            </ul>
                        </div>
                    )}
                    {report.decision_log.length > 0 && (
                        <div>
                            <p className="mb-1 text-xs uppercase text-slate-500">Decision log</p>
                            <ol className="list-inside list-decimal text-xs text-slate-400">
                                {report.decision_log.map((s, i) => (
                                    <li key={`${i}:${s}`}>{s}</li>
                                ))}
                            </ol>
                        </div>
                    )}
                </section>
            )}

            <section className="space-y-2">
                <h2 className={label}>Knowledge graph</h2>
                <GraphView refreshKey={graphKey}/>
            </section>
        </main>
    );
}
