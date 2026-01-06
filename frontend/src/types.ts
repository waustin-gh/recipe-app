export interface Ingredient {
  id: number;
  name: string;
  recipe_id: number;
}

export interface Tag {
  id: number;
  name: string;
}

export interface Recipe {
    id: number;
    title: string;
    rating?: number;
    instructions?: string;
    image_url?: string;
    notes?: string;
    ingredients: Ingredient[];
    tags: Tag[];
    source_url?: string;
    source_book?: string;
    source_page?: string;
}

export interface RecipeUpdatePayload {
    title?: string;
    rating?: number;
    notes?: string;
    source_url?: string;
    source_book?: string;
    source_page?: string;
    ingredients?: string[];
    image_url?: string | null;
    delete_image?: boolean;
}

export interface CookedMeal {
  id: number;
  recipe_id: number;
  cooked_at?: string;
}

export interface CartItem {
  id: number;
  recipe_id: number;
  scale?: number;
  recipe: Recipe;
}

export interface DuplicatePair {
  a_id: number;
  b_id: number;
  a_title: string;
  b_title: string;
  title_score: number;
  ingredient_score: number;
  shared: string[];
}
