const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type IngestedDoc = {
    document_id: string;
    title: string;
    chunk_count: number;
    entity_count: number;
};
export type IngestResponse = {
    source_type: string;
    documents: IngestedDoc[];
    total_chunks: number;
};
export type SearchResult = {
    document_id: string;
    source_uri: string;
    excerpt: string;
    score: number;
};
export type Citation = { document_id: string; source_uri: string; excerpt: string };
export type AnalysisReport = {
    id: string;
    query: string;
    summary: string;
    key_entities: string[];
    timeline_events: { date: string; event?: string }[];
    citations: Citation[];
    decision_log: string[];
    generated_at: string;
};
export type GraphNode = { id: string; type?: string; salience?: number };
export type GraphEdge = { source: string; target: string; relation?: string; weight?: number };
export type GraphData = { nodes: GraphNode[]; edges: GraphEdge[] };

async function postJson<T>(path: string, body: unknown): Promise<T> {
    const res = await fetch(`${BASE}${path}`, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body),
    });

    if (!res.ok) {
        throw new Error(`${res.status}: ${await res.text()}`);
    }

    return res.json() as Promise<T>;
}

export const ingestSource = (sourceType: string, source: string, title = "") =>
    postJson<IngestResponse>("/api/v1/ingest/", {source_type: sourceType, source, title});

export const search = (query: string, topK = 5) =>
    postJson<SearchResult[]>("/api/v1/search/", {query, top_k: topK});

export const generateReport = (query: string, maxSources = 5) =>
    postJson<AnalysisReport>("/api/v1/reports/", {query, max_sources: maxSources});

export async function getGraph(): Promise<GraphData> {
    const res = await fetch(`${BASE}/api/v1/graph/`);

    if (!res.ok) {
        throw new Error(`${res.status}`);
    }

    return res.json() as Promise<GraphData>;
}
