export default function Home() {
  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <div className="mx-auto flex max-w-6xl flex-col gap-16 px-6 py-16">
        <header className="flex flex-col gap-6">
          <p className="text-sm font-semibold uppercase tracking-[0.2em] text-slate-400">
            NBA Matchup Lab
          </p>
          <h1 className="text-4xl font-semibold leading-tight md:text-5xl">
            Fast matchup context for smarter betting decisions.
          </h1>
          <p className="max-w-2xl text-lg text-slate-300">
            This UI will sit on top of the Python engine and surface rest,
            recent form, injuries, and predictions in one place.
          </p>
          <div className="flex flex-wrap gap-4">
            <button className="rounded-md bg-indigo-500 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-400">
              Explore Matchups
            </button>
            <button className="rounded-md border border-slate-700 px-5 py-3 text-sm font-semibold text-slate-200 transition hover:border-slate-500">
              View Sample Report
            </button>
          </div>
        </header>

        <section className="grid gap-6 md:grid-cols-3">
          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-6">
            <h2 className="text-lg font-semibold">Schedule context</h2>
            <p className="mt-2 text-sm text-slate-300">
              Rest advantage, back-to-backs, and games in the last 7 days.
            </p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-6">
            <h2 className="text-lg font-semibold">Recent form</h2>
            <p className="mt-2 text-sm text-slate-300">
              Last 5 results with scoring trends and opponent strength.
            </p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-6">
            <h2 className="text-lg font-semibold">Predictions</h2>
            <p className="mt-2 text-sm text-slate-300">
              Model output with spread, totals, and confidence indicators.
            </p>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-800 bg-gradient-to-r from-slate-900 via-slate-950 to-slate-900 p-8">
          <h2 className="text-2xl font-semibold">Coming next</h2>
          <p className="mt-3 max-w-3xl text-sm text-slate-300">
            We will wire in the Python backend, add a matchup selector, and
            visualize the report output in a clean, readable layout.
          </p>
        </section>
      </div>
    </main>
  )
}
