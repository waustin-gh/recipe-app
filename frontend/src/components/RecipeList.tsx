import { useState, useEffect } from 'react';
import { Recipe, RecipeUpdatePayload } from '../types';
import { RecipeCard } from './RecipeCard';

interface RecipeListProps {
  onAddToCart: (recipeId: number) => void;
}

export function RecipeList({ onAddToCart }: RecipeListProps) {
  const [recipes, setRecipes] = useState<Recipe[]>([]);
  const [loading, setLoading] = useState(true);
  
  // Filters
  const [minRating, setMinRating] = useState<number | ''>('');
  const [omniQuery, setOmniQuery] = useState('');
  const [ingredientQuery, setIngredientQuery] = useState('');
  const [sortBy, setSortBy] = useState<string>('title');
  const [selectedTags, setSelectedTags] = useState<string[]>([]); // Included tags
  const [excludedTags, setExcludedTags] = useState<string[]>([]); // Excluded tags
  const [availableTags, setAvailableTags] = useState<{id: number, name: string}[]>([]);
  const [unratedFilter, setUnratedFilter] = useState<'include' | 'exclude' | 'none'>('none');
  const [photoFilter, setPhotoFilter] = useState<'include' | 'exclude' | 'none'>('none');
  const [urlFilter, setUrlFilter] = useState<'include' | 'exclude' | 'none'>('none');
  const [bookFilter, setBookFilter] = useState<'include' | 'exclude' | 'none'>('none');
  const [cookWindow, setCookWindow] = useState<'all' | '7d' | '30d' | '90d' | '180d' | '365d'>('all');
  const [cookedCounts, setCookedCounts] = useState<Record<number, number>>({});
  const NO_INGREDIENTS_TAG = 'No ingredients';

  const fetchTags = () => {
    fetch('http://localhost:8000/tags')
      .then(res => res.json())
      .then(data => {
        const exists = data.some((t: { name: string }) => t.name === NO_INGREDIENTS_TAG);
        const next = exists ? data : [...data, { id: -1, name: NO_INGREDIENTS_TAG }];
        setAvailableTags(next);
      })
      .catch(err => console.error("Failed to fetch tags", err));
  };

  useEffect(() => {
    fetchTags();
  }, []);

  const fetchRecipes = () => {
    setLoading(true);
    const params = new URLSearchParams();
    const selectedNoIngredients = selectedTags.includes(NO_INGREDIENTS_TAG);
    const excludedNoIngredients = excludedTags.includes(NO_INGREDIENTS_TAG);
    const selectedRealTags = selectedTags.filter(t => t !== NO_INGREDIENTS_TAG);
    const excludedRealTags = excludedTags.filter(t => t !== NO_INGREDIENTS_TAG);
    if (minRating) params.append('min_rating', minRating.toString());
    if (omniQuery) params.append('q', omniQuery);
    if (ingredientQuery) params.append('ingredient', ingredientQuery);
    if (sortBy) params.append('sort_by', sortBy);
    selectedRealTags.forEach(tag => params.append('tags', tag));
    excludedRealTags.forEach(tag => params.append('excluded_tags', tag));
    if (unratedFilter !== 'none') params.append('unrated', unratedFilter);
    if (photoFilter !== 'none') params.append('has_photo', photoFilter);
    if (urlFilter !== 'none') params.append('has_url', urlFilter);
    if (bookFilter !== 'none') params.append('has_book', bookFilter);

    fetch(`http://localhost:8000/recipes?${params.toString()}`)
      .then(res => res.json())
      .then((data: Recipe[]) => {
        let filtered = data;
        if (selectedNoIngredients) {
          filtered = data.filter(r => (r.ingredients || []).length === 0);
        } else if (excludedNoIngredients) {
          filtered = data.filter(r => (r.ingredients || []).length > 0);
        }
        setRecipes(filtered);
        setLoading(false);
      })
      .catch(err => {
        console.error("Failed to fetch recipes", err);
        setLoading(false);
      });
  };

  const fetchCookedCounts = () => {
    fetch(`http://localhost:8000/cooked/counts?window=${cookWindow}`)
      .then(res => res.json())
      .then((data: { counts: Array<{ recipe_id: number, count: number }> }) => {
        const map: Record<number, number> = {};
        data.counts.forEach(c => { map[c.recipe_id] = c.count; });
        setCookedCounts(map);
      })
      .catch(err => console.error("Failed to fetch cooked counts", err));
  };

  const handleImageUpload = (recipeId: number, file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    
    fetch(`http://localhost:8000/upload-image/${recipeId}`, {
      method: 'POST',
      body: formData
    })
    .then(res => {
      if (!res.ok) throw new Error("Upload failed");
      return res.json() as Promise<{ image_url: string }>;
    })
    .then(({ image_url }) => {
      const y = window.scrollY;
      setRecipes(prev => prev.map(r => r.id === recipeId ? { ...r, image_url } : r));
      window.scrollTo(0, y);
    })
    .catch(err => {
      alert("Failed to upload image: " + err.message);
    });
  };

  const handleDownloadImageUrl = (recipeId: number, url: string) => {
    fetch(`http://localhost:8000/download-image/${recipeId}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url })
    })
    .then(res => {
      if (!res.ok) throw new Error("Download failed");
      return res.json() as Promise<{ image_url: string }>;
    })
    .then(({ image_url }) => {
      const y = window.scrollY;
      setRecipes(prev => prev.map(r => r.id === recipeId ? { ...r, image_url } : r));
      window.scrollTo(0, y);
    })
    .catch(err => {
      alert("Failed to download image: " + err.message);
    });
  };

  const handleAddTag = (recipeId: number, tagName: string) => {
    fetch(`http://localhost:8000/recipes/${recipeId}/tags`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: tagName })
    })
    .then(res => {
      if (!res.ok) throw new Error('Add tag failed');
      return res.json() as Promise<{ message: string, tag: { id: number, name: string } }>;
    })
    .then(({ tag }) => {
      const y = window.scrollY;
      setRecipes(prev => prev.map(r => r.id === recipeId ? { ...r, tags: [...r.tags, tag] } : r));
      const exists = availableTags.some(t => t.id === tag.id || t.name === tag.name);
      if (!exists) {
        setAvailableTags(prev => [...prev, tag]);
      }
      window.scrollTo(0, y);
    })
    .catch(err => {
      alert('Failed to add tag: ' + err.message);
    });
  };

  const handleRemoveTag = (recipeId: number, tagName: string) => {
    fetch(`http://localhost:8000/recipes/${recipeId}/tags/${tagName}`, {
      method: 'DELETE'
    })
    .then(res => {
      if (!res.ok) throw new Error('Remove tag failed');
      return res.json();
    })
    .then(() => {
      const y = window.scrollY;
      setRecipes(prev => prev.map(r => r.id === recipeId ? { ...r, tags: r.tags.filter(t => t.name !== tagName) } : r));
      window.scrollTo(0, y);
      fetchTags();
    })
    .catch(err => {
      alert('Failed to remove tag: ' + err.message);
    });
  };

  const handleUpdateRecipe = (recipeId: number, payload: RecipeUpdatePayload) => {
    fetch(`http://localhost:8000/recipes/${recipeId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    .then(res => {
      if (!res.ok) throw new Error('Update failed');
      return res.json();
    })
    .then((updated: Recipe) => {
      const y = window.scrollY;
      setRecipes(prev => prev.map(r => r.id === recipeId ? updated : r));
      window.scrollTo(0, y);
    })
    .catch(err => {
      alert('Failed to update recipe: ' + err.message);
    });
  };

  const handleDeleteRecipe = (recipeId: number) => {
    if (!confirm('Delete this recipe?')) return;
    const y = window.scrollY;
    fetch(`http://localhost:8000/recipes/${recipeId}`, {
      method: 'DELETE'
    })
    .then(res => {
      if (!res.ok) throw new Error('Delete failed');
      return res.json();
    })
    .then(() => {
      setRecipes(prev => prev.filter(r => r.id !== recipeId));
      window.scrollTo(0, y);
    })
    .catch(err => {
      alert('Failed to delete recipe: ' + err.message);
    });
  };

  useEffect(() => {
    fetchRecipes();
  }, [minRating, sortBy, selectedTags, excludedTags, unratedFilter, photoFilter, urlFilter, bookFilter]); // Debounce ingredient search in real app, here we might want a button or debounce

  // Debounce omni search
  useEffect(() => {
    const timer = setTimeout(() => {
      fetchRecipes();
    }, 500);
    return () => clearTimeout(timer);
  }, [omniQuery, ingredientQuery]);

  useEffect(() => {
    fetchCookedCounts();
  }, [cookWindow]);

  useEffect(() => {
    // refresh counts when recipe list changes (e.g., filters)
    fetchCookedCounts();
  }, [recipes.length]);

  return (
    <div>
      {/* Filters Bar */}
      <div className="bg-white p-4 rounded-lg shadow mb-6 flex flex-wrap gap-4 items-end">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Search</label>
          <input
            type="text"
            placeholder="Search titles, tags, and ingredients"
            value={omniQuery}
            onChange={(e) => setOmniQuery(e.target.value)}
            className="border rounded px-3 py-2 w-full md:w-64"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Ingredient</label>
          <input
            type="text"
            placeholder="Ingredient name"
            value={ingredientQuery}
            onChange={(e) => setIngredientQuery(e.target.value)}
            className="border rounded px-3 py-2 w-full md:w-64"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Min Rating</label>
          <select 
            value={minRating} 
            onChange={(e) => setMinRating(e.target.value ? Number(e.target.value) : '')}
            className="border rounded px-3 py-2 w-32"
          >
            <option value="">Any</option>
            <option value="8">9+ Stars</option>
            <option value="8">8+ Stars</option>
            <option value="7">7+ Stars</option>
            <option value="6">6+ Stars</option>
            <option value="5">5+ Stars</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Sort By</label>
          <select 
            value={sortBy} 
            onChange={(e) => setSortBy(e.target.value)}
            className="border rounded px-3 py-2 w-48"
          >
            <option value="title">Title (A-Z)</option>
            <option value="rating_desc">Highest Rated</option>
            <option value="rating_asc">Lowest Rated</option>
            <option value="cooked_desc">Most Cooked (Timeframe)</option>
            <option value="cooked_asc">Least Cooked (Timeframe)</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Cooked Timeframe</label>
          <select
            value={cookWindow}
            onChange={(e) => setCookWindow(e.target.value as typeof cookWindow)}
            className="border rounded px-3 py-2 w-48"
            title="Change the timeframe for times-cooked counts"
          >
            <option value="all">All Time</option>
            <option value="7d">Last Week</option>
            <option value="30d">Last Month</option>
            <option value="90d">Last 3 Months</option>
            <option value="180d">Last 6 Months</option>
            <option value="365d">Last Year</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Filter Tags (Click to Toggle: Include/Exclude)</label>
          <div className="flex flex-wrap gap-2">
            {availableTags.map(tag => {
              const isSelected = selectedTags.includes(tag.name);
              const isExcluded = excludedTags.includes(tag.name);
              
              return (
                <button
                  key={tag.id}
                  onClick={() => {
                    if (isSelected) {
                      // Move to Excluded
                      setSelectedTags(selectedTags.filter(t => t !== tag.name));
                      setExcludedTags([...excludedTags, tag.name]);
                    } else if (isExcluded) {
                      // Move to None
                      setExcludedTags(excludedTags.filter(t => t !== tag.name));
                    } else {
                      // Move to Included
                      setSelectedTags([...selectedTags, tag.name]);
                    }
                  }}
                  className={`px-3 py-1 rounded-full text-xs border transition-colors ${
                    isSelected 
                      ? 'bg-blue-600 text-white border-blue-600 hover:bg-blue-700' 
                      : isExcluded
                        ? 'bg-red-100 text-red-800 border-red-200 hover:bg-red-200 line-through'
                        : 'bg-white text-gray-700 border-gray-300 hover:bg-gray-50'
                  }`}
                  title={isSelected ? "Included" : isExcluded ? "Excluded" : "Click to Include"}
                >
                  {tag.name}
                </button>
              );
            })}
            {availableTags.length === 0 && <span className="text-sm text-gray-400 py-2">No tags yet</span>}
            <button
              onClick={() => {
                setUnratedFilter(prev => prev === 'none' ? 'include' : prev === 'include' ? 'exclude' : 'none');
              }}
              className={`px-3 py-1 rounded-full text-xs border transition-colors ${
                unratedFilter === 'include'
                  ? 'bg-blue-600 text-white border-blue-600 hover:bg-blue-700'
                  : unratedFilter === 'exclude'
                    ? 'bg-red-100 text-red-800 border-red-200 hover:bg-red-200 line-through'
                    : 'bg-gray-100 text-gray-700 border-gray-300 hover:bg-gray-200'
              }`}
              title={
                unratedFilter === 'include' ? 'Included' :
                unratedFilter === 'exclude' ? 'Excluded' :
                'Click to Include'
              }
            >
              Not Rated
            </button>
            <button
              onClick={() => {
                setPhotoFilter(prev => prev === 'none' ? 'include' : prev === 'include' ? 'exclude' : 'none');
              }}
              className={`px-3 py-1 rounded-full text-xs border transition-colors ${
                photoFilter === 'include'
                  ? 'bg-blue-600 text-white border-blue-600 hover:bg-blue-700'
                  : photoFilter === 'exclude'
                    ? 'bg-red-100 text-red-800 border-red-200 hover:bg-red-200 line-through'
                    : 'bg-gray-100 text-gray-700 border-gray-300 hover:bg-gray-200'
              }`}
              title={
                photoFilter === 'include' ? 'Included' :
                photoFilter === 'exclude' ? 'Excluded' :
                'Click to Include'
              }
            >
              Photo
            </button>
            <button
              onClick={() => {
                setUrlFilter(prev => prev === 'none' ? 'include' : prev === 'include' ? 'exclude' : 'none');
              }}
              className={`px-3 py-1 rounded-full text-xs border transition-colors ${
                urlFilter === 'include'
                  ? 'bg-blue-600 text-white border-blue-600 hover:bg-blue-700'
                  : urlFilter === 'exclude'
                    ? 'bg-red-100 text-red-800 border-red-200 hover:bg-red-200 line-through'
                    : 'bg-gray-100 text-gray-700 border-gray-300 hover:bg-gray-200'
              }`}
              title={
                urlFilter === 'include' ? 'Included' :
                urlFilter === 'exclude' ? 'Excluded' :
                'Click to Include'
              }
            >
              URL
            </button>
            <button
              onClick={() => {
                setBookFilter(prev => prev === 'none' ? 'include' : prev === 'include' ? 'exclude' : 'none');
              }}
              className={`px-3 py-1 rounded-full text-xs border transition-colors ${
                bookFilter === 'include'
                  ? 'bg-blue-600 text-white border-blue-600 hover:bg-blue-700'
                  : bookFilter === 'exclude'
                    ? 'bg-red-100 text-red-800 border-red-200 hover:bg-red-200 line-through'
                    : 'bg-gray-100 text-gray-700 border-gray-300 hover:bg-gray-200'
              }`}
              title={
                bookFilter === 'include' ? 'Included' :
                bookFilter === 'exclude' ? 'Excluded' :
                'Click to Include'
              }
            >
              Book
            </button>
          </div>
        </div>
      </div>

      {/* Grid */}
      {loading ? (
        <div className="text-center py-12">
          <p className="text-gray-500 text-lg">Loading recipes...</p>
        </div>
      ) : recipes.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-lg border-2 border-dashed">
          <p className="text-gray-500 text-lg">No recipes found matching your criteria.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
          {(() => {
            const displayed = sortBy?.startsWith('cooked_')
              ? [...recipes].sort((a, b) => {
                  const ca = cookedCounts[a.id] || 0;
                  const cb = cookedCounts[b.id] || 0;
                  if (sortBy === 'cooked_desc') {
                    const diff = cb - ca;
                    return diff !== 0 ? diff : a.title.localeCompare(b.title);
                  } else {
                    const diff = ca - cb;
                    return diff !== 0 ? diff : a.title.localeCompare(b.title);
                  }
                })
              : recipes;
            return displayed.map(recipe => (
              <RecipeCard 
                key={recipe.id} 
                recipe={recipe} 
                onAddToCart={onAddToCart} 
                onImageUpload={handleImageUpload}
                onDownloadImageUrl={handleDownloadImageUrl}
                onAddTag={handleAddTag}
                onRemoveTag={handleRemoveTag}
                onUpdateRecipe={handleUpdateRecipe}
                onDeleteRecipe={handleDeleteRecipe}
                cookedCount={cookedCounts[recipe.id] || 0}
                cookedLabel={
                  cookWindow === 'all' ? 'all time' :
                  cookWindow === '7d' ? 'last week' :
                  cookWindow === '30d' ? 'last month' :
                  cookWindow === '90d' ? 'last 3 months' :
                  cookWindow === '180d' ? 'last 6 months' :
                  'last year'
                }
              />
            ));
          })()}
        </div>
      )}
    </div>
  );
}
