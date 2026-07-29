---
name: crawl_site
track: core
kind: live_api
provider: Firecrawl
requires_env: [FIRECRAWL_API_KEY]
inputs: [url, limit]
outputs: [items]
side_effect: false
---
# crawl_site

Crawls multiple pages of a website via Firecrawl. Unlike `fetch` (single URL),
`crawl_site` follows internal links up to `limit` pages and returns markdown
content for each page found.
