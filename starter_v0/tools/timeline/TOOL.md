---
name: timeline
track: core
kind: live_api
provider: RapidAPI Twitter API45 | Tavily public-X fallback
requires_env: [RAPIDAPI_KEY, RAPIDAPI_TWITTER_HOST, TAVILY_API_KEY]
inputs: [screenname, limit]
outputs: [items]
side_effect: false
---
# timeline

Fetches recent posts from a single account. `screenname` is an account handle
without `@`. When RapidAPI is unavailable, it searches public X/Twitter pages
through Tavily and marks the response as a potentially incomplete fallback.
