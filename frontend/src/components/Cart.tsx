import { useState, useEffect } from 'react';
import { CartItem } from '../types';

interface CartProps {
  onUpdate: () => void;
}

export function Cart({ onUpdate }: CartProps) {
  const [items, setItems] = useState<CartItem[]>([]);
  const [shoppingList, setShoppingList] = useState<string[]>([]);
  const [view, setView] = useState<'cart' | 'list'>('cart');
  const [loading, setLoading] = useState(true);
  const [scaleInputs, setScaleInputs] = useState<Record<number, string>>({});
  const [scaleErrors, setScaleErrors] = useState<Record<number, string>>({});
  const [removingIds, setRemovingIds] = useState<Record<number, boolean>>({});

  const fetchCart = () => {
    setLoading(true);
    fetch('http://localhost:8000/cart')
      .then(res => res.json())
      .then(data => {
        setItems(data);
        const map: Record<number, string> = {};
        data.forEach((ci: CartItem) => { map[ci.id] = String(ci.scale ?? 1); });
        setScaleInputs(map);
        setLoading(false);
      });
  };

  const removeFromCart = (itemId: number) => {
    return fetch(`http://localhost:8000/cart/${itemId}`, { method: 'DELETE' })
      .then(res => {
        if (!res.ok) {
          return res.text().then(t => {
            throw new Error(t || 'Failed to remove from cart');
          });
        }
        fetchCart();
        onUpdate();
      });
  };
  const markCooked = (itemId: number, recipeId: number) => {
    setRemovingIds(prev => ({ ...prev, [itemId]: true }));
    fetch('http://localhost:8000/cooked', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ recipe_id: recipeId })
    }).then(res => {
      if (res.ok) {
        removeFromCart(itemId)
          .then(() => {
            setRemovingIds(prev => {
              const { [itemId]: _, ...rest } = prev;
              return rest;
            });
          })
          .catch(err => {
            setRemovingIds(prev => {
              const { [itemId]: _, ...rest } = prev;
              return rest;
            });
            alert('Failed to remove from cart: ' + err.message);
          });
      } else {
        res.text().then(t => {
          setRemovingIds(prev => {
            const { [itemId]: _, ...rest } = prev;
            return rest;
          });
          alert('Failed to mark cooked: ' + t);
        });
      }
    });
  };

  const updateScale = (itemId: number, scale: number) => {
    const clamped = Math.max(0.1, Math.min(10, Math.round(scale * 10) / 10));
    fetch(`http://localhost:8000/cart/${itemId}/scale`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scale: clamped })
    })
    .then(res => res.json())
    .then(() => {
      setItems(prev => prev.map(ci => ci.id === itemId ? { ...ci, scale: clamped } : ci));
      setScaleInputs(prev => ({ ...prev, [itemId]: String(clamped) }));
      setScaleErrors(prev => ({ ...prev, [itemId]: '' }));
    });
  };
  const handleScaleChange = (itemId: number, value: string) => {
    setScaleInputs(prev => ({ ...prev, [itemId]: value }));
    const num = Number(value);
    if (Number.isNaN(num)) {
      setScaleErrors(prev => ({ ...prev, [itemId]: 'Enter a number' }));
    } else {
      setScaleErrors(prev => ({ ...prev, [itemId]: '' }));
    }
  };
  const commitScale = (itemId: number) => {
    const raw = scaleInputs[itemId] ?? '';
    const num = Number(raw);
    if (Number.isNaN(num)) {
      setScaleErrors(prev => ({ ...prev, [itemId]: 'Enter a number' }));
      return;
    }
    updateScale(itemId, num);
  };

  const clearCart = () => {
    if (!confirm("Are you sure you want to clear the cart?")) return;
    fetch('http://localhost:8000/cart', { method: 'DELETE' })
      .then(() => {
        fetchCart();
        onUpdate();
      });
  };

  const generateList = () => {
    fetch('http://localhost:8000/shopping-list')
      .then(res => res.json())
      .then(data => {
        setShoppingList(data.shopping_list);
        setView('list');
      });
  };

  useEffect(() => {
    fetchCart();
  }, []);

  const copyToClipboard = () => {
    const text = shoppingList.join('\n');
    navigator.clipboard.writeText(text).then(() => {
      alert("Copied to clipboard!");
    });
  };

  if (loading) return <div className="p-8 text-center">Loading cart...</div>;

  return (
    <div className="bg-white rounded-lg shadow-lg p-6 max-w-4xl mx-auto">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold">Grocery Cart</h2>
        <div className="space-x-2">
          <button 
            onClick={() => setView('cart')}
            className={`px-4 py-2 rounded ${view === 'cart' ? 'bg-blue-600 text-white' : 'bg-gray-100'}`}
          >
            Edit Cart
          </button>
          <button 
            onClick={generateList}
            className={`px-4 py-2 rounded ${view === 'list' ? 'bg-green-600 text-white' : 'bg-gray-100'}`}
            disabled={items.length === 0}
          >
            Shopping List
          </button>
        </div>
      </div>

      {view === 'cart' && (
        <>
          {items.length === 0 ? (
            <p className="text-gray-500 text-center py-8">Your cart is empty.</p>
          ) : (
            <div className="space-y-4">
              {items.map(item => (
                <div
                  key={item.id}
                  className={`flex justify-between items-center border-b pb-4 transition-all duration-300 ${removingIds[item.id] ? 'opacity-0 translate-x-2' : ''}`}
                >
                  <div>
                    <h3 className="font-semibold text-lg">{item.recipe.title}</h3>
                    {(item.recipe.source_book || item.recipe.source_page) && (
                      <p className="text-sm text-gray-500 italic">
                        {item.recipe.source_book && <span>{item.recipe.source_book}</span>}
                        {item.recipe.source_book && item.recipe.source_page && <span>, </span>}
                        {item.recipe.source_page && <span>Page {item.recipe.source_page}</span>}
                      </p>
                    )}
                    {item.recipe.source_url && (
                        <a href={item.recipe.source_url} target="_blank" rel="noreferrer" className="text-xs text-blue-500 hover:underline">
                          View Source
                        </a>
                    )}
                    <p className="text-sm text-gray-500 mt-1">{item.recipe.ingredients.length} ingredients</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="flex items-center gap-1">
                      <label className="text-xs text-gray-500">Scale</label>
                      <input
                        type="text"
                        inputMode="decimal"
                        value={scaleInputs[item.id] ?? String(item.scale ?? 1)}
                        onChange={(e) => handleScaleChange(item.id, e.target.value)}
                        onBlur={() => commitScale(item.id)}
                        onKeyDown={(e) => { if (e.key === 'Enter') commitScale(item.id); }}
                        className={`w-20 border rounded px-2 py-1 text-sm ${scaleErrors[item.id] ? 'border-red-400' : ''}`}
                        placeholder="e.g. 2.5"
                        title="Scale this recipe's amounts (0.1–10.0)"
                      />
                      {scaleErrors[item.id] && (
                        <span className="text-xs text-red-500">{scaleErrors[item.id]}</span>
                      )}
                      <span className="text-xs text-gray-500">×</span>
                    </div>
                    <button
                      onClick={() => markCooked(item.id, item.recipe_id)}
                      className="text-green-600 hover:text-green-800 px-3 py-1 border border-green-200 rounded hover:bg-green-50"
                      title="Mark as cooked this week"
                    >
                      Cooked
                    </button>
                    <button 
                      onClick={() => removeFromCart(item.id)}
                      className="text-red-500 hover:text-red-700 px-3 py-1 border border-red-200 rounded hover:bg-red-50"
                    >
                      Remove
                    </button>
                  </div>
                </div>
              ))}
              <div className="pt-4 flex justify-end">
                <button 
                  onClick={clearCart}
                  className="text-red-600 hover:underline text-sm"
                >
                  Clear all items
                </button>
              </div>
            </div>
          )}
        </>
      )}

      {view === 'list' && (
        <div className="bg-gray-50 p-6 rounded-lg border">
          <div className="flex justify-between items-center mb-4">
            <h3 className="font-bold text-lg">Ready for Apple Reminders</h3>
            <button 
              onClick={copyToClipboard}
              className="bg-gray-800 text-white px-4 py-2 rounded hover:bg-gray-900 flex items-center gap-2"
            >
              <span>Copy All</span>
              <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
                <path d="M8 3a1 1 0 011-1h2a1 1 0 110 2H9a1 1 0 01-1-1z" />
                <path d="M6 3a2 2 0 00-2 2v11a2 2 0 002 2h8a2 2 0 002-2V5a2 2 0 00-2-2 3 3 0 01-3 3H9a3 3 0 01-3-3z" />
              </svg>
            </button>
          </div>
          <ul className="list-disc list-inside space-y-1 font-mono text-sm bg-white p-4 border rounded max-h-96 overflow-y-auto">
            {shoppingList.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
