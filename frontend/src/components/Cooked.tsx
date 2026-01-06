import { useEffect, useState } from 'react';

export function Cooked() {
  const [weekMeals, setWeekMeals] = useState<Array<{ id: number, recipe_id: number, title: string, cooked_at: string, source_url?: string | null, source_book?: string | null, source_page?: string | null }>>([]);
  const [summary, setSummary] = useState<Array<{ recipe_id: number, title: string, count: number, source_url?: string | null, source_book?: string | null, source_page?: string | null }>>([]);
  const loadWeek = () => {
    fetch('http://localhost:8000/cooked/week')
      .then(res => res.json())
      .then((data) => setWeekMeals(data.meals || []));
  };
  const loadSummary = () => {
    fetch('http://localhost:8000/cooked/summary')
      .then(res => res.json())
      .then((data) => setSummary(data.summary || []));
  };
  useEffect(() => {
    loadWeek();
    loadSummary();
  }, []);
  return (
    <div className="space-y-6">
      <div className="bg-white p-4 rounded-lg shadow">
        <div className="flex justify-between items-center">
          <h2 className="text-xl font-bold">Cooked This Week</h2>
          <button onClick={() => loadWeek()} className="text-xs px-2 py-1 border rounded">Refresh</button>
        </div>
        {weekMeals.length === 0 ? (
          <p className="text-sm text-gray-500 mt-2">No meals logged for this week.</p>
        ) : (
          <ul className="list-disc list-inside mt-2">
            {weekMeals.map(m => (
              <li key={m.id}>
                {m.source_url ? (
                  <a href={m.source_url} target="_blank" rel="noreferrer" className="text-blue-600 hover:underline">
                    {m.title}
                  </a>
                ) : (
                  <span>{m.title}</span>
                )}
                {(m.source_book || m.source_page) && (
                  <span className="ml-2 text-sm text-gray-500 italic">
                    {m.source_book && <span>{m.source_book}</span>}
                    {m.source_book && m.source_page && <span>, </span>}
                    {m.source_page && <span>Page {m.source_page}</span>}
                  </span>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="bg-white p-4 rounded-lg shadow">
        <div className="flex justify-between items-center">
          <h2 className="text-xl font-bold">All-Time Summary</h2>
          <button onClick={() => loadSummary()} className="text-xs px-2 py-1 border rounded">Refresh</button>
        </div>
        {summary.length === 0 ? (
          <p className="text-sm text-gray-500 mt-2">No meals logged.</p>
        ) : (
          <div className="mt-2">
            {summary.map(s => (
              <div key={s.recipe_id} className="flex justify-between border-b py-1">
                <div>
                  {s.source_url ? (
                    <a href={s.source_url} target="_blank" rel="noreferrer" className="text-blue-600 hover:underline">
                      {s.title}
                    </a>
                  ) : (
                    <span>{s.title}</span>
                  )}
                  {(s.source_book || s.source_page) && (
                    <span className="ml-2 text-sm text-gray-500 italic">
                      {s.source_book && <span>{s.source_book}</span>}
                      {s.source_book && s.source_page && <span>, </span>}
                      {s.source_page && <span>Page {s.source_page}</span>}
                    </span>
                  )}
                </div>
                <span className="text-gray-600">{s.count}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
