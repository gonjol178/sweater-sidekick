# Sweater Sidekick — Fly.io Hack-mas 2026

A tiny personal agent that lives on a [Fly.io Sprite](https://fly.io/sprites)
and uses a **Sprites connector** (managed OpenRouter) to dream up gloriously
tacky ugly-sweater gift ideas. It remembers who you're gifting and what they
love on the Sprite's persistent disk, and the model API key never enters the
Sprite — the connector gateway holds it and attaches it per call.

One file, Python standard library only: `agent.py`.

## How it works

1. Visitor enters a recipient + one thing they love.
2. The agent appends it to `notes.json` on the Sprite disk (survives sleep).
3. It POSTs to the connector gateway (`GATEWAY_BASE_URL + CONNECTOR_PATH`,
   no `Authorization` header — the gateway identifies the Sprite) with
   `max_tokens: 160` and a 15-second global cooldown to keep costs tiny.
4. Reply: 3 tacky gift ideas + a greeting-card line.

Without connector env vars it runs in clearly-labelled **DEMO MODE** with a
local canned reply (for local testing only — not a valid submission).

## Run locally

```sh
python3 agent.py            # http://localhost:8080  (DEMO MODE)
curl localhost:8080/health
```

## Deploy on a Sprite (Hack-mas entry)

Prereqs: Fly.io account (the $1 welcome credit needs **no card**; the Free
plan's $5/month starts only once a card is added — see
https://fly.io/pricing), flyctl ≥ v0.5.34.

1. In the Fly.io dashboard: open your organization → **Connectors** →
   **Add connection** → **OpenRouter** → enable the **managed** connector
   (one click, no OpenRouter account/key of your own). Set its access
   policy to allow your Sprite (name prefix `sweater-` or allow-all for
   the hackathon). Managed usage bills to the Sprites plan, so pick the
   cheapest/free model available and keep the cooldown on.
2. Create the Sprite and push the code:
   ```sh
   ORG=<your-org-slug>
   fly sprites create -o $ORG sweater-sidekick --skip-console
   fly sprites exec -o $ORG -s sweater-sidekick -- mkdir -p /home/sprite/sweater
   fly sprites file push -o $ORG -s sweater-sidekick agent.py /home/sprite/sweater/
   ```
3. Inside the Sprite, find the connector gateway URL and its usage snippet:
   ```sh
   fly sprites console -o $ORG -s sweater-sidekick
   # inside:
   sprite-env connectors find openrouter
   ```
   Note `connector.gateway_base_url` and check `usage_snippet` for the exact
   request path (set `CONNECTOR_PATH` accordingly if it is not
   `/v1/chat/completions`). Exit the console.
4. Register it as the Sprite's public `http` service:
   ```sh
   fly sprites services register -o $ORG -s sweater-sidekick http --port 8080 \
     --cwd /home/sprite/sweater \
     --env GATEWAY_BASE_URL=<gateway_base_url> \
     --env CONNECTOR_PATH=/v1/chat/completions \
     --env MODEL=<cheapest-or-free-model-id> \
     -- python3 agent.py
   fly sprites config update -o $ORG sweater-sidekick --url-auth public
   fly sprites url -o $ORG sweater-sidekick
   ```
5. Open the printed URL signed-out, submit one gift request, and confirm the
   page says `Mode: connector (live)` and returns model-written ideas.
   Screenshot/record that for the demo post.
6. Cost guard: keep the Sprite sleeping when idle (it does by default),
   keep the 15s cooldown, and destroy the Sprite after judging
   (`fly sprites destroy -o $ORG sweater-sidekick`) so storage billing stops.

## Submission checklist (Hack-mas)

- [ ] Public GitHub repo containing this folder
- [ ] Public demo URL (step 5 above, signed-out check)
- [ ] Demo post on X/Bluesky/LinkedIn/Reddit tagging @flydotio (see DEMO-POST.md)
- [ ] Submit form before 11:59 PM Pacific, Jan 1, 2027:
      https://docs.google.com/forms/d/e/1FAIpQLSfyfa0GMCBakU0rt54H54aFKYaVroS7R0yL96fNtbItREuRxg/viewform
