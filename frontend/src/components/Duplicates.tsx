import { useEffect, useState } from 'react';
import { DuplicatePair } from '../types';

export function Duplicates() {
  const [pairs, setPairs] = useState<DuplicatePair[]>([]);
  const [minTitle, setMinTitle] = useState('0.85');
  const [minIngredients, setMinIngredients] = useState('0.6');
  const [loading, setLoading] = useState(false);

  const fetchPairs = () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (minTitle) params.append('min_title', minTitle);
    if (minIngredients) params.append('min_ingredients', minIngredients);
    fetch(`http://localhost:8000/recipes/duplicates?${params.toString()}`)
      .then(res => res.json())
      .then((data: { pairs: DuplicatePair[] }) => {
        setPairs(data.pairs || []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchPairs();
  }, []);

  const deleteRecipe = (id: number) => {
    if (!confirm('Delete this recipe?')) return;
    fetch(`http://localhost:8000/recipes/${id}`, { method: 'DELETE' })
      .then(res => {
        if (res.ok) fetchPairs();
      });
  };

  return (
    <div className="bg-white rounded-lg shadow p-4">
      <div className="flex items-end gap-3 mb-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Min Title Similarity</label>
          <input
            value={minTitle}
            onChange={(e) => setMinTitle(e.target.value)}
            className="border rounded px-3 py-2 w-32"
            placeholder="0.85"
            title="0–1 Jaccard of title tokens"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Min Ingredient Similarity</label>
          <input
            value={minIngredients}
            onChange={(e) => setMinIngredients(e.target.value)}
            className="border rounded px-3 py-2 w-32"
            placeholder="0.6"
            title="0–1 Jaccard of ingredient tokens"
          />
        </div>
        <button onClick={fetchPairs} className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">
          Find Duplicates
        </button>
      </div>

      {loading ? (
        <div className="text-center py-8 text-gray-500">Searching...</div>
      ) : pairs.length === 0 ? (
        <div className="text-center py-8 text-gray-500">No potential duplicates found.</div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left border-b">
                <th className="px-3 py-2">Recipe A</th>
                <th className="px-3 py-2">Recipe B</th>
                <th className="px-3 py-2">Title Score</th>
                <th className="px-3 py-2">Ingredient Score</th>
                <th className="px-3 py-2">Shared Tokens</th>
                <th className="px-3 py-2">Actions</th>
              </tr>
            </thead>
            <tbody>
              {pairs.map(p => (
                <tr key={`${p.a_id}-${p.b_id}`} className="border-b">
                  <td className="px-3 py-2">
                    <div className="font-semibold">{p.a_title}</div>
                    <div className="text-gray-500">#{p.a_id}</div>
                  </td>
                  <td className="px-3 py-2">
                    <div className="font-semibold">{p.b_title}</div>
                    <div className="text-gray-500">#{p.b_id}</div>
                  </td>
                  <td className="px-3 py-2">{p.title_score}</td>
                  <td className="px-3 py-2">{p.ingredient_score}</td>
                  <td className="px-3 py-2">
                    {p.shared.length === 0 ? (
                      <span className="text-gray-400">—</span>
                    ) : (
                      <div className="flex flex-wrap gap-1">
                        {p.shared.slice(0, 8).map(s => (
                          <span key={s} className="text-xs px-2 py-1 rounded-full border">{s}</span>
                        ))}
                      </div>
                    )}
                  </td>
                  <td className="px-3 py-2">
                    <div className="flex gap-2">
                      <button onClick={() => deleteRecipe(p.b_id)} className="text-red-600 border px-2 py-1 rounded hover:bg-red-50">
                        Delete B
                      </button>
                      <button onClick={() => deleteRecipe(p.a_id)} className="text-red-600 border px-2 py-1 rounded hover:bg-red-50">
                        Delete A
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
