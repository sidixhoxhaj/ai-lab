# Data formats

All paths in `screens.js` are relative to `index.html`.

## Config: `screens-map.config.json`
Keep it beside the capture scripts (not under `screens-map/`). Scripts take `--config <file> --root <project root>`; paths in it are relative to the root.

```json
{
  "output": "screens-map",
  "shots": "build/screens",
  "app": { "name": "My App", "logo": "path/to/logo.svg" },
  "theme": {
    "light": { "accent": "#5f8a00", "bg": "#f4f5f1", "card": "#ffffff", "ink": "#16190f" },
    "dark":  { "accent": "#c6f24e", "bg": "#0f120c", "card": "#1a1e15", "ink": "#eef2e6" },
    "areas": ["#5f8a00", "#e0541f"]
  },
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
    "screen_suffixes": ["Screen","Sheet"], "extra_screens": [], "max_share": 0.8,
    "frames": [ ["pageChrome", "Page frame"] ], "default_frame": "Own layout",
    "wrappers": "^(pageChrome|sheetRoot)\\b|Popup\\(\\)$"
  }
}
```
- `variants`: the order is the tooltip order. A card per `group`; a figure per variant; `mode` is `light` or `dark`. `dir` is the folder under `shots`. `label` overrides the caption. `device` (optional) names the device the variant was captured on; leave it out when the app was toured on one device.
- `variants[].pose` and `poses` (optional): `[{"id": "closed", "label": "Closed"}, {"id": "open-landscape", "label": "Open landscape"}]`, the order and labels of the Pose switch. A pose belongs to the device of the variants that name it; the device's screens are shared by its poses, each pose has its own variants and screenshot size.
- `devices` (optional): `[{"id": "phone", "label": "Phone"}, {"id": "watch", "label": "Watch"}]`, the order and labels of the Device switch. Each `variants[].device` should be listed; an unlisted one goes last with its id as label. With two or more devices the map shows one device at a time: its screens, its variant groups and appearances, its screenshot size. Screens are kept per device (the same id on two devices is two screens), and the manifest of a device's variants is read only for that device.
- `areas`: lane order; first matching `prefixes` entry wins; unmatched screens go to "Other". `color` optional (else a palette by index).
- `root_via_prefixes`: a screen opened by a control with this prefix (tab taps) has no parent.
- `scan.extra_component_files`: shared helpers outside the component roots (app-level modifiers, popup presenters).
- `scan.screen_suffixes`: names that mark a screen view; every view in `views.json` counts as one too. Keep it narrow.
- `scan.max_share` (default 0.8): a component used by more than this share of screens is left out (tokens, base wrappers). 1 keeps all.
- `scan.frames`: `[call, label]`, first match wins; list every helper that wraps a whole screen.
- `app.logo` and `app.accent` are optional.
- Tier ids are free; tier N (position in `tiers`) takes colour pair N (8 pairs, then wraps). A component not in a tier folder falls to `helper` (or the last tier).

## Theme (`theme` in the config → `assets/theme.css`)
Every colour of the page comes from `assets/theme.css`, which `screens_map.py` writes on each run; `map.css` holds no colour values. Tokens, per `light` and `dark`: `accent`, `bg` (page), `lane` (lane and panel background), `card`, `ink` (text), `muted`, `line`, `rule` (hairlines), `edge` (card borders and arrows, one colour), `dots` (canvas dots), `alert` (missing-shot dot), `unlinked` (the "?" marker), and optionally `focus` and `accent-soft`.
- Anything left out keeps the neutral default; `focus` follows `accent`; `accent-soft` is the accent blended into `bg`.
- `areas` (list, in lane order, or an object by area name) sets lane colours; without it they are spread evenly around the accent's hue, lighter in dark mode. A colour on an area in `areas[]` of the config wins over both.
- Tier colours (component chips) are a fixed, readable set of eight pairs per mode.
Fill it from the app's own palette (Phase 0) and confirm it with the user (Phase 3).

## manifest.jsonl (one per variant folder, written by the capture test)
One JSON object per line, per screen shot (not for scroll pages):
`{"n":"07","name":"library-item","from":"library","via":"library.row.0"}`
`from` is absent for the first screen of a launch; `via` is the control tapped (absent when none).
A state reached by a fresh launch names its base screen instead: `{"n":"215","name":"home-empty","stateOf":"home"}`. The map links it to `home` with a dashed line ("A state of Home"); a `stateOf` in another area is ignored.

## Shots
`<shots>/<dir>/NN-name.png`. `NN-` is stripped to give the screen id (`name`). `NN-name-scroll-K.png` are that screen's scroll pages, in order (`name-scrolled.png`, an older single page, counts as page 1); `NN-name-scroll-full.png` is a ready full-length shot and wins over pages. With Pillow the builder stitches the pages into `assets/shots/<variant>/<id>-full.png` (`scripts/stitch.py`, also a CLI); pages that do not line up, or no Pillow, are copied as `<id>-page-K.png` and shown one under another. A PNG without a manifest line is shown with no parent and listed as a warning.

## views.json (hand-kept)
`{ "screen-id": "ViewOrComponentName" }`, for every device; `"<device>:<screen-id>"` sets one device's own view and wins over the plain id. A screen missing here shows a grey "?"; a name with no entry in `ui.js` also shows "?".

## screens.js
```js
window.SCREEN_MAP = {
  date, app: {name, logo, accent}, aspect: [w, h],   // from the first PNG
  areas: [{name, color?}],                            // lane order, only areas that have screens
  variants: [{id, group, groupLabel, mode, label?}],
  screens: [{id, group, from, via, state?, shots: {variantId: "assets/shots/<variant>/<id>.png"}, view?,
             full?: {variantId: "assets/shots/<variant>/<id>-full.png"}, pages?: {variantId: [first shot, page 1, ...]}}]
  (state: true when `from` is the screen this one is a state of)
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

`screens-map.config.json` (add the `scan` block as in "Config" above):

```json
{
  "output": "screens-map",
  "shots": "build/screens",
  "app": { "name": "Example", "logo": null },
  "theme": { "light": { "accent": "#2f6bff" }, "dark": { "accent": "#7fa4ff" } },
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
