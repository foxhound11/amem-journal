import { redirect } from 'next/navigation'
import { createClient } from '@/lib/supabase-server'
import TodayClient from './TodayClient'

export const revalidate = 0

export default async function TodayPage() {
  const supabase = createClient()

  // Get authenticated user
  const { data: { user }, error: authError } = await supabase.auth.getUser()
  if (!user || authError) {
    redirect('/login')
  }

  const userId = user.id

  // Fetch the most recent daily plan for this user (from A-Mem planner)
  const { data: plan } = await supabase
    .from('daily_plans')
    .select('intro_message, primary_item_id')
    .eq('user_id', userId)
    .order('target_date', { ascending: false })
    .limit(1)
    .single()

  // If we have a planned item, use it. Otherwise fall back to a random exercise.
  let exercise = null
  if (plan?.primary_item_id) {
    const { data } = await supabase
      .from('library_items')
      .select('structured_content, title')
      .eq('id', plan.primary_item_id)
      .single()
    exercise = data
  } else {
    // Fallback: random exercise from library
    const { data: exercises } = await supabase
      .from('library_items')
      .select('structured_content, title')
      .eq('type', 'exercise')
      .eq('human_reviewed', true)
      .limit(50)

    if (exercises && exercises.length > 0) {
      exercise = exercises[Math.floor(Math.random() * exercises.length)]
    }
  }

  // Get program progress label
  const { data: enrollment } = await supabase
    .from('user_enrollments')
    .select('current_step_id, programs(title)')
    .eq('user_id', userId)
    .single()

  const programLabel = (enrollment?.programs as any)?.title ?? 'Your Program'
  const introMessage = plan?.intro_message ?? ''

  return (
    <TodayClient
      exercise={exercise}
      introMessage={introMessage}
      programLabel={programLabel}
      userId={userId}
    />
  )
}
