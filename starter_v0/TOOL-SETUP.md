# Demo setup and tool synchronization

## 1. Run the live API demo locally

Install dependencies once:

```powershell
python -m pip install -r requirements.txt
```

Keep `OPENROUTER_API_KEY` in `.env`, then run:

```powershell
streamlit run app.py --server.address 127.0.0.1 --server.port 8502
```

Open `http://127.0.0.1:8502`. The app selects OpenRouter automatically when
the key is configured.

If the UI reports `APIConnectionError`, inspect `HTTP_PROXY`, `HTTPS_PROXY`,
and `ALL_PROXY`. Remove them only when they point to an unavailable local
proxy:

```powershell
Remove-Item Env:HTTP_PROXY,Env:HTTPS_PROXY,Env:ALL_PROXY -ErrorAction SilentlyContinue
```

## 2. Run a safe public demo

Do not expose a live paid provider on an unauthenticated temporary URL. Start
the deterministic provider instead:

```powershell
$env:PUBLIC_DEMO_ONLY = "1"
streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

In another terminal:

```powershell
cloudflared tunnel --no-autoupdate --protocol http2 --url http://127.0.0.1:8501
```

Copy the generated `https://*.trycloudflare.com` URL into
`artifacts/REPORT.md`, then verify it from another browser or device.

Quick tunnels are temporary. The URL works only while both Streamlit and
`cloudflared` are running. Restarting the tunnel normally creates a new URL.

## 3. Security rules

- Never commit `.env` or paste API keys into the UI, transcript, report, or
  tunnel logs.
- Keep `PUBLIC_DEMO_ONLY=1` for an unauthenticated public tunnel.
- The medical dataset and appointments are demo-only, in-memory data.
- Review downloaded transcripts before sharing them because they contain user
  requests and tool results.

## 4. Tool synchronization checklist

When adding or renaming a tool, update all applicable locations:

1. `artifacts/system_prompt.md`
2. `artifacts/tools.yaml`
3. `tools/<tool_name>/TOOL.md`
4. `tools/<tool_name>/tool.py`
5. `tools/__init__.py`
6. `data/eval_group.json` for team-authored cases
7. `data/eval_base.json` or `data/eval_research_extension.json` only if an
   existing fixed case actually references that tool
8. `artifacts/REPORT.md` and demo text

Run the synchronization and medical unit tests:

```powershell
python -m unittest tests.test_tool_contract_sync tests.test_medical_tools -v
```

Run exactly ten team eval cases:

```powershell
python run_eval.py --phase B --suite group --version v7-medical --provider openrouter --eval-cases data/eval_group.json
```
