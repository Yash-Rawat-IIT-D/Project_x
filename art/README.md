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

## Export map data

Run the standard-library Python exporter from the project root.

```powershell
python scripts/export_map.py
python scripts/export_map.py other.svg --output data/other.json
```

The first command reads `art/vectors/map_wip.svg` and regenerates
`data/map.json` and `public/assets/art/map-paths.svg`. For a filename such as
`other.svg`, the script checks the
current directory first, then `art/vectors/`. You can also pass a full path.
The SVG is the source of truth. JSON contains the viewBox,
node centers and radii, and undirected connections by transport mode. Each connection
uses the smaller node ID in `from`. Curves and styles stay in the SVG.

Keep node circles in `Nodes`, named `node_1`, `node_2`, and so on. Use
`Edges_Taxi`, `Edges_Bus`, and `Edges_Underground` for paths with IDs
such as `yellow_1_8`, `bus_1_46`, and `underground_1_46`. Each path must
join the two named node centers within 0.01 SVG units, in either drawing
direction. Passing over another node does not add a connection.

Invalid IDs, duplicate connections, unsupported geometry, or mismatched
endpoints stop the export before replacing the JSON. The exporter reports
disconnected components and overlapping node circles as warnings.

## Browser map preview

From the project root, serve the static files over HTTP.

```powershell
python -m http.server --bind 127.0.0.1 0
```

Port `0` lets Windows choose an available port. Open the local URL Python
prints. The preview loads the node centers and connections from JSON and
the traced curves from the generated SVG.
Run the default export after editing the master to keep both files current.
The browser palette lives in `index.html`, where `--taxi`, `--bus`, and
`--underground` each control a whole layer and its legend swatch.

Scroll or pinch inside the map to zoom. You can pan beyond the artwork at
any zoom level, zoom out below 100%, and use **Reset view** to fit the full
map again. With the map focused, use **+**, **−**, the arrow keys, and **0**.

For shared colors in an Inkscape document, set a literal stroke on the group
and remove each child's explicit stroke override. Inkscape can inherit that
color even on versions that ignore CSS custom properties.
