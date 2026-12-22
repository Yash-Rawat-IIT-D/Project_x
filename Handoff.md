# HANDOFF — Art Pipeline Setup (Codex)

## Mission

Prepare the **existing shared browser-project repository** on **Windows** for an efficient, reproducible **sketch → semantic vector art → code-driven styling → optimized browser preview** workflow.

**Current scope: ART PIPELINE ONLY.** The project owner is handling art direction. Do not implement the game, graph logic, hidden movement, game UI, multiplayer, or other gameplay systems. Preserve the current repository architecture and working code.

The owner uses:
- **iPad:** Kleki for layered rough sketches, exported as PSD or PNG.
- **Windows:** Git, Krita (PSD cleanup), Inkscape (semantic SVG authoring), and VS Code/VSCodium or existing editor.
- **Potential art scripting:** TypeScript and Paper.js **or** SVG.js, selected only if justified by the smallest viable proof of concept.
- **Runtime:** browser-based, lean, vector-first; no local image-generation models, paid services, heavy 3D software, or proprietary APIs.

## Operating guardrails (mandatory)

1. **Inspect before changing anything.** Read `README*`, `package.json`/lockfile if present, existing scripts, top-level structure, git status, and any `AGENTS.md` instructions. Check installed tools and versions before proposing installations.
2. **Minimal tool use.** Avoid repeated discovery, broad filesystem crawls, dependency churn, unnecessary browsing, and speculative packages. Do not run destructive cleanup or rewrite working configuration.
3. **Preserve user work.** Do not discard changes, reset branches, force-push, delete assets, or overwrite existing files. Never commit/push unless the owner explicitly asks. Do not modify unrelated files.
4. **Prefer existing stack.** Adapt to the repository's package manager and frontend framework; do not scaffold a new app or migrate frameworks unless the repository lacks a usable preview and a minimal addition is necessary.
5. **Installation policy.** Install only missing, immediately necessary dependencies. Use official sources/Windows `winget` for desktop programs. Explain any install that needs admin approval or requires the owner to act. Do not silently install optional programs.
6. **No cloud credentials.** No API keys, paid image tools, account automation, local GPU/AI stacks, or secret collection. GitHub authentication, if needed, must use the owner's own browser/device authorization.
7. **No premature implementation.** Aim for a demonstrable minimal art pipeline, not a complete editor, generated city, procedural city generator, new game engine, complex renderer, tile streaming, or production illustration.
8. **Efficiency first.** Art can be expensive to *build* but should be cheap to *display*. Measure rather than invent performance claims. Keep generated assets out of normal app rerender loops.
9. **Ask only when blocked by truly essential input** (e.g., repository URL if not already in the workspace). Otherwise use the current repo and reasonable documented defaults.

## Phase 0 — Inspect and report (before installs)

In the repo root:

- Confirm repository identity, active branch, git status, and remotes (without exposing credentials).
- Read existing project instructions and identify the framework, package manager, Node version requirements, source/public directories, build/dev scripts, SVG/CSS conventions, and existing art files.
- Verify available Windows applications: `git`, `node`, package manager, Inkscape, Krita, and editor. Check `winget` availability.
- Identify an existing preview route/page, if any. Identify any relevant scripts before adding new ones.
- Keep a concise checklist of **present / missing / optional** tools.

If the repo is not cloned yet, use the owner's supplied Git URL and clone into a sensible `Projects` directory. If no URL is available, stop *only the cloning step* and report the exact command the owner should run; do not invent a repository.

## Phase 1 — Minimal dependencies

**Windows desktop tools** (install if missing and authorized by current setup task):

```powershell
winget install --id Git.Git -e
winget install --id KDE.Krita -e
winget install --id Inkscape.Inkscape -e
```

- Use the existing code editor; **VSCodium is optional** (`winget install --id VSCodium.VSCodium -e`) if none is available.
- Install **Node.js only if required** by the existing repository, preferably using its documented version/manager. Do **not** blindly install the latest Node or run `npm install` in a pnpm/yarn project.
- Restore project dependencies via the **lockfile-matching frozen install** (`npm ci`, `pnpm install --frozen-lockfile`, or equivalent).
- Do not install Paper.js, SVG.js, p5.js, PixiJS, MapLibre, Leaflet, or other rendering libraries merely because they were mentioned earlier. Decide after inspection whether plain SVG + existing tooling is sufficient. Add **at most one** art-authoring library if essential to the proof of concept, explaining why.
- Install no local AI models, paid tools, image-generation API clients, Blender, or large asset pipelines.

**iPad owner steps** (document; do not pretend to install remotely):

1. Open `https://kleki.com/` in Safari; optionally Add to Home Screen.
2. Draw a small layout using separate layers for roads/water, buildings, and annotations.
3. Export a layered PSD and a flattened reference PNG; save to Files/iCloud Drive or transfer through the owner's existing method.
4. Keep PSD as an editable sketch master; verify opening it in Krita on Windows (some layer effects may differ).

## Phase 2 — Establish an art-only source/export contract

Use existing directories when available; otherwise create the minimum sensible additions, for example:

