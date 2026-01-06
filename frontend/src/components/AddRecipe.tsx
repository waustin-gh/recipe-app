import { useState, useEffect } from 'react';

interface AddRecipeProps {
  onAdded: () => void;
}

export function AddRecipe({ onAdded }: AddRecipeProps) {
  const [title, setTitle] = useState('');
  const [sourceUrl, setSourceUrl] = useState('');
  const [sourceBook, setSourceBook] = useState('');
  const [sourcePage, setSourcePage] = useState('');
  const [ingredientsText, setIngredientsText] = useState('');
  const [notes, setNotes] = useState('');
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [droppedImageUrl, setDroppedImageUrl] = useState<string>('');
  const [isDragging, setIsDragging] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [books, setBooks] = useState<string[]>([]);
  const [bookSuggestions, setBookSuggestions] = useState<string[]>([]);

  useEffect(() => {
    fetch('http://localhost:8000/books')
      .then(res => res.json())
      .then((data: { books: string[] }) => setBooks(data.books || []))
      .catch(() => {});
  }, []);

  const handleSubmit = () => {
    setError('');
    setSuccess('');
    const ingredients = ingredientsText.split('\n').map(s => s.trim()).filter(Boolean);
    if (!title.trim()) {
      setError("Title is required.");
      return;
    }
    if (ingredients.length === 0) {
      setError("Please provide at least one ingredient.");
      return;
    }
    const payload = {
      title: title.trim(),
      ingredients,
      instructions: "",
      image_url: null,
      notes: notes.trim() || undefined,
      source_url: sourceUrl.trim() || undefined,
      source_book: sourceBook.trim() || undefined,
      source_page: sourcePage.trim() || undefined,
    };

    fetch('http://localhost:8000/recipes', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    .then(res => {
      if (!res.ok) throw new Error("Failed to create recipe");
      return res.json();
    })
    .then((created) => {
      if (imageFile) {
        const formData = new FormData();
        formData.append('file', imageFile);
        return fetch(`http://localhost:8000/upload-image/${created.id}`, {
          method: 'POST',
          body: formData
        }).then(r => {
          if (!r.ok) throw new Error("Failed to upload image");
          return r.json();
        }).then(() => created);
      } else if (droppedImageUrl) {
        return fetch(`http://localhost:8000/download-image/${created.id}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url: droppedImageUrl })
        }).then(r => {
          if (!r.ok) throw new Error("Failed to download image");
          return r.json();
        }).then(() => created);
      }
      return created;
    })
    .catch(err => {
      setError(err.message);
    })
    .then((result) => {
      if (!result) return;
      setSuccess("Recipe added successfully!");
      setTitle('');
      setSourceUrl('');
      setSourceBook('');
      setSourcePage('');
      setIngredientsText('');
      setNotes('');
      setImageFile(null);
      setDroppedImageUrl('');
      setIsDragging(false);
      onAdded();
    });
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
    if (files && files.length > 0) {
      setImageFile(files[0]);
      setDroppedImageUrl('');
      return;
    }
    const uriList = e.dataTransfer.getData('text/uri-list') || e.dataTransfer.getData('text/plain');
    if (uriList) {
      const first = uriList.split('\n')[0].trim();
      if (first.startsWith('http')) {
        setDroppedImageUrl(first);
        setImageFile(null);
        return;
      }
    }
    const html = e.dataTransfer.getData('text/html');
    if (html) {
      const m = html.match(/src=["']([^"']+)["']/i);
      if (m && m[1].startsWith('http')) {
        setDroppedImageUrl(m[1]);
        setImageFile(null);
        return;
      }
    }
  };

  return (
    <div className="bg-white p-6 rounded-lg shadow max-w-2xl mx-auto">
      <h2 className="text-2xl font-bold mb-4">Add New Recipe</h2>
      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Title</label>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full border rounded px-3 py-2"
            placeholder="Recipe Title"
          />
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="md:col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-1">Source URL</label>
            <input
              value={sourceUrl}
              onChange={(e) => setSourceUrl(e.target.value)}
              className="w-full border rounded px-3 py-2"
              placeholder="https://..."
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Image</label>
            <div
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              className={`w-full h-10 border rounded flex items-center justify-between px-2 ${isDragging ? 'ring-2 ring-blue-400 border-blue-300' : ''}`}
              title="Drop image file or web image URL"
            >
              <input
                type="file"
                accept="image/*"
                onChange={(e) => setImageFile(e.target.files?.[0] || null)}
              />
              <span className="text-xs text-gray-500">
                {imageFile ? imageFile.name : droppedImageUrl ? 'URL ready' : 'Drag & Drop or choose'}
              </span>
            </div>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Book</label>
            <input
              value={sourceBook}
              onChange={(e) => {
                const v = e.target.value;
                setSourceBook(v);
                const q = v.trim().toLowerCase();
                const filtered = q ? books.filter(b => b.toLowerCase().startsWith(q)) : books;
                setBookSuggestions(filtered.slice(0, 8));
              }}
              className="w-full border rounded px-3 py-2"
              placeholder="Book name"
            />
            {bookSuggestions.length > 0 && (
              <div className="flex flex-wrap gap-1 mt-1">
                {bookSuggestions.map(name => (
                  <button
                    key={name}
                    onClick={() => setSourceBook(name)}
                    className="text-xs px-2 py-1 rounded-full border hover:bg-gray-50"
                    title="Use existing book"
                  >
                    {name}
                  </button>
                ))}
              </div>
            )}
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Page</label>
            <input
              value={sourcePage}
              onChange={(e) => setSourcePage(e.target.value)}
              className="w-full border rounded px-3 py-2"
              placeholder="e.g. 45"
            />
          </div>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Notes</label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            className="w-full h-24 border rounded px-3 py-2"
            placeholder="Personal notes"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Ingredients (one per line)</label>
          <textarea
            value={ingredientsText}
            onChange={(e) => setIngredientsText(e.target.value)}
            className="w-full h-40 border rounded px-3 py-2"
            placeholder="1 cup Flour&#10;2 Eggs"
          />
        </div>
      </div>
      {error && <div className="bg-red-100 text-red-700 p-3 rounded mb-4">{error}</div>}
      {success && <div className="bg-green-100 text-green-700 p-3 rounded mb-4">{success}</div>}
      <button
        onClick={handleSubmit}
        className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700 font-semibold"
      >
        Save Recipe
      </button>
    </div>
  );
}
