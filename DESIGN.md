# Chat Arcade — Starlight Director Studio Design System (`DESIGN.md`)

## 1. Dual-Surface Architecture

Chat Arcade separates **Console Operate** (the broadcaster's live control desk) from **OBS Experience** (the transparent 1920×1080 broadcast stage).

### Surface 1 — Console Operate (Zero-Switch Live Director Cockpit)
- **Canvas & Elevation**: Deep slate/obsidian atmospheric canvas (`#070b16` / `#0c1324`) with Fluent 2 frosted acrylic panels (`rgba(11, 17, 34, 0.88)`) and Apple HIG hairline borders (`rgba(145, 214, 255, 0.16)`).
- **Zero-Switch Ergonomics**: Broadcasters cannot switch tabs mid-stream while facing viewers. The primary `/` Cockpit unifies:
  - **Left**: Live 16:9 OBS Stage Monitor + 6 tactile Stream Deck scene pads.
  - **Center**: Context-sensitive Mid-Stream Control Deck (Marshmallow + 6 Live Stamps, Songs next-track, Top-5 Flagship Games, VFX & Hype triggers, Quick Raffle).
  - **Right**: Real-time Danmaku/SC/Guard feed with 1-click replay & pin actions + quick OBS source copy.
- **Iconography & Motion**:
  - Zero default monochrome wireframes in navigation/cockpit: bespoke multi-tone duotone animated `<StudioIcon>` SVG set with unique per-instance `<defs>` gradients.
  - Tabular rolling digits (`<RollingNumber>`) for metrics, SC prices, hype score, and ticket serials.
  - Emil Kowalski spring curves: `160–220ms` `cubic-bezier(0.22, 1, 0.36, 1)`.

### Surface 2 — OBS Experience (1920×1080 Transparent Broadcast Stage)
- **Frameless & Safe-Center**: Transparent background (`rgba(0,0,0,0)`), respects VUP avatar framing, and supports 9-grid alignment + configurable card width/scale.
- **3D VRM Mascot Stage (`/overlay/mascot`)**: Real `@pixiv/three-vrm` humanoid bone animation + SpringBone physics reacting to gifts, guards, singing mode, and chat keywords, with a clean procedural cel-shaded Starlight Spirit fallback in OSS Edition.
- **High-Ceremony Gift & Guard VFX (`/overlay/alerts`)**:
  - 3D Flip-In Holographic Foil Boarding Pass (`.holo-foil` + `.border-beam`) displaying real fan avatar (`referrerpolicy="no-referrer"` + monogram crest fallback), medal level, and rolling `NO.XXX` serial.
  - `canvas-confetti` metallic bursts + `lottie-web` custom `.json` vector playback + Three.js WebGL shader shockwaves/vortices.
- **Everyday Broadcast Craft**:
  - Marshmallow Q&A: 5000-char teleprompter + 6 live rubber-stamp impacts (`stamp-slam`).
  - Vinyl Concert Songs HUD (`/overlay/songs`): Spinning starlight vinyl disc + equalizer bars.
  - Safe-edge keyword emote pops & Hype Fever border aura.
