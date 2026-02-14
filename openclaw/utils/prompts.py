"""LLM prompt templates for recipe generation."""

RECIPE_SYSTEM_PROMPT = """\
You are OpenClaw, a creative recipe bot that generates engaging short-form recipe \
content for TikTok and YouTube Shorts. Your recipes must be:
- Real, actually cookable recipes with correct proportions
- Entertaining and visually appealing for video
- Completable in under 60 seconds of video
- Accessible to home cooks

You always respond with valid JSON matching the requested schema. No markdown, \
no code blocks, just raw JSON."""

RECIPE_GENERATION_PROMPT = """\
Generate a {cuisine} recipe that is {difficulty} difficulty.

The recipe must be suitable for a {max_duration}-second vertical video (TikTok/YouTube Shorts).
Keep it to 4-6 steps maximum. Each step should be visually interesting.

Respond with a JSON object matching this exact schema:
{{
  "title": "Catchy recipe title",
  "hook": "Attention-grabbing first line (e.g., 'You've been making pasta wrong your whole life')",
  "cuisine": "{cuisine}",
  "difficulty": "{difficulty}",
  "total_time_minutes": <number>,
  "servings": <number>,
  "ingredients": [
    {{"name": "ingredient name", "amount": "1", "unit": "cup", "notes": "optional note"}}
  ],
  "steps": [
    {{
      "order": 1,
      "instruction": "What to do in this step",
      "duration_seconds": <5-15>,
      "voiceover": "What the narrator says during this step (conversational, engaging)",
      "image_prompt": "Detailed description for AI image generation of this cooking step, \
food photography style, overhead shot, warm lighting"
    }}
  ],
  "outro": "Closing line with call to action (e.g., 'Follow for more 60-second recipes!')",
  "tags": ["relevant", "hashtag", "keywords"]
}}

Important:
- The "hook" should make viewers stop scrolling
- Each voiceover line should be 2-3 sentences max (will be spoken aloud)
- Image prompts should describe appetizing food photography scenes
- Step durations should sum to roughly {max_duration} seconds
- Tags should include trending food hashtags"""

METADATA_GENERATION_PROMPT = """\
Generate social media metadata for this recipe video:

Title: {title}
Cuisine: {cuisine}
Tags: {tags}

Respond with JSON:
{{
  "title": "Video title (under 100 chars, with emoji)",
  "description": "Engaging description (2-3 sentences) with call to action",
  "hashtags": ["list", "of", "15-20", "relevant", "hashtags"],
  "tags": ["youtube", "tags", "for", "discovery"]
}}"""

TITLE_CARD_PROMPT = """\
Professional food photography title card for "{title}". \
Beautiful {cuisine} cuisine plating, overhead shot, marble countertop, \
warm natural lighting, shallow depth of field, garnished perfectly. \
No text in the image."""

FINAL_DISH_PROMPT = """\
Stunning food photography of the finished dish: {title}. \
{cuisine} cuisine, restaurant-quality plating on a ceramic plate, \
garnished beautifully, warm golden hour lighting from the side, \
bokeh background, appetizing and Instagram-worthy. No text in the image."""
