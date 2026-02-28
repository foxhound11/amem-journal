import { supabase } from '@/lib/supabase';
import { redirect } from 'next/navigation';

export const revalidate = 0; // Disable caching so it pulls a fresh exercise on reload

export default async function TodayPage({
  searchParams,
}: {
  searchParams: { [key: string]: string | string[] | undefined };
}) {
  const isSuccess = searchParams?.success === 'true';
  // Fetch a random exercise from the library
  // In Milestone 3, this will be determined by the Agentic Runtime / AMem. 
  // For Milestone 2, we just pull a random one to test the UI.
  const { data: exercises, error } = await supabase
    .from('library_items')
    .select('*')
    .eq('type', 'exercise')
    .limit(50);

  if (error || !exercises || exercises.length === 0) {
    return (
      <main className="min-h-screen bg-neutral-50 p-6 flex items-center justify-center">
        <p className="text-neutral-500">Failed to load exercises or library is empty.</p>
      </main>
    );
  }

  // Pick a random exercise
  const exercise = exercises[Math.floor(Math.random() * exercises.length)];
  const content = exercise.structured_content;

  async function handleSubmit(formData: FormData) {
    'use server';
    const journalText = formData.get('journal_text');
    console.log("Saving Journal Entry to Supabase...");

    // Hardcoded dummy user ID for Milestone 2 testing until Auth is built
    const dummyUserId = '00000000-0000-0000-0000-000000000000';

    const { error } = await supabase.from('journal_entries').insert({
      user_id: dummyUserId,
      date: new Date().toISOString().split('T')[0],
      journal_text: journalText?.toString() || ""
    });

    if (error) {
      console.error("Failed to save journal:", error);
    } else {
      console.log("Saved successfully!");
      // In Milestone 3, this is where we will trigger the backend A-Mem python pipeline!
    }

    redirect('/?success=true');
  }

  if (isSuccess) {
    return (
      <main className="min-h-screen bg-neutral-50 flex flex-col items-center justify-center p-6 pb-20">
        <div className="bg-white p-10 rounded-3xl shadow-sm border border-green-100 text-center max-w-md w-full">
          <div className="w-16 h-16 bg-green-100 text-green-600 rounded-full flex items-center justify-center mx-auto mb-6 text-3xl">
            ✓
          </div>
          <h1 className="text-2xl font-bold text-neutral-900 mb-2">Journal Saved</h1>
          <p className="text-neutral-600 mb-8">Your reflection has been safely stored. A-Mem is analyzing it in the background.</p>
          <a href="/" className="px-6 py-3 bg-neutral-100 hover:bg-neutral-200 text-neutral-700 font-medium rounded-xl transition duration-200 inline-block">
            Write Another Entry
          </a>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-neutral-50 text-neutral-900 pb-20">
      <div className="max-w-2xl mx-auto px-6 pt-12">

        <header className="mb-10 text-center">
          <p className="text-sm font-semibold text-blue-600 tracking-wider uppercase mb-2">Today&apos;s Focus</p>
          <h1 className="text-3xl font-bold tracking-tight">{content.title}</h1>
          <p className="text-neutral-600 mt-4 leading-relaxed">{content.objective}</p>
        </header>

        <section className="bg-white rounded-2xl shadow-sm border border-neutral-100 p-8 mb-8">
          <h2 className="text-lg font-semibold mb-4 text-neutral-800">Instructions</h2>
          <ul className="space-y-4">
            {content.steps?.map((step: string, idx: number) => (
              <li key={idx} className="flex items-start gap-4">
                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-blue-100 text-blue-700 font-medium flex items-center justify-center text-sm mt-0.5">
                  {idx + 1}
                </span>
                <span className="text-neutral-700 leading-relaxed">{step}</span>
              </li>
            ))}
          </ul>
        </section>

        <form action={handleSubmit} className="space-y-6">
          <div className="space-y-2">
            <label htmlFor="journal_text" className="block text-sm font-medium text-neutral-700 font-semibold mb-2">
              Your Daily Journal
            </label>
            <textarea
              id="journal_text"
              name="journal_text"
              rows={8}
              placeholder="Reflect on the exercise and write down your thoughts..."
              required
              className="w-full rounded-2xl border-neutral-200 shadow-sm focus:border-blue-500 focus:ring-blue-500 bg-white p-5 resize-y transition shadow-inner font-mono text-sm leading-relaxed"
            />
          </div>

          <button
            type="submit"
            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-4 px-8 rounded-xl transition duration-200 shadow-md hover:shadow-lg active:scale-[0.98]"
          >
            Complete & Submit
          </button>
        </form>

      </div>
    </main>
  );
}
