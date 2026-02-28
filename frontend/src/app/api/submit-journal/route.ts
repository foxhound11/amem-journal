import { NextRequest, NextResponse } from 'next/server'
import { createClient } from '@/lib/supabase-server'

export async function POST(req: NextRequest) {
    try {
        const { journal_text, date, user_id } = await req.json()

        if (!journal_text || !date || !user_id) {
            return NextResponse.json({ error: 'Missing required fields' }, { status: 400 })
        }

        const supabase = createClient()

        // Verify the user is authenticated and matches
        const { data: { user } } = await supabase.auth.getUser()
        if (!user || user.id !== user_id) {
            return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
        }

        // Save journal entry to Supabase
        const { error: insertError } = await supabase.from('journal_entries').insert({
            user_id,
            date,
            journal_text,
        })

        if (insertError) {
            console.error('Journal insert error:', insertError)
            return NextResponse.json({ error: 'Failed to save journal' }, { status: 500 })
        }

        // Fire the Python daily worker in the background
        // This uses a Vercel-compatible approach: we don't await it
        // The worker URL can be configured as an env var for production
        const workerUrl = process.env.DAILY_WORKER_URL
        if (workerUrl) {
            // Fire-and-forget to the Python backend worker
            fetch(`${workerUrl}/process`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'X-Worker-Secret': process.env.WORKER_SECRET ?? '' },
                body: JSON.stringify({ user_id, date, journal_text }),
            }).catch((err) => console.error('Worker trigger error (non-fatal):', err))
        } else {
            // In local dev without a worker URL, just log
            console.log(`[DEV] Worker would be triggered for user ${user_id} on ${date}`)
        }

        return NextResponse.json({ success: true })
    } catch (err) {
        console.error('Submit journal error:', err)
        return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
    }
}
