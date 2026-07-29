# Version Snapshots

These files let the team run v0 -> v3 as real experiments without manually editing prompt/tool files.

Workflow:

```powershell
python scripts/apply_artifact_version.py v0
python run_eval.py --provider openai --model gpt-4o-mini --version v0 --suite base --eval-cases data/eval_base.json

python scripts/apply_artifact_version.py v1
python run_eval.py --provider openai --model gpt-4o-mini --version v1 --suite base --eval-cases data/eval_base.json

python scripts/apply_artifact_version.py v2
python run_eval.py --provider openai --model gpt-4o-mini --version v2 --suite base --eval-cases data/eval_base.json

python scripts/apply_artifact_version.py v3
python run_eval.py --provider openai --model gpt-4o-mini --version v3 --suite base --eval-cases data/eval_base.json
```

Version intent:

- `v0`: original starter baseline. It intentionally guesses missing data and ignores confirmation boundaries.
- `v1`: prompt-only fix for missing information and send confirmation failures.
- `v2`: tool-declaration fix for routing and argument extraction failures.
- `v3`: final prompt/tool declaration plus the team-created `source_ranker` tool.
