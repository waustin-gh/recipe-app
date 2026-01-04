# Product Requirements
I want to build a (for-now) local-only web app backed by some kind of durable storage. I have a text file of recipes that I've been keeping for years where the recipes have some kind of title* (more on that later), ingredients, and sometimes a rating. That's it.

I have several phases of this project, but to start, I'd like to be able to

## Phase 0

1. View the recipes in a list in a browser, rendered nicely. My text file doesn't have pictures currently, but I'd like to be able to upload one per recipe so it is easy to visually browse

2. Sort and filter the recipes by rating (if available)

3. Search recipes by ingredient

4. Add recipes to a "grocery cart" for the week

5. Combine (and possibly convert) the quantities of ingredients in the recipes I select

6. Produce a shopping list that I can easily copy and paste into Apple Reminders (it requires a certain format to be able to copy and paste)

7. Add a new recipe via copy and paste

## Phase 1

8. Add tags to each recipe. Tags can be arbitrary, but one exists, I'd like them to populate when adding a new tag so that I don't end up with duplicates. For example, if I have "healthy", "fast", "long", "mediterranean", and I start typing, "hea", then "healthy" should be suggested

9. Be able to filter by one or more tags once I've added them

10. Be able to filter by "negative" tag. For example, show recipes that aren't labeled "long"

11. Search by ingredient(s)

* Allow scaling in cart for each recipe to increase amounts. Like 2x, 3x, 4x, etc. Ideally an arbitrary float value (single decimal point allowed in entry)

### Phase 1 additions

- Omni search across titles, tags, ingredients, source book/page, source URL, and notes
- Notes field on recipes; notes included in omni search
- Implicit filters: Not Rated, Has Photo, Has URL, Has Book Info (each supports include/exclude/none)
- Tag filters only show tags that are present in at least one recipe
- Cart scaling UX: free-text numeric input with auto-round to one decimal, clamped between 0.1 and 10.0
- Shopping list units: convert tsp/tbsp/cup, oz/lb, g/kg to user-friendly units with one-decimal rounding (integers shown without decimal)

## Phase 2 and beyond

12. Add new recipes from a website automatically, including the picture (v1+)

13. Automatically suggest tags for a given recipe

14. Look at stats for how often I've added things to grocery lists

15. Store and analyze nutritional info of the recipes and what I ate in a given week

16. Add new recipes via OCR from photos I take of cookbooks that I own

17. Combine "like" ingredients from multiple recipes. For example, maybe one recipe says "scallions" and another says "green onions" and the shopping list should just use "green onions" and combine the quantities

18. Offer suggestions of recipes based on the ones I already selected to maximize overlap in my grocery list.

19. Add a "larder" section where I can list ingredients I have already and have recipes suggested that need the minimal set of ingredients to buy
