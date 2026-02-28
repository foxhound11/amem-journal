'use client'

import { useState } from 'react'
import { createClient } from '@/lib/supabase'

export default function LoginPage() {
    const [email, setEmail] = useState('')
    const [sent, setSent] = useState(false)
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState('')

    async function handleSubmit(e: React.FormEvent) {
        e.preventDefault()
        setLoading(true)
        setError('')

        const supabase = createClient()
        const { error } = await supabase.auth.signInWithOtp({
            email,
            options: {
                emailRedirectTo: `${window.location.origin}/auth/callback`,
            },
        })

        if (error) {
            setError(error.message)
            setLoading(false)
        } else {
            setSent(true)
        }
    }

    return (
        <main className="min-h-[100dvh] bg-slate-950 flex flex-col items-center justify-center px-6">
            {/* Ambient glow */}
            <div className="absolute inset-0 overflow-hidden pointer-events-none">
                <div className="absolute top-1/3 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-violet-600/20 rounded-full blur-3xl" />
            </div>

            <div className="relative w-full max-w-sm">
                {/* Logo mark */}
                <div className="flex justify-center mb-8">
                    <div className="w-16 h-16 rounded-2xl bg-violet-600 flex items-center justify-center shadow-lg shadow-violet-600/30">
                        <svg viewBox="0 0 24 24" fill="none" className="w-8 h-8 text-white" stroke="currentColor" strokeWidth={1.5}>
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

                <h1 className="text-2xl font-bold text-white text-center mb-1">Memoria</h1>
                <p className="text-slate-400 text-center text-sm mb-10">Your daily journaling companion</p>

                {sent ? (
                    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-8 text-center">
                        <div className="text-4xl mb-4">📬</div>
                        <h2 className="text-white font-semibold text-lg mb-2">Check your email</h2>
                        <p className="text-slate-400 text-sm leading-relaxed">
                            We sent a magic link to <span className="text-violet-400">{email}</span>. Tap it to sign in — no password needed.
                        </p>
                    </div>
                ) : (
                    <form onSubmit={handleSubmit} className="space-y-4">
                        <div>
                            <label htmlFor="email" className="block text-sm font-medium text-slate-400 mb-2">
                                Email address
                            </label>
                            <input
                                id="email"
                                type="email"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                placeholder="you@example.com"
                                required
                                className="w-full bg-slate-900 border border-slate-800 rounded-xl px-4 py-3.5 text-white placeholder-slate-600 focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500 transition"
                            />
                        </div>

                        {error && (
                            <p className="text-red-400 text-sm">{error}</p>
                        )}

                        <button
                            type="submit"
                            disabled={loading || !email}
                            className="w-full bg-violet-600 hover:bg-violet-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-3.5 rounded-xl transition-all duration-200 shadow-lg shadow-violet-600/25 active:scale-[0.98]"
                        >
                            {loading ? 'Sending...' : 'Send magic link →'}
                        </button>
                    </form>
                )}
            </div>
        </main>
    )
}
