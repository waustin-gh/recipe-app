import { useState, useEffect } from 'react';
import { RecipeList } from './components/RecipeList';
import { Cart } from './components/Cart';
import { AddRecipe } from './components/AddRecipe';
import { Larder } from './components/Larder';
import { Synonyms } from './components/Synonyms';
import { Cooked } from './components/Cooked';
import { Duplicates } from './components/Duplicates';

function App() {
  const [activeTab, setActiveTab] = useState<'browse' | 'cart' | 'add' | 'larder' | 'synonyms' | 'cooked' | 'duplicates'>('browse');
  const [cartCount, setCartCount] = useState(0);

  const fetchCartCount = () => {
    fetch('http://localhost:8000/cart')
      .then(res => res.json())
      .then(data => setCartCount(data.length))
      .catch(err => console.error("Failed to fetch cart count", err));
  };

  useEffect(() => {
    fetchCartCount();
  }, []);

  const handleAddToCart = (recipeId: number) => {
    fetch('http://localhost:8000/cart', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ recipe_id: recipeId })
    })
    .then(res => {
      if (res.ok) {
        fetchCartCount();
        // Optional: show toast
      }
    });
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navigation */}
      <nav className="bg-white shadow sticky top-0 z-10">
        <div className="container mx-auto px-4">
          <div className="flex justify-between items-center h-16">
            <h1 className="text-2xl font-bold text-gray-800">Recipe Manager</h1>
            <div className="flex space-x-4">
              <button
                onClick={() => setActiveTab('browse')}
                className={`px-3 py-2 rounded-md text-sm font-medium ${
                  activeTab === 'browse' ? 'bg-gray-900 text-white' : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                Browse
              </button>
              <button
                onClick={() => setActiveTab('add')}
                className={`px-3 py-2 rounded-md text-sm font-medium ${
                  activeTab === 'add' ? 'bg-gray-900 text-white' : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                Add Recipe
              </button>
              <button
                onClick={() => setActiveTab('cart')}
                className={`px-3 py-2 rounded-md text-sm font-medium relative ${
                  activeTab === 'cart' ? 'bg-gray-900 text-white' : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                Cart
                {cartCount > 0 && (
                  <span className="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full h-5 w-5 flex items-center justify-center">
                    {cartCount}
                  </span>
                )}
              </button>
              <button
                onClick={() => setActiveTab('larder')}
                className={`px-3 py-2 rounded-md text-sm font-medium ${
                  activeTab === 'larder' ? 'bg-gray-900 text-white' : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                Larder
              </button>
              <button
                onClick={() => setActiveTab('synonyms')}
                className={`px-3 py-2 rounded-md text-sm font-medium ${
                  activeTab === 'synonyms' ? 'bg-gray-900 text-white' : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                Synonyms
              </button>
              <button
                onClick={() => setActiveTab('cooked')}
                className={`px-3 py-2 rounded-md text-sm font-medium ${
                  activeTab === 'cooked' ? 'bg-gray-900 text-white' : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                Cooked
              </button>
              <button
                onClick={() => setActiveTab('duplicates')}
                className={`px-3 py-2 rounded-md text-sm font-medium ${
                  activeTab === 'duplicates' ? 'bg-gray-900 text-white' : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                Duplicates
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        {activeTab === 'browse' && (
          <RecipeList onAddToCart={handleAddToCart} />
        )}
        {activeTab === 'cart' && (
          <Cart onUpdate={fetchCartCount} />
        )}
        {activeTab === 'add' && (
          <AddRecipe onAdded={() => setActiveTab('browse')} />
        )}
        {activeTab === 'larder' && (
          <Larder onAddToCart={(id) => {
            fetch('http://localhost:8000/cart', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ recipe_id: id })
            }).then(res => {
              if (res.ok) {
                fetchCartCount();
              }
            });
          }} />
        )}
        {activeTab === 'synonyms' && (
          <Synonyms />
        )}
        {activeTab === 'cooked' && (
          <Cooked />
        )}
        {activeTab === 'duplicates' && (
          <Duplicates />
        )}
      </main>
    </div>
  );
}

export default App;
