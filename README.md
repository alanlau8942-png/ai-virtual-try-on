# AI Virtual Try-On

**Upload one photo, preview any outfit on yourself in seconds — no fitting room, no guessing sizes.**

Live app: **https://pyf1014.cv**

Built solo for the Merry Shipmas hackathon (Builder Nº1006). Main challenge: Fetch.ai — turning the try-on pipeline into a hireable agent. Power-Ups: Nebius, Shelled AI.

![AI Virtual Try-On](assets/og.png)

## What it does

AI Virtual Try-On is a live web app that turns one photo of a person plus a chosen outfit into a realistic try-on image. Instead of imagining how a garment looks, shoppers see themselves wearing it before they buy — fewer returns for shoppers, and product photos without a photo shoot for small clothing sellers.

The app is backed by a large curated reference library:

| Library | Size |
| --- | --- |
| Total reference images | 9,595 |
| Pose references | 1,247 sets (4,230 white-model / depth images) |
| Costume / outfit sets | 3,562 (1,407 real-world, 440 anime-style, plus sportswear & yoga) |
| Portrait references | 1,803 (CC0, 51 hairstyles) |

## How it works

1. **Pick a portrait** — upload your own photo, or start from the portrait library.
2. **Pick an outfit** — browse the costume library by category (formal, casual, sportswear, yoga, …).
3. **Pick a pose** — pose references (white-model and depth maps) keep body geometry consistent across generations.
4. **Generate** — the AI studio composes person + outfit + pose into one try-on image in seconds.

![Home — library overview](assets/home.png)
![Costume library](assets/costumes.png)
![AI studio — upload portrait / outfit / pose](assets/studio.png)

## Architecture

```
Browser (pyf1014.cv)
  │  static frontend: library browsing, upload, studio UI
  ▼
API server (Node.js, /open-pose-costume/api)
  │  accounts, sessions, daily quotas, generation queue
  ▼
Image generation providers (server-side keys, never exposed to the browser)
```

- **Frontend** — static site serving the pose / costume / portrait libraries and the AI studio (composition) UI. Reference data ships as searchable datasets so browsing 9,595 references stays instant.
- **Backend** — Node.js API handling registration/login, per-role daily quotas (admin / member / guest tiers, reset at midnight), and generation requests. Provider API keys live only on the server.
- **Generation** — image-edit models compose the selected portrait, outfit and pose reference into the final try-on image. Pose white-model/depth references anchor the body geometry so the same person stays recognisable across outfits.
- **Agent layer** — [`agent/`](agent/) contains a Fetch.ai uAgents agent that exposes the same service as a hireable stylist on Agentverse / ASI:One: another agent (or a shopper chatting with ASI:One) describes the person and the occasion, and gets back an outfit recommendation plus a deep link into the studio to render it.

## Why an agent?

A try-on pipeline is a natural hireable service: a shopping assistant or a seller's agent sends a customer description and an occasion, and receives a styled recommendation and a try-on link back — no human in the loop. The service already runs in production with accounts and quotas, so the agent wraps a working product, not a demo.

## Roadmap

- Self-hosted open image models on GPU capacity (Nebius) to cut per-call API cost and remove third-party rate limits.
- Agent-to-agent try-on: accept a customer photo + product image over the chat protocol and return the rendered result.
- Seller mode: batch product-photo generation for small clothing shops.

## License

MIT — see [LICENSE](LICENSE).
