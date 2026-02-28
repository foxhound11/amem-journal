import { NextResponse } from 'next/server';
import { createClient } from '@/lib/supabase-server';

// Force dynamic — always fetch live data
export const dynamic = 'force-dynamic';

export async function GET() {
    try {
        const supabase = createClient();

        // Verify auth — defence-in-depth on top of middleware
        const { data: { user }, error: authError } = await supabase.auth.getUser();
        if (!user || authError) {
            return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
        }

        // Fetch this user's memory nodes
        const { data: nodes, error: nodesError } = await supabase
            .from('amem_memories')
            .select('id, concept, content, tags, date')
            .eq('user_id', user.id)
            .order('created_at', { ascending: true });

        if (nodesError) {
            console.error('Graph nodes fetch error:', nodesError);
            return NextResponse.json({ nodes: [], edges: [] }, { status: 500 });
        }

        // Fetch this user's edges
        const { data: edgeRows, error: edgesError } = await supabase
            .from('amem_edges')
            .select('source_id, target_id')
            .eq('user_id', user.id);

        if (edgesError) {
            console.error('Graph edges fetch error:', edgesError);
            return NextResponse.json({ nodes: nodes ?? [], edges: [] }, { status: 500 });
        }

        const edges = (edgeRows ?? []).map(e => ({
            source: e.source_id,
            target: e.target_id,
        }));

        return NextResponse.json({ nodes: nodes ?? [], edges });
    } catch (err) {
        console.error('Graph API error:', err);
        return NextResponse.json({ nodes: [], edges: [] }, { status: 500 });
    }
}
