# Art workflow

From the project root in PowerShell, open the local preview.

```powershell
Start-Process .\art\samples\index.html
```

No packages, build or server are required. On another Windows machine, install
only missing tools with `winget install -e --id Git.Git`,
`winget install -e --id KDE.Krita` and `winget install -e --id Inkscape.Inkscape`.

## From sketch to SVG

1. Open [Kleki](https://kleki.com/) in iPad Safari. Optionally add it to the
   Home Screen. Sketch roads/water, buildings and annotations on separate layers.
   Export both a layered PSD and a flat PNG via Files or iCloud Drive.
2. Keep the PSD master outside Git. Open it in Krita on Windows, check layer
   effects against the PNG and clean up a copy. Keep only small references in
   `art/sketches/`. The sample uses a transparent 512 × 288 alignment guide.
3. In Inkscape, create a 2048 × 1152 document with `viewBox="0 0 2048 1152"`.
   Fit the PNG to the page on a locked reference layer. Coordinates start at
   top left, +X right and +Y down. Trace selected contours and save editable
   masters in `art/vectors/`. Automatic tracing still needs manual grouping.
4. Assign stable group IDs such as `park-west`, `road-main-01`, `building-042`
   and classes such as `park`, `road`, `building`, `roof` and `roof-shadow`.
   Order terrain, roads/water, buildings/landmarks, then annotations. Leave
   the reserved overlay position empty.
5. For this small sample the editable geometry is inline in `samples/index.html`.
   To try a new master, copy just the trusted geometry groups into a working
   copy of that file. Preserve referenced IDs and transforms, remove inline
   paint overrides and update the guide path. Use one shared viewBox for all
   layers. Keep colors, light/shadow and widths in the style blocks. Add
   district variations by overriding tokens on the SVG root.
6. Toggle **Sketch**, drag to pan, scroll to zoom and resize the window.
   Switch Day/Dusk or edit `--green` and reload. The park fill should change
   while its outline stays aligned. **Save SVG** exports the full canvas
   with the selected palette baked in, excluding the guide and controls.
   Review the download before placing it in `public/assets/art/`. The supplied
   `study.svg` is the Day export.

Use the static asset in an `<img>` when parent CSS needn't change its internals.
Keep the scene vector-based. Reserve PNG/WebP for references or optional textures.
To profile, record a reload and drag in Chrome DevTools Performance. Check for
repeated geometry creation or work while idle. Export runs only on request.
