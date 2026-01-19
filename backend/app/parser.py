from __future__ import annotations
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse

def get_title_from_url(url: str) -> str:
    try:
        # Use a user agent to avoid being blocked
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            if soup.title:
                return soup.title.string.strip()
            # Fallback to h1
            h1 = soup.find('h1')
            if h1:
                return h1.get_text().strip()
    except Exception as e:
        print(f"Failed to fetch title for {url}: {e}")
    return ""

def clean_title(title: str) -> str:
    # Common site suffixes to remove
    suffixes = [
        " | Serious Eats", " - Bon Appétit", " - NYT Cooking", 
        " | Allrecipes", " - Food Network", " | Epicurious",
        " - Cookie and Kate", " | Pinch of Yum", " - Smitten Kitchen"
    ]
    for suffix in suffixes:
        title = title.replace(suffix, "")
    return title.strip()

def parse_recipes(file_path: str):
    recipes = []
    
    with open(file_path, 'r') as f:
        lines = f.readlines()
        
    # Format:
    # Block start with Title (often contains URL and [Rating/10])
    # Ingredients follow
    # Blocks separated by blank lines
    
    current_recipe = None
    
    for line in lines:
        line = line.strip()
        
        # Stop parsing if we hit the "To be filled in later!!!" marker or similar
        if "to be filled in later" in line.lower():
            break

        if not line:
            if current_recipe:
                recipes.append(current_recipe)
                current_recipe = None
            continue
            
        if current_recipe is None:
            # New Recipe
            # Parse Title and Rating
            # Example: "Title of Recipe [8/10]" or "Title http://url... [9/10]"
            
            rating = None
            raw_title_line = line
            
            # Extract rating [X/10] or [X.X/10]
            rating_match = re.search(r'\[(\d+(?:\.\d+)?)(?:/10)?\]', line)
            if rating_match:
                try:
                    rating = int(float(rating_match.group(1))) # Round to int for now as schema is int
                except:
                    pass
                # Remove rating from line
                raw_title_line = raw_title_line.replace(rating_match.group(0), "").strip()
            
            # Extract URL
            url_match = re.search(r'(https?://[^\s\)]+)', raw_title_line)
            source_url = None
            if url_match:
                source_url = url_match.group(1)
                # Remove URL from title line (and potential surrounding parens)
                raw_title_line = raw_title_line.replace(source_url, "").replace("()", "").strip()
            
            # Extract Source Book and Page if URL is not primary
            # Heuristic: look for "Page X" or similar, or just treat remaining text as title
            # If title is empty and we have a URL, fetch title from URL
            
            title = raw_title_line
            source_book = None
            source_page = None
            
            # Check for "Page X" pattern
            page_match = re.search(r'(?:Page|pg\.?)\s*(\d+)', title, re.IGNORECASE)
            if page_match:
                source_page = page_match.group(1)
                title = title.replace(page_match.group(0), "").strip()
            
            # If we have a URL but no title (or title was just the URL), fetch it
            if (not title or title == source_url) and source_url:
                print(f"Fetching title for {source_url}...")
                fetched_title = get_title_from_url(source_url)
                if fetched_title:
                    title = clean_title(fetched_title)
                else:
                    # Fallback to domain or part of URL
                    try:
                        parsed_url = urlparse(source_url)
                        path_parts = parsed_url.path.split('/')
                        # Try to find a meaningful part of the path
                        potential_title = next((p for p in reversed(path_parts) if p and not p.isdigit()), None)
                        if potential_title:
                            title = potential_title.replace('-', ' ').replace('_', ' ').title()
                        else:
                            title = parsed_url.netloc
                    except:
                        title = source_url

            # If title is still empty, and we have no URL, it's weird, but let's keep original line
            if not title:
                title = "Untitled Recipe"

            # Clean up title (remove trailing/leading punctuation)
            title = title.strip(' ,-')
            
            current_recipe = {
                "title": title,
                "rating": rating,
                "ingredients": [],
                "instructions": "",
                "source_url": source_url,
                "source_book": source_book, # We might need better heuristics for Book extraction if provided in format
                "source_page": source_page
            }
        else:
            # Ingredient line
            # Check if it looks like metadata? No, just assume ingredient for now
            current_recipe["ingredients"].append(line)
            
    if current_recipe:
        recipes.append(current_recipe)
        
    return recipes

if __name__ == "__main__":
    import json
    # Test
    parsed = parse_recipes("../data/recipes.txt")
    print(json.dumps(parsed, indent=2))