```text
art/
  README.md                  # short owner workflow / conventions
  sketches/                  # source PSD + reference PNG (small tracked samples only)
  vectors/                   # semantic SVG masters from Inkscape
  styles/                    # palette / tokens / optional art styling code
  samples/                   # tiny, intentionally simple test artwork
public/assets/art/          # only optimized build artifacts required by preview
```

Do **not** force this exact layout if the repo already has established conventions. Avoid checking in huge intermediate PSDs or repeatedly generated binaries. Do not introduce Git LFS without need and owner approval.

### Contracts to document

- **World reference coordinate system:** top-left origin, positive X right, positive Y down. Propose `viewBox="0 0 2048 1152"` *only if the existing project has no established world coordinates*. This is a logical canvas, not a pixel rasterization requirement.
- **Authoring vs runtime:** sketches are references; Inkscape SVGs are editable geometry masters; compiled/optimized SVGs are browser assets.
- **Semantic SVG groups:** meaningful IDs (e.g., `building-042`, `road-main-01`, `river-west`), semantic classes (`building`, `roof`, `roof-shadow`, `road`, `park`, `landmark`), and stable grouping. Auto-trace does *not* automatically produce semantic groups.
- **Style centralization:** color tokens, stroke widths, light/shadow palettes and district-level variations. Avoid hardcoded colors scattered across generated shapes.
- **Coordinate/transform agreement:** all visual layers in common world coordinates; one shared pan/zoom transform in the preview. Responsive viewport sizes must not mutate world positions.
- **Layer ordering:** terrain → roads/water → buildings/landmarks → optional annotations. Leave placeholders for future graph overlays, but **do not implement gameplay graph rendering now**.
- **Raster is optional:** vector-first; only use WebP/PNG for textures or exceptional illustrations if later needed. Never rasterize the whole map just for convenience.
- **Browser CSS caveat:** an SVG loaded with `<img>` cannot generally be restyled internally from the parent document. For live style-token demonstrations, use inline SVG or explicit SVG generation; for static export, bake theme values during the build.

## Phase 3 — Small proof of concept (not a city generator)

Only after repo inspection, add the smallest viable **art preview**, without disturbing the existing app. It should demonstrate:

1. Import or reference one small sketch PNG (a placeholder sample may be used if the owner has not transferred a sketch yet).
2. Draw **three semantic SVG objects** (such as road, building, park) aligned to one logical coordinate system. They may be hand-authored, not procedurally generated.
3. Apply **two selectable art palettes** through a centralized token/config file or CSS custom properties.
4. Show crisp vector artwork under pan/zoom, using existing project facilities if present; otherwise use a minimal native SVG `viewBox`/transform example. No game UI.
5. Export or serve an optimized SVG, without requiring heavy rendering packages at runtime.
6. Demonstrate that changing a palette token changes appearance **without changing geometry**.

If the current repo lacks any runnable app and creating a preview would require major scaffolding, do **not** scaffold automatically. Instead, provide a tiny self-contained HTML/SVG preview inside `art/samples/` and instructions to view it locally; add no frontend framework solely for this experiment.

## Phase 4 — Validate

Run only relevant existing checks (install, lint, type-check, build, preview), recording actual outcomes. Verify:

- Repo still starts/builds using its documented commands (or clearly report pre-existing blockers).
- SVG groups and IDs are retained where required for style transforms.
- Preview stays aligned during resize and pan/zoom.
- Zooming preserves vector crispness, and no gameplay behavior was added.
- Static art does not regenerate on every interaction/frame.
- Browser console has no new errors.
- Report actual compressed asset sizes, SVG element count, and any observed browser performance metrics; **don't make up measurements**.

Avoid overengineering based on this small prototype. If performance is not currently measurable, document how to profile it in browser DevTools rather than adding new monitoring infrastructure.

## Deliverables

At completion, provide:

1. **Summary of changes**: files created/modified, what is installed, what was reused, and any unresolved setup steps.
2. **Working commands**: exact install/dev/build/art-preview commands based on this repo.
3. **Minimal art preview**: three semantic shapes, shared coordinates, two style palettes, zoom/pan if supported without complexity.
4. **`art/README.md`**: concise iPad-to-Windows workflow (Kleki PSD → Krita → Inkscape SVG → style tokens → optimized export/preview).
5. **Validation report**: tests actually run, results, and measured sizes/performance where obtainable.
6. **Owner-only next actions**: limited to art decisions, exporting an iPad sketch, or external authentication/access blockers.

## Explicit non-goals / stop conditions

- No hidden-movement mechanics, stations/graph data, routes, ticket logic, turn system, server, lobby, AI opponents, or multiplayer.
- No new game framework, map generator, custom full-featured vector editor, heavy shader pipeline, or autonomous image generation.
- No mass recreation of the owner's artwork. **Art direction remains with the owner.**
- No unrequested Git commits, pushes, PRs, or changes to branch protections.
- Once the minimal preview, documented workflow, and validation succeed, **stop**. Do not keep exploring additional libraries or implementing improvements.

## Success criterion

The owner can sketch on iPad, transfer a layered source to Windows, turn selected outlines into meaningful SVG objects, modify the art style centrally, and preview those crisp assets in the existing browser project—with a reproducible setup and without any game features being implemented.
