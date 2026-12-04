# Data formats

All paths in `screens.js` are relative to `index.html`.

## Config: `screens-map.config.json`
Keep it beside the capture scripts (not under `screens-map/`). Scripts take `--config <file> --root <project root>`; paths in it are relative to the root.

```json
{
  "output": "screens-map",
  "shots": "build/screens",
  "app": { "name": "My App", "logo": "path/to/logo.svg", "accent": "#5f8a00" },
  "variants": [
    { "id": "new-light", "group": "new", "groupLabel": "iOS 26+", "mode": "light", "dir": "new/light" },
    { "id": "new-dark",  "group": "new", "groupLabel": "iOS 26+", "mode": "dark",  "dir": "new/dark" }
  ],
  "areas": [ { "name": "Home", "prefixes": ["home"], "color": "#3b7bd6" } ],
  "root_via_prefixes": ["tab."],
  "scan": {
    "adapter": "swiftui | compose | react | flutter",
    "source_roots": ["App"],
    "component_roots": [ { "path": "Packages/UI/Sources", "tier_by_folder": {"Atoms":"atom"}, "default_tier": "helper", "exclude_folders": ["Gallery"] } ],
    "extra_component_files": [ { "path": "App/Shell/Popups.swift", "tier": "helper" } ],
    "tiers": [ {"id":"atom","label":"Atoms"}, {"id":"modifier","label":"Modifiers"}, {"id":"helper","label":"Helpers"} ],
    "modifier_tier": "modifier",
    "ignore_components": ["body()"],
    "screen_suffixes": ["Screen","Sheet"], "extra_screens": [],
    "frames": [ ["pageChrome", "Page frame"] ], "default_frame": "Own layout",
    "wrappers": "^(pageChrome|sheetRoot)\\b|Popup\\(\\)$"
  }
}
```
- `variants`: the order is the tooltip order. A card per `group`; a figure per variant; `mode` is `light` or `dark` (the thumbnail follows the page's scheme). `dir` is the folder under `shots`. `label` overrides the caption.
- `areas`: lane order; first matching `prefixes` entry wins; unmatched screens go to "Other". `color` optional (else a palette by index).
- `root_via_prefixes`: a screen opened by a control with this prefix (tab taps) has no parent.
- `app.logo` and `app.accent` are optional.
- Tier ids are free; tier N (position in `tiers`) takes colour pair N (8 pairs, then wraps). A component not in a tier folder falls to `helper` (or the last tier).

## manifest.jsonl (one per variant folder, written by the capture test)
One JSON object per line, per screen shot (not for `-scrolled` copies):
`{"n":"07","name":"library-item","from":"library","via":"library.row.0"}`
`from` is absent for the first screen of a launch; `via` is the control tapped (absent when none).

## Shots
`<shots>/<dir>/NN-name.png`. `NN-` is stripped to give the screen id (`name`); `name-scrolled.png` is ignored by the map.

## views.json (hand-kept)
`{ "screen-id": "ViewOrComponentName" }`. A screen missing here shows a grey "?"; a name with no entry in `ui.js` also shows "?".

## screens.js
```js
window.SCREEN_MAP = {
  date, app: {name, logo, accent}, aspect: [w, h],   // from the first PNG
  areas: [{name, color?}],                            // lane order, only areas that have screens
  variants: [{id, group, groupLabel, mode, label?}],
  screens: [{id, group, from, via, shots: {variantId: "assets/shots/<variant>/<id>.png"}, view?}]
  (byte-identical screenshots are stored once, as "assets/shots/shared/<hash>.png", and every screen that has it points there)
};
```
## ui.js
```js
window.UI_MAP = {
  date, tiers: [{id, label}], wrappers: "<JS regex source>" | null,
  components: { Name: {tier, file} },        // "name()" for modifiers / extension functions
  views: { ViewName: {file, frame, uses: [component names in code order], parts: [own sub-views]} }
};
```
`wrappers`: component names matching this are shown as small tags in the frame band, not as blocks.

## Worked example (reference only)

A small iOS app with three areas, mapped on its newest and its minimum supported OS, each in light and dark. Use it to see how the pieces fit; write the real values from the project and the user's answers.

`screens-map.config.json` (the `scan` block is in "Component scan" above):

```json
{
  "output": "screens-map",
  "shots": "build/screens",
  "app": { "name": "Example", "logo": null, "accent": null },
  "variants": [
    { "id": "latest-light",  "group": "latest",  "groupLabel": "iOS 26+", "mode": "light", "dir": "latest/light" },
    { "id": "latest-dark",   "group": "latest",  "groupLabel": "iOS 26+", "mode": "dark",  "dir": "latest/dark" },
    { "id": "minimum-light", "group": "minimum", "groupLabel": "iOS 18",  "mode": "light", "dir": "minimum/light" },
    { "id": "minimum-dark",  "group": "minimum", "groupLabel": "iOS 18",  "mode": "dark",  "dir": "minimum/dark" }
  ],
  "areas": [
    { "name": "Home", "prefixes": ["home"] },
    { "name": "Library", "prefixes": ["library"] },
    { "name": "Settings", "prefixes": ["settings"] }
  ],
  "root_via_prefixes": ["tab."]
}
```

A variant is one OS version in one appearance. `group` puts light and dark side by side in one tooltip card, titled `groupLabel`.

`build/screens/latest/light/manifest.jsonl` (one line per shot, written by the tour):

```
{"n": "01", "name": "home"}
{"from": "home", "n": "02", "name": "home-search", "via": "home.search"}
{"n": "03", "name": "library", "via": "tab.library"}
```

`screens-map/views.json` (kept by hand: screen id to the view that draws it):

```json
{ "home": "HomeScreen", "home-search": "SearchSheet", "library": "LibraryScreen" }
```

Result:

```
screens-map/
  index.html
  views.json
  assets/
    map.js  map.css  screens.js  ui.js
    shots/latest-light/home.png  shots/minimum-dark/home.png  ...
```
