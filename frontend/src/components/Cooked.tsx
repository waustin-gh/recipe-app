import { useEffect, useState } from 'react';

export function Cooked() {
  const [weekMeals, setWeekMeals] = useState<Array<{ id: number, recipe_id: number, title: string, cooked_at: string }>>([]);
  const [summary, setSummary] = useState<Array<{ title: string, count: number }>>([]);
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
              <li key={m.id}>{m.title}</li>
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
              <div key={s.title} className="flex justify-between border-b py-1">
                <span>{s.title}</span>
                <span className="text-gray-600">{s.count}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
