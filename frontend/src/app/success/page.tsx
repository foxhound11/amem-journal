import Link from 'next/link'

export default function SuccessPage() {
    return (
        <main className="min-h-screen bg-slate-950 flex flex-col items-center justify-center px-6">
            {/* Ambient glow */}
            <div className="absolute inset-0 overflow-hidden pointer-events-none">
                <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-64 h-64 bg-violet-600/15 rounded-full blur-3xl" />
            </div>

            <div className="relative text-center max-w-sm">
                {/* Checkmark */}
                <div className="w-20 h-20 rounded-full bg-violet-600/20 border border-violet-600/40 flex items-center justify-center mx-auto mb-6">
                    <svg viewBox="0 0 24 24" fill="none" className="w-10 h-10 text-violet-400" stroke="currentColor" strokeWidth={2}>
                        <polyline points="20 6 9 17 4 12" />
                    </svg>
                </div>

                <h1 className="text-2xl font-bold text-white mb-3">Done for today</h1>
                <p className="text-slate-400 leading-relaxed mb-2">
                    Your reflection is saved. Memoria is processing it in the background — your memory network is evolving.
                </p>
                <p className="text-slate-600 text-sm mb-10">See you tomorrow.</p>

                {/* Subtle memory graph hint */}
                <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-4 mb-8">
                    <p className="text-xs text-slate-500">
                        💡 A-Mem is linking today&apos;s entry to your existing memories and updating the knowledge graph.
                    </p>
                </div>

                <Link
                    href="/admin/amem"
                    className="text-sm text-violet-400 hover:text-violet-300 transition underline underline-offset-4"
                >
                    View memory graph →
                </Link>
            </div>
        </main>
    )
}
