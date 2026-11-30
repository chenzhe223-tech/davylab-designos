# KNOWA Motion Render API (private isolated branch)
Deterministic HTML/Canvas screenshot -> FFmpeg H.264/AAC, no external video or image model. Integrates with the existing KNOWA Worker, not a new user site.

## Deployment
Render free web service, Dockerfile path: `knowa-motion/Dockerfile`, Docker context `.`, branch `feat/knowa-zero-model-render-20261127`.
Required environment: `KNOWA_MOTION_TOKEN` (long random value, not checked into Git). Optional `MAX_SCENE_SECONDS=45`.
API: `GET /health`; `POST /jobs` with header `x-knowa-motion-token` and a storyboard JSON body; `GET /jobs/{id}`, `GET /jobs/{id}/file`.
The renderer accepts 5/15/30/45s, channels wechat/xiaohongshu/douyin, and 6 theme palettes. For free-tier CPU/RAM, default output quality is preview at 540x720 12fps (douyin 540x960). It provides a real H.264/AAC playable file and QA; full resolution remains for local render package.
The response is not persisted after service process restart, job files automatically expire, and large concurrent requests are refused. No external generative models.

## V3 P0 cinematic director (2026-11-30)

`stage_v3.html` is a deterministic timestamp-addressable HTML/Canvas stage. `director_v3.py` renders a license-tracked footage scene plus original code-drawn explainer character, mechanism, and kinetic summary in one 15-second sequence (`storyboards/eating-15s-v3.json`). The V3 API is opt-in via `storyboardVersion: 3`; V2 remains unchanged. Build runs both smoke tests. Cloudflare existing Studio embeds `/studio/motion` and adds an opt-in demonstration button. Experimental sample footage `Cooking Chicken and Rice` (Alabama Extension via Wikimedia Commons, CC0 as described on Commons) has an **unreviewed upstream license**; do not use for a commercial publish pipeline until the original Flickr uploader's licensing is independently verified. The original video is downloaded on demand, not committed to GitHub. A remote download failure returns an explicit job failure, not an invented real-world scene.

V3 is not yet a natural speaking host: mouth animation is deterministic motion, accompanying sound is synthetic, with natural Chinese voice/TTS, lip sync, and genuine 3D still planned for P1/P2. Production quality is limited by Render Free CPU/RAM. No new paid service is required.
