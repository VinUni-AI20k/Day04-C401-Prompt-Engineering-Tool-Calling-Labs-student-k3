---
name: get_paper_details
track: core
kind: live_api
provider: arXiv API
requires_env: []
inputs: [paper_id]
outputs: [paper, items]
side_effect: false
---
# get_paper_details

Retrieves canonical metadata and the abstract for one arXiv paper specified by
an arXiv ID or arXiv URL. Use it only when the user has identified one paper.
It does not download the PDF or claim that the paper has been peer reviewed.
