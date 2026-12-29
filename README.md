# Sweater Sidekick — Fly.io Hack-mas 2026

A tiny personal agent that lives on a [Fly.io Sprite](https://fly.io/sprites) and uses a **Sprites connector** (GitHub OAuth) to dream up gloriously tacky ugly-sweater gift ideas with live GitHub data. It remembers who you're gifting and what they love on the Sprite's persistent disk, and no token ever enters the Sprite — the connector gateway holds the OAuth credential and attaches it per call.

One file, Python standard library only: `agent.py`.

Live demo: https://sweater-sidekick-caqyx.sprites.app/

## How it works

1. Visitor enters a recipient + one thing they love.
2. The agent appends it to `notes.json` on the Sprite disk (survives sleep).
3. It GETs the GitHub connector gateway (`GATEWAY_BASE_URL + CONNECTOR_PATH`, default path `/user`, no `Authorization` header — the gateway identifies the Sprite), with a 15-second global cooldown to keep usage tiny.
4. Reply: 3 tacky gift ideas knitted with real GitHub data (login, public repos, followers) + a greeting-card line.

Without connector env vars it runs in clearly-labelled **DEMO MODE** with a local canned reply (for local testing only).

## Run locally

```sh
python3 agent.py            # http://localhost:8080  (DEMO MODE)
curl localhost:8080/health
```

## Deploy on a Sprite (Hack-mas entry)

Prereqs: Fly.io account (the $1 welcome credit needs no card), flyctl.

1. In the Fly.io dashboard: open your organization → Sprites → Connectors → Add connection → GitHub → authorize via OAuth (no API key), and grant access to your Sprite (name prefix `sweater-`).
2. Create the Sprite and push the code:
   ```sh
   ORG=<your-org-slug>
   fly sprites create -o $ORG sweater-sidekick --skip-console
   fly sprites exec -o $ORG -s sweater-sidekick -- mkdir -p /home/sprite/sweater
   fly sprites file push -o $ORG -s sweater-sidekick agent.py /home/sprite/sweater/
   ```
3. Inside the Sprite, find the connector gateway URL and usage snippet:
   ```sh
   fly sprites console -o $ORG -s sweater-sidekick
   sprite-env connectors find github
   ```
4. Register the public `http` service:
   ```sh
   fly sprites services register -o $ORG -s sweater-sidekick http --port 8080 --cwd /home/sprite/sweater --env GATEWAY_BASE_URL=<gateway_base_url> --env CONNECTOR_PATH=/user -- python3 agent.py
   fly sprites config update -o $ORG sweater-sidekick --url-auth public
   fly sprites url -o $ORG sweater-sidekick
   ```
5. Open the URL signed-out and confirm the page says `Mode: connector (live)`.
