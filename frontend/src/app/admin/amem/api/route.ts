import { NextResponse } from 'next/server';
import path from 'path';
import fs from 'fs';

// Force dynamic so it doesn't cache the JSON file response
export const dynamic = 'force-dynamic';

export async function GET() {
    try {
        // Navigate up from /frontend to /backend
        const dataPath = path.join(process.cwd(), '..', 'backend', 'data', 'amem_viz_00000000-0000-0000-0000-000000000001.json');

        if (!fs.existsSync(dataPath)) {
            return NextResponse.json({ nodes: [], edges: [] });
        }

        const fileContents = fs.readFileSync(dataPath, 'utf8');
        const data = JSON.parse(fileContents);

        return NextResponse.json(data);
    } catch (err) {
        console.error("Error reading AMem Viz Data:", err);
        return NextResponse.json({ nodes: [], edges: [] }, { status: 500 });
    }
}
