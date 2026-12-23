# Dragon Ball Z — Antigravity UI Theme Plugin

Paired **Dark & Light** `768×432` HD-Pixel × Cel-Shaded Dragon Ball Z & DAIMA theme (preset name: `Dragon Ball Z`) with a 7-Dragon-Ball Shenron Home screen, 4 rotating KOF-style live Chat scenes, and a model-reactive Daima Mini Goku companion.

## Highlights

1. **Home Wallpaper**: 16-bit HD-Pixel **Shenron & 7 Dragon Balls** summoning scene (`#101322` Dark / `#F5EFE2` warm-parchment Light with lower-half contrast compensation for the client fade mask).
2. **4 KOF-Style Animated Chat Scenes (Auto-Rotated per New Conversation, Never Repeats Back-to-Back)**:
   - **Tenkaichi Budokai (天下第一武道大会)**: Cheering grandstand crowds, camera flashbulbs, and animated sunglasses announcer.
   - **Stormy Planet Namek (那美克星)**: Wind-bent Ajisa trees, Namekian dome houses, surging sea waves, and storm lightning.
   - **Cell Games Arena (沙鲁游戏的擂台)**: ZTV broadcast crew, hovering news helicopter, and blinking `● REC ZTV` viewfinder.
   - **Sacred World of the Kais (界王神界)**: Three-layer seamless parallax pastel clouds and shimmering sanctuary lake.
3. **Model-Reactive Daima Mini Goku Companion**:
   - `Hydrogen` / Default → **Base Mini Goku**
   - `Helium` → **Super Saiyan 1**
   - `Neon` → **Super Saiyan 2** (cel-shaded bio-sparks)
   - `Carbon` → **Super Saiyan 3** (long golden hair + cel-shaded bio-sparks)
   - Switching models triggers a dedicated pairwise transformation animation (12 directional combinations) before looping **Kamehameha**, **Instant Transmission**, and **Spirit Bomb**.

## How to Apply & Runtime Note

1. Open **Plugins > Installed > Dragon Ball Z** in the Antigravity App and click **Apply** under **Themes**, or select **Dragon Ball Z** under **Settings > Appearance > Preset**.
2. Live per-conversation scene rotation and model-reactive Goku transformations use a zero-dependency **Python 3** lifecycle hook (`hooks.json` → `scripts/sync_theme_state.py`). On machines without `python3` on `PATH`, the hook fails open cleanly and the theme still works with the default Tenkaichi Budokai scene and Base Mini Goku.
