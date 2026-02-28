'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'

interface ExerciseContent {
    title: string
    objective: string
    steps: string[]
}

interface TodayClientProps {
    exercise: {
        structured_content: ExerciseContent
    } | null
    introMessage: string
    programLabel: string
    userId: string
}

export default function TodayClient({ exercise, introMessage, programLabel, userId }: TodayClientProps) {
    const router = useRouter()
    const content = exercise?.structured_content
    const steps = content?.steps ?? []

    // One response string per step
    const [responses, setResponses] = useState<string[]>(steps.map(() => ''))
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState('')

    function updateResponse(idx: number, val: string) {
        setResponses(prev => {
            const next = [...prev]
            next[idx] = val
            return next
        })
    }

    const allFilled = responses.every(r => r.trim().length > 0)
    const progress = responses.filter(r => r.trim().length > 0).length

    async function handleSubmit(e: React.FormEvent) {
        e.preventDefault()
        if (!allFilled) return
        setLoading(true)
        setError('')

        // Concatenate step responses into a single journal text
        const journalText = steps
            .map((step, i) => `[Step ${i + 1}: ${step.substring(0, 80)}...]\n${responses[i]}`)
            .join('\n\n')

        try {
            const res = await fetch('/api/submit-journal', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    journal_text: journalText,
                    date: new Date().toISOString().split('T')[0],
                    user_id: userId,
                }),
            })

            if (!res.ok) throw new Error('Submission failed')
            router.push('/success')
        } catch {
            setError('Something went wrong. Try again.')
            setLoading(false)
        }
    }

    if (!content) {
        return (
            <main className="min-h-screen flex items-center justify-center px-6">
                <div className="text-center">
                    <div className="text-5xl mb-4">📚</div>
                    <h1 className="text-xl font-semibold text-white mb-2">Library is empty</h1>
                    <p className="text-slate-400 text-sm">No exercises loaded yet. Run the book extraction pipeline first.</p>
                </div>
            </main>
        )
    }

    return (
        <main className="min-h-screen bg-slate-950 pb-safe">
            <div className="max-w-lg mx-auto px-5 pt-safe pt-8 pb-10">

                {/* Header bar */}
                <div className="flex items-center justify-between mb-8">
                    <div>
                        <p className="text-xs font-semibold text-violet-400 tracking-widest uppercase">{programLabel}</p>
                        <h1 className="text-xl font-bold text-white mt-0.5">Today&apos;s Session</h1>
                    </div>
                    <div className="w-10 h-10 rounded-full bg-violet-600/20 border border-violet-600/30 flex items-center justify-center">
                        <svg viewBox="0 0 24 24" fill="none" className="w-5 h-5 text-violet-400" stroke="currentColor" strokeWidth={1.5}>
                            <circle cx="5" cy="12" r="1.5" fill="currentColor" />
                            <circle cx="12" cy="5" r="1.5" fill="currentColor" />
                            <circle cx="19" cy="12" r="1.5" fill="currentColor" />
                            <circle cx="12" cy="19" r="1.5" fill="currentColor" />
                            <circle cx="12" cy="12" r="2" fill="currentColor" />
                            <line x1="12" y1="7" x2="12" y2="10" stroke="currentColor" strokeWidth={1.5} />
                            <line x1="12" y1="14" x2="12" y2="17" stroke="currentColor" strokeWidth={1.5} />
                            <line x1="7" y1="12" x2="10" y2="12" stroke="currentColor" strokeWidth={1.5} />
                            <line x1="14" y1="12" x2="17" y2="12" stroke="currentColor" strokeWidth={1.5} />
                        </svg>
                    </div>
                </div>

                {/* Intro message from A-Mem planner */}
                {introMessage && (
                    <div className="bg-violet-950/40 border border-violet-800/40 rounded-2xl p-5 mb-6">
                        <p className="text-sm text-violet-200 leading-relaxed italic">&ldquo;{introMessage}&rdquo;</p>
                    </div>
                )}

                {/* Exercise header */}
                <div className="mb-6">
                    <h2 className="text-2xl font-bold text-white leading-tight">{content.title}</h2>
                    <p className="text-slate-400 text-sm mt-2 leading-relaxed">{content.objective}</p>
                </div>

                {/* Progress indicator */}
                <div className="mb-6">
                    <div className="flex items-center justify-between mb-2">
                        <span className="text-xs text-slate-500 font-medium">{progress}/{steps.length} steps answered</span>
                        <span className="text-xs text-slate-500">{Math.round((progress / steps.length) * 100)}%</span>
                    </div>
                    <div className="h-1 bg-slate-800 rounded-full overflow-hidden">
                        <div
                            className="h-full bg-violet-500 rounded-full transition-all duration-500"
                            style={{ width: `${(progress / steps.length) * 100}%` }}
                        />
                    </div>
                </div>

                {/* Per-step input cards */}
                <form onSubmit={handleSubmit} className="space-y-5">
                    {steps.map((step, idx) => (
                        <div
                            key={idx}
                            className={`rounded-2xl border transition-all duration-200 overflow-hidden ${responses[idx].trim()
                                ? 'border-violet-600/50 bg-slate-900/80'
                                : 'border-slate-800 bg-slate-900/40'
                                }`}
                        >
                            {/* Step header */}
                            <div className="flex items-start gap-3 px-4 pt-4 pb-3 border-b border-slate-800/60">
                                <div className={`flex-shrink-0 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold transition-colors duration-200 ${responses[idx].trim()
                                    ? 'bg-violet-600 text-white'
                                    : 'bg-slate-800 text-slate-400'
                                    }`}>
                                    {responses[idx].trim() ? '✓' : idx + 1}
                                </div>
                                <p className="text-sm text-slate-300 leading-relaxed">{step}</p>
                            </div>

                            {/* Textarea */}
                            <textarea
                                id={`step-${idx}`}
                                value={responses[idx]}
                                onChange={(e) => updateResponse(idx, e.target.value)}
                                rows={3}
                                placeholder="Write your response here..."
                                className="w-full bg-transparent px-4 py-3 text-sm text-white placeholder-slate-600 resize-none focus:outline-none leading-relaxed"
                            />
                        </div>
                    ))}

                    {error && (
                        <p className="text-red-400 text-sm text-center">{error}</p>
                    )}

                    {/* Submit */}
                    <button
                        type="submit"
                        disabled={!allFilled || loading}
                        className={`w-full py-4 rounded-2xl font-semibold text-base transition-all duration-200 active:scale-[0.98] ${allFilled && !loading
                            ? 'bg-violet-600 hover:bg-violet-500 text-white shadow-lg shadow-violet-600/30'
                            : 'bg-slate-800 text-slate-500 cursor-not-allowed'
                            }`}
                    >
                        {loading ? (
                            <span className="flex items-center justify-center gap-2">
                                <svg className="animate-spin w-5 h-5" viewBox="0 0 24 24" fill="none">
                                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                                </svg>
                                Saving...
                            </span>
                        ) : allFilled ? 'Complete & Submit →' : `Answer all ${steps.length} steps to continue`}
                    </button>
                </form>

            </div>
        </main>
    )
}
