---
name: social_search
track: core
kind: live_api
provider: RapidAPI Twitter API45 | Tavily public-X fallback
requires_env: [RAPIDAPI_KEY, RAPIDAPI_TWITTER_HOST, TAVILY_API_KEY]
inputs: [query, search_type, limit]
outputs: [items]
side_effect: false
---
# social_search

Searches posts by keyword. `search_type` orders results (`Latest` or `Top`).
When RapidAPI is unavailable, it searches public X/Twitter pages through Tavily
and marks the response as a potentially incomplete fallback; Top/Latest order
cannot then be guaranteed.
