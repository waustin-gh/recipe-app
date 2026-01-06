import { useState, useRef } from 'react';
import { Recipe, RecipeUpdatePayload } from '../types';

interface RecipeCardProps {
  recipe: Recipe;
  onAddToCart: (recipeId: number) => void;
  onImageUpload?: (recipeId: number, file: File) => void;
  onDownloadImageUrl?: (recipeId: number, url: string) => void;
  onAddTag?: (recipeId: number, tagName: string) => void;
  onRemoveTag?: (recipeId: number, tagName: string) => void;
  onUpdateRecipe?: (recipeId: number, payload: RecipeUpdatePayload) => void;
  onDeleteRecipe?: (recipeId: number) => void;
  cookedCount?: number;
  cookedLabel?: string;
  variant?: 'default' | 'larder';
  missingCount?: number;
  missing?: string[];
}

export function RecipeCard({ recipe, onAddToCart, onImageUpload, onDownloadImageUrl, onAddTag, onRemoveTag, onUpdateRecipe, onDeleteRecipe, cookedCount, cookedLabel, variant = 'default', missingCount, missing }: RecipeCardProps) {
  const [newTag, setNewTag] = useState('');
  const [showTagInput, setShowTagInput] = useState(false);
  const [tagSuggestions, setTagSuggestions] = useState<string[]>([]);
  const [isEditing, setIsEditing] = useState(false);
  const [editTitle, setEditTitle] = useState(recipe.title);
  const [editRating, setEditRating] = useState<string>(recipe.rating != null ? String(recipe.rating) : '');
  const [editSourceUrl, setEditSourceUrl] = useState(recipe.source_url || '');
  const [editSourceBook, setEditSourceBook] = useState(recipe.source_book || '');
  const [editSourcePage, setEditSourcePage] = useState(recipe.source_page || '');
  const [editNotes, setEditNotes] = useState(recipe.notes || '');
  const [editIngredientsText, setEditIngredientsText] = useState(
    recipe.ingredients.map(i => i.name).join('\n')
  );
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [bookSuggestions, setBookSuggestions] = useState<string[]>([]);
  const [showMissing, setShowMissing] = useState(false);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0] && onImageUpload) {
      onImageUpload(recipe.id, e.target.files[0]);
    }
  };
  const openFilePicker = () => {
    fileInputRef.current?.click();
  };

  const handleAddTagSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (newTag.trim() && onAddTag) {
      onAddTag(recipe.id, newTag.trim());
      setNewTag('');
      setShowTagInput(false);
      setTagSuggestions([]);
    }
  };
  const fetchTagSuggestions = (query: string) => {
    fetch('http://localhost:8000/tags')
      .then(res => res.json())
      .then((tags: {id: number, name: string}[]) => {
        const q = query.trim().toLowerCase();
        const filtered = q ? tags.map(t => t.name).filter(name => name.toLowerCase().startsWith(q)) : tags.map(t => t.name);
        setTagSuggestions(filtered.slice(0, 8));
      });
  };
  const fetchBookSuggestions = (query: string) => {
    fetch('http://localhost:8000/books')
      .then(res => res.json())
      .then((data: { books: string[] }) => {
        const q = query.trim().toLowerCase();
        const filtered = q ? data.books.filter(name => name.toLowerCase().startsWith(q)) : data.books;
        setBookSuggestions(filtered.slice(0, 8));
      });
  };
  
  const handleSave = () => {
    if (!onUpdateRecipe) {
      setIsEditing(false);
      return;
    }
    const ingredients = editIngredientsText
      .split('\n')
      .map(s => s.trim())
      .filter(Boolean);
    const ratingVal = editRating.trim() === '' ? undefined : Math.max(0, Math.min(10, parseInt(editRating.trim(), 10)));
    const payload: RecipeUpdatePayload = {
      title: editTitle.trim(),
      rating: ratingVal,
      notes: editNotes.trim() || undefined,
      source_url: editSourceUrl.trim() || undefined,
      source_book: editSourceBook.trim() || undefined,
      source_page: editSourcePage.trim() || undefined,
      ingredients
    };
    onUpdateRecipe(recipe.id, payload);
    setIsEditing(false);
  };
  
  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };
  
  const handleDragLeave = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };
  
  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    const files = e.dataTransfer.files;
    if (files && files.length > 0 && onImageUpload) {
      onImageUpload(recipe.id, files[0]);
      return;
    }
    const uriList = e.dataTransfer.getData('text/uri-list') || e.dataTransfer.getData('text/plain');
    if (uriList && onDownloadImageUrl) {
      const first = uriList.split('\n')[0].trim();
      if (first.startsWith('http')) {
        onDownloadImageUrl(recipe.id, first);
        return;
      }
    }
    const html = e.dataTransfer.getData('text/html');
    if (html && onDownloadImageUrl) {
      const m = html.match(/src=["']([^"']+)["']/i);
      if (m && m[1].startsWith('http')) {
        onDownloadImageUrl(recipe.id, m[1]);
        return;
      }
    }
  };

  return (
    <div className="border border-gray-200 rounded-lg shadow-sm hover:shadow-md transition-shadow p-4 bg-white flex flex-col justify-between">
      <div>
        <div className={`flex ${variant === 'larder' ? 'items-center' : 'justify-between items-start'} mb-2`}>
          <h3 className={`${variant === 'larder' ? 'text-lg' : 'text-xl'} font-bold text-gray-800 flex-1 pr-2`}>
            {recipe.source_url ? (
              <a href={recipe.source_url} target="_blank" rel="noopener noreferrer" className="hover:text-blue-600 hover:underline">
                {recipe.title}
              </a>
            ) : (
              recipe.title
            )}
          </h3>
          <div className="flex items-center gap-2">
            {recipe.rating !== undefined && recipe.rating !== null && (
              <span className="bg-yellow-100 text-yellow-800 text-sm font-semibold px-2.5 py-0.5 rounded">
                {recipe.rating}/10
              </span>
            )}
            {typeof cookedCount === 'number' && (
              <span className="bg-green-100 text-green-800 text-xs px-2 py-0.5 rounded" title={cookedLabel ? `Cooked ${cookedCount} ${cookedLabel}` : `Cooked ${cookedCount}`}>
                Cooked: {cookedCount}
              </span>
            )}
            {variant === 'larder' && typeof missingCount === 'number' && (
              <button
                onClick={() => setShowMissing(v => !v)}
                className="text-xs px-2 py-1 rounded border bg-white hover:bg-gray-50"
                title="Show missing ingredients"
              >
                Missing: {missingCount}{showMissing ? ' ▲' : ' ▼'}
              </button>
            )}
            {variant === 'larder' && (
              <button
                onClick={() => onAddToCart(recipe.id)}
                className="text-xs px-2 py-1 rounded bg-blue-600 text-white hover:bg-blue-700"
                title="Add to cart"
              >
                Add
              </button>
            )}
          </div>
        </div>
        
        {!isEditing && variant !== 'larder' && (
          <div className="flex justify-end mb-2 items-center gap-2">
            <button
              onClick={() => setIsEditing(true)}
              className="text-xs px-2 py-1 border rounded text-gray-700 hover:bg-gray-100"
            >
              Edit
            </button>
            {onDeleteRecipe && (
              <button
                onClick={() => onDeleteRecipe(recipe.id)}
                className="text-xs p-1 border rounded text-red-600 hover:bg-red-50"
                title="Delete"
              >
                <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
                  <path d="M6 7a1 1 0 012 0v7a1 1 0 11-2 0V7zm4 0a1 1 0 012 0v7a1 1 0 11-2 0V7zm3-5h-2.5l-.71-.71A1 1 0 009 1H7a1 1 0 00-.71.29L5.59 2H3a1 1 0 000 2h14a1 1 0 100-2h-2zM5 6h10l-1 11a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6z" />
                </svg>
              </button>
            )}
          </div>
        )}

        {!isEditing && variant !== 'larder' && (recipe.source_book || recipe.source_page) && (
          <div className="text-sm text-gray-500 mb-2 italic">
            {recipe.source_book && <span>{recipe.source_book}</span>}
            {recipe.source_book && recipe.source_page && <span>, </span>}
            {recipe.source_page && <span>Page {recipe.source_page}</span>}
          </div>
        )}
        
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={`w-full ${variant === 'larder' ? 'h-24' : 'h-48'} rounded-md mb-4 relative overflow-hidden ${
            isDragging ? 'ring-2 ring-blue-400 border-blue-300' : ''
          }`}
        >
          {recipe.image_url ? (
            <>
              <img 
                src={`http://localhost:8000${recipe.image_url}`} 
                alt={recipe.title} 
                className="w-full h-full object-cover"
              />
              {isEditing && variant !== 'larder' && (
                <div className="absolute top-2 right-2 flex gap-2">
                  {onUpdateRecipe && (
                    <button
                      onClick={() => onUpdateRecipe(recipe.id, { delete_image: true })}
                      className="text-xs bg-white/80 px-2 py-1 rounded shadow hover:bg-white text-red-600 border"
                      title="Delete Image"
                    >
                      Delete Image
                    </button>
                  )}
                  {onImageUpload && (
                    <>
                      <button
                        onClick={openFilePicker}
                        className="text-xs bg-white/80 px-2 py-1 rounded shadow hover:bg-white border"
                      >
                        Change Photo
                      </button>
                      <input
                        ref={fileInputRef}
                        type="file"
                        className="hidden"
                        accept="image/*"
                        onChange={handleFileChange}
                      />
                    </>
                  )}
                </div>
              )}
            </>
          ) : (
            <div className="w-full h-full bg-gray-100 flex items-center justify-center text-gray-400">
              {!isEditing || variant === 'larder' ? (
                <span>No Image</span>
              ) : (
                <div className="flex flex-col items-center gap-2">
                  <span className="text-sm">Drop image or choose a file</span>
                  {onImageUpload && (
                    <>
                      <button
                        onClick={openFilePicker}
                        className="text-xs px-3 py-1 border rounded bg-white hover:bg-gray-50 text-gray-700"
                      >
                        Choose Photo
                      </button>
                      <input
                        ref={fileInputRef}
                        type="file"
                        className="hidden"
                        accept="image/*"
                        onChange={handleFileChange}
                      />
                    </>
                  )}
                </div>
              )}
            </div>
          )}
          {isDragging && (
            <div className="absolute inset-0 bg-black/30 flex items-center justify-center">
              <span className="text-white text-sm">Drop image file or web image URL</span>
            </div>
          )}
        </div>

        {!isEditing && variant !== 'larder' && (
        <div className="mb-4">
          {recipe.notes && (
            <div className="text-gray-600 text-sm mb-2">
              {recipe.notes}
            </div>
          )}
          <div className="flex flex-wrap gap-1 mb-2">
            {recipe.tags && recipe.tags.map(tag => (
              <span key={tag.id} className="bg-blue-100 text-blue-800 text-xs px-2 py-1 rounded-full flex items-center gap-1">
                {tag.name}
                {onRemoveTag && (
                  <button 
                    onClick={() => onRemoveTag(recipe.id, tag.name)}
                    className="hover:text-blue-900 focus:outline-none"
                  >
                    ×
                  </button>
                )}
              </span>
            ))}
            {onAddTag && !showTagInput && (
              <button 
                onClick={() => setShowTagInput(true)}
                className="text-xs text-gray-500 hover:text-blue-600 border border-dashed border-gray-300 rounded-full px-2 py-1"
              >
                + Tag
              </button>
            )}
          </div>
          
          {showTagInput && (
            <form onSubmit={handleAddTagSubmit} className="flex gap-1">
              <input
                type="text"
                value={newTag}
                onChange={(e) => { setNewTag(e.target.value); fetchTagSuggestions(e.target.value); }}
                placeholder="Tag name"
                className="text-xs border rounded px-2 py-1 flex-1"
                autoFocus
              />
              <button type="submit" className="text-xs bg-blue-600 text-white px-2 py-1 rounded">Add</button>
              <button 
                type="button" 
                onClick={() => setShowTagInput(false)}
                className="text-xs text-gray-500 px-1"
              >
                ✕
              </button>
            </form>
          )}
          {showTagInput && tagSuggestions.length > 0 && (
            <div className="flex flex-wrap gap-1 mt-1">
              {tagSuggestions.map(name => (
                <button
                  key={name}
                  onClick={() => { setNewTag(name); }}
                  className="text-xs px-2 py-1 rounded-full border hover:bg-gray-50"
                  title="Use existing tag"
                >
                  {name}
                </button>
              ))}
            </div>
          )}
        </div>
        )}

        {!isEditing ? (
          <div className="text-gray-600 text-sm mb-4">
            {variant !== 'larder' ? (
              <>
                <p className="font-semibold mb-1">Ingredients:</p>
                <ul className="list-disc list-inside">
                  {recipe.ingredients.slice(0, 4).map((ing, idx) => (
                    <li key={idx} className="truncate">{ing.name}</li>
                  ))}
                  {recipe.ingredients.length > 4 && (
                    <li className="text-gray-400 italic">+{recipe.ingredients.length - 4} more</li>
                  )}
                </ul>
              </>
            ) : (
              showMissing && missing && missing.length > 0 && (
                <div>
                  <p className="font-semibold mb-1">Missing ingredients:</p>
                  <ul className="list-disc list-inside">
                    {missing.map((m, idx) => (
                      <li key={idx} className="truncate">{m}</li>
                    ))}
                  </ul>
                </div>
              )
            )}
          </div>
        ) : (
          <div className="space-y-3 mb-4">
            <div>
              <label className="block text-sm text-gray-700 mb-1">Title</label>
              <input
                value={editTitle}
                onChange={(e) => setEditTitle(e.target.value)}
                className="border rounded px-3 py-2 w-full"
              />
            </div>
            <div>
              <label className="block text-sm text-gray-700 mb-1">Rating (0–10)</label>
              <input
                type="number"
                min={0}
                max={10}
                step={1}
                value={editRating}
                onChange={(e) => setEditRating(e.target.value)}
                className="border rounded px-3 py-2 w-24"
                placeholder="e.g. 8"
              />
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div>
                <label className="block text-sm text-gray-700 mb-1">Source URL</label>
                <input
                  value={editSourceUrl}
                  onChange={(e) => setEditSourceUrl(e.target.value)}
                  className="border rounded px-3 py-2 w-full"
                  placeholder="https://..."
                />
              </div>
              <div>
                <label className="block text-sm text-gray-700 mb-1">Book</label>
                <input
                  value={editSourceBook}
                  onChange={(e) => { setEditSourceBook(e.target.value); fetchBookSuggestions(e.target.value); }}
                  className="border rounded px-3 py-2 w-full"
                  placeholder="Book name"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-700 mb-1">Page</label>
                <input
                  value={editSourcePage}
                  onChange={(e) => setEditSourcePage(e.target.value)}
                  className="border rounded px-3 py-2 w-full"
                  placeholder="e.g. 45"
                />
              </div>
            </div>
            {bookSuggestions.length > 0 && (
              <div className="mt-1">
                <div className="flex flex-wrap gap-1">
                  {bookSuggestions.map(name => (
                    <button
                      key={name}
                      onClick={() => setEditSourceBook(name)}
                      className="text-xs px-2 py-1 rounded-full border hover:bg-gray-50"
                      title="Use existing book"
                    >
                      {name}
                    </button>
                  ))}
                </div>
              </div>
            )}
            <div>
              <label className="block text-sm text-gray-700 mb-1">Notes</label>
              <textarea
                value={editNotes}
                onChange={(e) => setEditNotes(e.target.value)}
                className="border rounded px-3 py-2 w-full h-24"
                placeholder="Personal notes"
              />
            </div>
            <div>
              <label className="block text-sm text-gray-700 mb-1">Ingredients (one per line)</label>
              <textarea
                value={editIngredientsText}
                onChange={(e) => setEditIngredientsText(e.target.value)}
                className="border rounded px-3 py-2 w-full h-32"
              />
            </div>
            <div className="flex gap-2 justify-end">
              <button 
                onClick={() => setIsEditing(false)}
                className="px-4 py-2 border rounded text-gray-700 hover:bg-gray-100"
              >
                Cancel
              </button>
              <button 
                onClick={handleSave}
                className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
              >
                Save
              </button>
            </div>
          </div>
        )}
      </div>

      {!isEditing && variant !== 'larder' && (
        <button
          onClick={() => onAddToCart(recipe.id)}
          className="w-full mt-4 bg-blue-600 text-white py-2 px-4 rounded hover:bg-blue-700 transition-colors flex items-center justify-center gap-2"
        >
          <span>Add to Cart</span>
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
            <path d="M3 1a1 1 0 000 2h1.22l.305 1.222a.997.997 0 00.01.042l1.358 5.43-.893.892C3.74 11.846 4.632 14 6.414 14H15a1 1 0 000-2H6.414l1-1H14a1 1 0 00.894-.553l3-6A1 1 0 0017 3H6.28l-.31-1.243A1 1 0 005 1H3zM16 16.5a1.5 1.5 0 11-3 0 1.5 1.5 0 013 0zM6.5 18a1.5 1.5 0 100-3 1.5 1.5 0 000 3z" />
          </svg>
        </button>
      )}
    </div>
  );
}
