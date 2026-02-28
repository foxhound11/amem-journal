import GraphClient from './GraphClient';

export default function AMemAdminPage() {
    return (
        <main className="w-full h-screen bg-neutral-900 border-t border-neutral-800">
            <GraphClient initialData={{ nodes: [], edges: [] }} />
        </main>
    );
}
