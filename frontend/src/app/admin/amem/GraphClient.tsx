'use client';

import { useEffect, useState, useRef, useCallback } from 'react';
import dynamic from 'next/dynamic';

// ForceGraph2D requires the window object, so we dynamically import it with ssr: false
const ForceGraph2D = dynamic(() => import('react-force-graph-2d'), { ssr: false });

export default function GraphClient({ initialData }: { initialData: any }) {
    const [data, setData] = useState(initialData);
    const [selectedNode, setSelectedNode] = useState<any>(null);
    const fgRef = useRef<any>();

    useEffect(() => {
        // Refresh data every 5 seconds to watch the brain "grow" live
        const interval = setInterval(async () => {
            try {
                const res = await fetch('/admin/amem/api');
                if (res.ok) {
                    const freshData = await res.json();
                    setData(freshData);
                }
            } catch (e) {
                console.error("Failed to fetch fresh graph data", e);
            }
        }, 5000);
        return () => clearInterval(interval);
    }, []);

    const handleNodeClick = useCallback((node: any) => {
        setSelectedNode(node);
        // Center logic
        if (fgRef.current) {
            fgRef.current.centerAt(node.x, node.y, 1000);
            fgRef.current.zoom(2, 2000);
        }
    }, []);

    return (
        <div className="relative w-full h-screen bg-neutral-900 overflow-hidden font-sans">
            <div className="absolute top-6 left-6 z-10 pointer-events-none">
                <h1 className="text-white text-3xl font-bold tracking-tight">A-Mem Visualizer</h1>
                <p className="text-neutral-400 mt-1">Live Zettelkasten Semantic Network</p>
                <div className="flex items-center gap-4 mt-4">
                    <div className="flex items-center gap-2">
                        <span className="w-3 h-3 rounded-full bg-blue-500"></span>
                        <span className="text-xs text-neutral-300 uppercase tracking-widest font-semibold">Nodes: {data?.nodes?.length || 0}</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <span className="w-3 h-3 rounded-full bg-neutral-600"></span>
                        <span className="text-xs text-neutral-300 uppercase tracking-widest font-semibold">Edges: {data?.edges?.length || 0}</span>
                    </div>
                </div>
            </div>

            <ForceGraph2D
                ref={fgRef}
                graphData={{ nodes: data?.nodes || [], links: data?.edges || [] }}
                nodeLabel="concept"
                nodeAutoColorBy="concept"
                nodeRelSize={8}
                linkDirectionalArrowLength={4}
                linkDirectionalArrowRelPos={1}
                linkColor={() => 'rgba(255,255,255,0.2)'}
                onNodeClick={handleNodeClick}
                backgroundColor="#171717"
            />

            {/* Node Inspector Panel */}
            {selectedNode && (
                <div className="absolute top-6 right-6 w-96 bg-neutral-800/90 backdrop-blur border border-neutral-700 p-6 rounded-2xl shadow-2xl z-10 text-white">
                    <div className="flex justify-between items-start mb-4">
                        <div>
                            <p className="text-xs text-blue-400 font-bold uppercase tracking-wider mb-1">Concept</p>
                            <h2 className="text-xl font-semibold leading-tight">{selectedNode.concept}</h2>
                        </div>
                        <button
                            onClick={() => setSelectedNode(null)}
                            className="text-neutral-400 hover:text-white transition"
                        >
                            ✕
                        </button>
                    </div>

                    <div className="mb-6">
                        <p className="text-xs text-neutral-400 font-bold uppercase tracking-wider mb-2">Memory Content</p>
                        <p className="text-sm text-neutral-200 leading-relaxed bg-neutral-900/50 p-4 rounded-xl border border-neutral-700/50">
                            "{selectedNode.content}"
                        </p>
                    </div>

                    <div>
                        <p className="text-xs text-neutral-400 font-bold uppercase tracking-wider mb-2">Metadata</p>
                        <div className="flex flex-wrap gap-2">
                            <span className="px-2 py-1 bg-neutral-700 text-xs rounded text-neutral-300 font-mono">ID: {selectedNode.id.split('-')[0]}</span>
                            {selectedNode.tags?.map((tag: str) => (
                                <span key={tag} className="px-2 py-1 bg-blue-500/20 text-blue-300 text-xs rounded border border-blue-500/30">
                                    #{tag}
                                </span>
                            ))}
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
