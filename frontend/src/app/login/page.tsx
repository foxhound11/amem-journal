import dynamic from 'next/dynamic'

// Dynamically import the client component to avoid @supabase/ssr
// env var validation during Vercel's static page generation
const LoginForm = dynamic(() => import('./LoginForm'), { ssr: false })

export default function LoginPage() {
    return <LoginForm />
}
