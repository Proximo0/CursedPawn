# Cursed Pawn: Game Bible

Source of truth for design and architecture. Keep under 3,500 tokens. Detail lives in docs/*_brief.md; this file wins on conflict only after the brief is updated.

## 1. High Concept and Core Loop

**Pitch:** Spooky-funny roguelite. You run an occult pawnshop. Customers bring objects; you inspect, haggle, buy, sell to pay rising rent. Cursed objects pay best but raise Dread until something wakes.

**Run:** 5 nights, about 20 min. Ship target: 18 Dec 2026.

**30-second loop:**
1. A customer arrives (seller with an object, or buyer with a category request).
2. Inspect with 4 tools: `uv`, `scale`, `listen`, `touch`. Each costs day-clock minutes. Each cursed object has at least 1 tell per tool where sensible.
3. Haggle: counter-offer against the customer's patience.
4. Buy, pass, or sell held stock to a buyer's request.
5. Dread rises with cursed purchases and held curses. Crossing the threshold triggers a wake.
6. Night ends: curse cash is added, then rent is paid.

**Win:** survive all `nights` (5) and pay rent every night.
**Loss:** cannot pay rent on any night (`run_lost`).

**Curse mechanic:**
- Each cursed object has a curse from `game/data/curses.json` with `dread`, `sale_mult`, `imposter_every`, `night_cash`, `wake`, and `tells`.
- Buying a cursed object adds `dread_on_buy * curse.dread` (1.5 base).
- Each held cursed object adds `dread_per_night * curse.dread` (2.0 base) each night.
- At `wake_threshold` (1.5), a wake fires. Dread then drops to `wake_dread_keep` (0.5) of its value.
- Wake type comes from the curse: `drift`, `topple`, `lights_out`, `door_lock`, or `possession`. The wake is the main clip moment.
- Pass-it-on: at run end the worst object (`PassLink.pick_worst`) is encoded into a link. A friend's run starts with it and its history.

## 2. Entities, Components, Stats

Architecture is GDScript-first. Gameplay is pure `RefCounted` classes with `class_name` (no Node, no clock, no `randf()`). The Rust crate is a single placeholder node, not a gameplay layer.

**Rust (`rust/src/lib.rs`, `gdext` 0.2, `cdylib` `cursed_pawn`):**

| Class | Base | Exported property | Default |
|---|---|---|---|
| `CursedPawn` | `Node3D` | `move_speed: f32` | 4.0 (units/s) |
| `CursedPawn` | `Node3D` | `grid_size: f32` | 1.0 |
| `CursedPawn` | `Node3D` | `is_cursed: bool` | false (half speed when true) |

Method: `move_to_cell(x: i32, z: i32)` (`#[func]`). Pure helper: `step_toward`.

**GDScript logic classes (`game/logic/`), key ones:**

| Class | Role |
|---|---|
| `Catalog` | Loads `objects`, `curses`, categories; `problems()` must be empty |
| `RunState` | One run: `start`, `apply(cmd)`, `is_over`, `snapshot`/`restore`, `state_hash` |
| `RunRecording` | Flight recorder and replay |
| `ShopBot` | `"greedy"` or `"cautious"`; sees only what a player sees |
| `CurioCollection`, `RelicStore` | Curios and paid reliquaries (store does not change runs) |
| `MidnightTable`, `Tutorial`, `Regulars`, `Collector`, `NightEvents`, `Deeds`, `Endings`, `PassLink`, `PlayerProfile`, `SaveGuard` | Systems per the briefs |

**Content counts (`game/data/*.json`):** 56 objects, 12 curses, 17 customer types, 6 regulars, 4 night events, 24 curios, 5 tarot cards. Other files: `customers`, `deeds`, `endings`, `hauntings`, `moods`, `requests`, `spells`, `store`, `table`, `upgrades`.

**Tuning (`game/debug/tuning.gd`, `Tuning.FIELDS`):** default values; every gameplay number lives here or in data, never as a literal in logic.

| Field | Default | Min–Max |
|---|---|---|
| `nights` | 5 | 1–10 |
| `start_cash` | 190 | 0–1000 |
| `rent_base` | 36 | 0–500 |
| `rent_growth` | 1.45 | 1–3 |
| `day_minutes` | 280 | 60–720 |
| `customer_minutes` | 25 | 5–120 |
| `dread_on_buy` | 1.5 | 0–5 |
| `dread_per_night` | 2.0 | 0–5 |
| `wake_threshold` | 1.5 | 1–20 |
| `wake_dread_keep` | 0.5 | 0–1 |
| `night_dread_relief` | 0.0 | 0–5 |

Rent for night n = `rent_base * rent_growth^(n-1)`.

## 3. Scene and State Architecture

**Layers:**
- `game/autoload/`: `Flags` (args after `--`, frame counter, state hash, `is_scripted_run()`), `Controls` (input actions). Only these two autoloads (`project.godot`).
- `game/logic/`: pure logic. Typed GDScript everywhere (tabs, typed vars/params/returns).
- `game/ui/`, `game/room2d/`, `game/shop/`, `game/audio/`, `game/debug/`: thin Node wrappers that feed input to logic and render events.
- `rust/`: gdext node, loaded through `cursed_pawn.gdextension` (`gdext_rust_init`). Libraries at `rust/target/{debug,release}/`. Not on the gameplay path today.

**Data flow:** UI issues `{t: "inspect"|"offer"|"buy"|"pass"|"sell"|"wager", ...}` commands to `RunState.apply`. It returns events (`e` key: `customer`, `inspected`, `counter`, `bought`, `sold`, `wake`, `night_end`, `run_lost`, `run_won`, `invalid`). Save after every command via `PlayerProfile.save_run`.

**Determinism:** seeded `RandomNumberGenerator`; compare `state_hash` only when `Flags.commands == 0`. Captures and tests never write player data (`Flags.is_scripted_run()`).

**Build and verify (`tools/`):**
- `tools/check_all.sh`: runs import, unit tests, sims, lint, bot and lab shards in parallel. Must end `CHECK_ALL PASS`.
- `tools/run_tests.sh` (`TESTS failed=0`), `tools/lint.sh` (`LINT problems=0`), `tools/run_sims.sh` (`SIMS failed=0`).
- `tools/export_web.sh` (Compatibility renderer, single-threaded, GDScript only, 19 MiB wasm target), `tools/export_windows.sh`, `tools/export_android.sh`.
- Rust: `cargo test` in `rust/` for `step_toward`. `check_all.sh` does not yet run Cargo; add it when Rust gameplay grows.

**Rule:** a change is done when `tools/check_all.sh` passes. Every logic module has `tests/unit/test_<module>.gd`.

## 4. Visual and Audio Direction

**Camera:** fixed, front-on 2D room (`game/room2d/shop_room_2d.gd`). Internal view 640×360, stretched to 1920×1080 window with `canvas_items`. No free camera. The Rust `CursedPawn` 3D node is a placeholder and must not set the look.

**Look:** low-resolution 2D sprite art, 16×16 spell icons and 24×24 curio icons, hand-built sprite kit (`sprite_kit.gd`). Mood: dim candlelit shop, warm lamp pools, cold cursed accents.

**Palette and shader:** 16-colour palette in `room_palette.gd` (`HEX`, `SIZE = 16`). Shader uses a 4×4 Bayer dither (`BAYER`) with the palette baked in as `PAL[16]`. Keep all new art within that palette.

**Renderer:** Compatibility only (web and desktop). No ray-traced or heavy 3D lighting.

**Audio:** procedural. `sfx_synth.gd` and `music_synth.gd` generate sound; `sfx_player.gd` and `music_player.gd` play it. Every new event needs a sound.

**ComfyUI and Blender prompt tags (for future concept/asset generation):**
- Concept: `occult pawnshop interior, candlelit, dusty shelves, cursed objects, 16-color palette, dithered, pixel art, front view, muted purple and amber, spooky-funny`
- Sprite: `single object, centered, transparent background, 16x16 pixel art, limited palette, dithered shading, eerie glow`
- Blender (only if 3D is ever adopted): `low-poly, flat shading, fixed orthographic camera, 16-color palette, no subsurface`
- Negative: `photorealistic, smooth gradients, text, watermark, extra limbs`

Per `docs/character_creation_lessons.md`: do not sculpt humanoids in code; pick one asset pipeline and spike it end to end first.

## 5. Milestone Roadmap (M1–M4)

Derived from `docs/full_game_plan.md` lanes. Each milestone is a series of single-PR vertical slices. Each slice ends with `tools/check_all.sh` green. Steps 28, 46, 47 (paywall, Steam, link server) are out of scope for this run.

**M1: Content and balance (Lane A, steps 1–14).** Audit log, curses 9–12, objects 41–56 with text, customer types 13–16, provenance, night events, wake variety, haggle depth, selling depth, endings, deeds 31–40, balance sweep, save fuzzing, daily themes.
- Slice 1: audit to `docs/balance_log.md`. Slice 2: curses 9–12 with tests. Slice 3: objects 41–56 with text. Then one slice per remaining Lane A step.

**M2: UI, UX, onboarding (Lane B, steps 15–27).** Test menu, playthrough, inspect card, haggle UI, buyer offers, night event cards, guided first night.
- One slice per UI scene. Each adds a test-menu tile and a contact-sheet cell.

**M3: Art and audio polish (Lanes C and D).** Sprite art, room scenes, wake visuals, sound per event, music. Gated by `docs/performance.md` budgets.
- One slice per room or per sound family.

**M4: Release (18 Dec 2026).** Web build ≤ 30 MB, load ≤ 15 s, p95 ≤ 20 ms; Windows and Linux builds; store art files only (no publishing). Release checklist: `docs/release_checklist.md`.
- Slice 1: export presets green. Slice 2: web smoke test (`node tools/web_smoke.mjs`). Slice 3: release notes and checklist sign-off.

**Feel targets (lab measures):** first customer ≤ 15 s in browser; run median 15–25 min; a curse wakes by night 3 in ≥ 80% of runs; greedy survives 25–40%; cautious survives 50–65%; every cursed object has ≥ 1 tell.

**Rules:** reproduce a bug (test, sim, bot, replay) before fixing it. Add a row to `docs/lessons_learned.md` when something goes wrong.
