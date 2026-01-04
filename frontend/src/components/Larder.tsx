import { useEffect, useState } from 'react';
import { Recipe } from '../types';
import { RecipeCard } from './RecipeCard';

interface LarderProps {
  onAddToCart: (recipeId: number) => void;
}

export function Larder({ onAddToCart }: LarderProps) {
  const [items, setItems] = useState<Array<{id: number, name: string, qty?: number, unit?: string}>>([]);
  const [newItem, setNewItem] = useState('');
  const [newQty, setNewQty] = useState('');
  const [newUnit, setNewUnit] = useState('');
  const [suggestions, setSuggestions] = useState<Array<{ recipe_id: number, title: string, missing_count: number, missing: string[] }>>([]);
  const [recipes, setRecipes] = useState<Recipe[]>([]);
  const fetchLarder = () => {
    fetch('http://localhost:8000/larder')
      .then(res => res.json())
      .then((data: Array<{ id: number, name: string, qty?: number, unit?: string }>) => {
        setItems(data);
      });
  };
  const addItem = () => {
    const v = newItem.trim();
    if (!v) return;
    const payload: any = { name: v };
    if (newQty.trim()) {
      payload.qty = parseFloat(newQty.trim());
    }
    if (newUnit.trim()) {
      payload.unit = newUnit.trim();
    }
    fetch('http://localhost:8000/larder', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    }).then(() => {
      setNewItem('');
      setNewQty('');
      setNewUnit('');
      fetchLarder();
      fetchSuggestions();
    });
  };
  const removeItem = (name: string) => {
    fetch(`http://localhost:8000/larder/${encodeURIComponent(name)}`, { method: 'DELETE' })
      .then(() => {
        fetchLarder();
        fetchSuggestions();
      });
  };
  const fetchSuggestions = () => {
    fetch('http://localhost:8000/suggested-recipes')
      .then(res => res.json())
      .then((data: { suggestions: Array<{ recipe_id: number, title: string, missing_count: number, missing: string[] }> }) => {
        setSuggestions(data.suggestions);
      });
  };
  const fetchRecipes = () => {
    fetch('http://localhost:8000/recipes')
      .then(res => res.json())
      .then((data: Recipe[]) => setRecipes(data));
  };
  useEffect(() => {
    fetchLarder();
    fetchSuggestions();
    fetchRecipes();
  }, []);
  const recipeMap = new Map(recipes.map(r => [r.id, r]));
  return (
    <div>
      <div className="bg-white p-4 rounded-lg shadow mb-6">
        <h2 className="text-xl font-bold mb-2">Larder</h2>
        <div className="flex gap-2 mb-2">
          <input
            value={newItem}
            onChange={(e) => setNewItem(e.target.value)}
            className="border rounded px-3 py-2 flex-1"
            placeholder="Add ingredient you already have"
          />
          <input
            value={newQty}
            onChange={(e) => setNewQty(e.target.value)}
            className="border rounded px-3 py-2 w-24"
            placeholder="Qty"
            title="Optional quantity (supports decimals)"
          />
          <input
            value={newUnit}
            onChange={(e) => setNewUnit(e.target.value)}
            className="border rounded px-3 py-2 w-24"
            placeholder="Unit"
            title="Optional unit (e.g., tsp, tbsp, cup, oz, lb, g, kg, clove, can)"
          />
          <button onClick={addItem} className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">Add</button>
        </div>
        {items.length === 0 ? (
          <p className="text-sm text-gray-500">No larder items yet.</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {items.map(li => (
              <span key={li.id} className="text-xs px-2 py-1 rounded-full border flex items-center gap-2">
                {li.name}{li.qty ? `: ${li.qty}${li.unit ? ` ${li.unit}` : ''}` : ''}
                <button onClick={() => removeItem(li.name)} className="text-red-600">×</button>
              </span>
            ))}
          </div>
        )}
      </div>
      <div className="bg-white p-4 rounded-lg shadow">
        <h2 className="text-xl font-bold mb-2">Suggested Recipes</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {suggestions.slice(0, 12).map(s => {
            const r = recipeMap.get(s.recipe_id);
            if (!r) return (
              <div key={s.recipe_id} className="border rounded p-3">
                <div className="font-semibold">{s.title}</div>
                <div className="text-xs text-gray-500">Missing: {s.missing_count}</div>
              </div>
            );
            return (
              <RecipeCard
                key={r.id}
                recipe={r}
                onAddToCart={onAddToCart}
              />
            );
          })}
        </div>
      </div>
    </div>
  );
}
