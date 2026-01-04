import { useEffect, useState } from 'react';

export function Synonyms() {
  const [pairs, setPairs] = useState<Array<{ id: number, alias: string, canonical: string }>>([]);
  const [alias, setAlias] = useState('');
  const [canonical, setCanonical] = useState('');
  const load = () => {
    fetch('http://localhost:8000/synonyms')
      .then(res => res.json())
      .then((data) => setPairs(data));
  };
  useEffect(() => {
    load();
  }, []);
  const add = () => {
    const a = alias.trim();
    const c = canonical.trim();
    if (!a || !c) return;
    fetch('http://localhost:8000/synonyms', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ alias: a, canonical: c })
    }).then(() => {
      setAlias('');
      setCanonical('');
      load();
    });
  };
  const remove = (name: string) => {
    fetch(`http://localhost:8000/synonyms/${encodeURIComponent(name)}`, { method: 'DELETE' })
      .then(() => load());
  };
  return (
    <div className="bg-white p-6 rounded-lg shadow max-w-2xl mx-auto">
      <h2 className="text-2xl font-bold mb-4">Synonym Mapping</h2>
      <div className="flex gap-2 mb-3">
        <input
          value={alias}
          onChange={(e) => setAlias(e.target.value)}
          className="border rounded px-3 py-2 flex-1"
          placeholder="Alias (e.g., scallions)"
        />
        <input
          value={canonical}
          onChange={(e) => setCanonical(e.target.value)}
          className="border rounded px-3 py-2 flex-1"
          placeholder="Canonical (e.g., green onions)"
        />
        <button onClick={add} className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">
          Add/Update
        </button>
      </div>
      {pairs.length === 0 ? (
        <p className="text-sm text-gray-500">No synonyms defined.</p>
      ) : (
        <div className="space-y-2">
          {pairs.map(p => (
            <div key={p.id} className="flex items-center justify-between border rounded px-3 py-2">
              <div className="text-sm">
                <span className="font-semibold">{p.alias}</span>
                <span className="mx-2">→</span>
                <span>{p.canonical}</span>
              </div>
              <button onClick={() => remove(p.alias)} className="text-red-600 hover:underline text-xs">
                Remove
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
