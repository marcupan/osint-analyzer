"use client";

import dynamic from "next/dynamic";
import {useEffect, useState} from "react";

import {getGraph, type GraphData} from "@/lib/api";

// react-force-graph-2d touches canvas/window → load it client-only.
const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), {ssr: false});

type ViewData = {
    nodes: { id: string; type?: string }[];
    links: { source: string; target: string }[];
};

export function GraphView({refreshKey}: { refreshKey: number }) {
    const [data, setData] = useState<ViewData>({nodes: [], links: []});

    useEffect(() => {
        getGraph()
            .then((g: GraphData) =>
                setData({
                    nodes: g.nodes.map((n) => ({id: n.id, type: n.type})),
                    // react-force-graph uses `links`; the backend returns `edges`.
                    links: g.edges.map((e) => ({source: e.source, target: e.target})),
                }),
            )
            .catch(() => setData({nodes: [], links: []}));
    }, [refreshKey]);

    if (data.nodes.length === 0) {
        return <p className="text-sm text-slate-500">No graph yet — ingest a source to populate it.</p>;
    }

    return (
        <div className="overflow-hidden rounded border border-slate-800" style={{height: 400}}>
            <ForceGraph2D
                graphData={data}
                nodeLabel="id"
                nodeAutoColorBy="type"
                linkDirectionalArrowLength={4}
                backgroundColor="#020617"
            />
        </div>
    );
}
