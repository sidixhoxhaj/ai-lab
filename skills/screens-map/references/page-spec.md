# Page spec

Every behaviour and design decision of the page, as rules. The templates implement all of them; change the page only to follow this.

## Screen flow
- One lane per area, in the configured order. A lane is a card floating on the canvas with a heading (area name) and a pill with its screen count.
- Layout inside a lane: each first screen (no parent in the lane) starts a row. A screen that opens exactly one screen continues INLINE in the same row, joined by a straight horizontal arrow; a run that reaches the lane's width wraps onto a new row at the left (the arrow goes down from the last card and into the top middle of the next). The layout is redone when the window is resized. A screen that opens several puts ALL of them together in ONE new row below it, starting directly under it; arrows go down from the bottom of the parent card, along a bar, and into the TOP MIDDLE of each child. In that row, states come first, then screens that open nothing, then those that run on; a row that would pass the lane's width carries on in another row.
- A state of a screen (`state: true`) hangs off it like a child, with a dashed arrow; its tooltip says "A state of X" and the left key reads "State of".
- Cards: all the same height (the name always takes two lines, longer names are clamped to 2); card border and arrows share ONE colour; arrows touch the cards at both ends; arrowheads are larger than default. A card shows a thumbnail with a phone-like radius and the name.
- A red notification-style dot on the card's top-right corner when any variant's shot is missing (title lists which). A grey "?" on the top-left when the screen is not in `views.json`.
- Squircle corners via `corner-shape: squircle` (radii grow to compensate) with round fallback. Dotted canvas background, floating lanes with soft shadows. Light and dark via CSS tokens; thumbnails follow the Screens switches (group and appearance; see the filter bar).
- Lane colour (a palette by index, or `areas[].color`) lights the arrows around the selected card.

## Tooltip (not a modal)
- Opens beside the clicked card (right, else left; over it without an arrow if the window is too narrow) with a small arrow; follows the card while scrolling and resizing.
- Header: "<Area> · <Screen>" and a round close button. Then "Opened from <parent> (<control>)" or "First screen of this area".
- "Built from" row: the view name (monospace), its frame label, then non-clickable tier-coloured labels for the components it uses, in code order. A line "Missing: <variants>" with a red dot when shots are missing.
- ONE row of cards: one card per variant group (its label as heading; Light | Dark figures with small caps captions; a dashed red "Not captured" slot for a missing shot) plus a **Layout** card: a phone skeleton exactly as tall as the screenshots, a frame band at the top (frame name, wrapper/modifier names as small tags below), then one block per component in on-screen order (read from the code), tier-coloured. When the screen uses no shared components the blocks are its own view and parts, dashed outlines, with the note "No shared components: the screen's own views". Footnote "Order read from the code". A screen not linked to a view says so.
- The screenshots' height shrinks so all phones fit the window's width.
- On the map, a card whose shown screenshot has a full-length shot or scroll pages carries a small "Full length" pill in the lane colour at the bottom of its thumbnail (a label, not a button: the card is the button).
- Under a screenshot with a full-length shot or scroll pages, a small "Full length" pill button; a click on that screenshot does the same. It opens a modal `<dialog>` (the only modal): title "<Screen> · <group> <appearance>", a round close button, and the stitched image at full width in a scrolling body (wider for landscape shots), or the pages one under another with a gap. Esc, the close button or a click on the backdrop closes it and returns to the tooltip; it scrolls even though the page behind is blocked.
- Navigation at the bottom with no borders or backgrounds: "<- Opened from X" far left, "Opens Y ->" far right (square key icons; "N screens" when several; disabled when none). When the screen opens several, a picker list appears above the navigation: up/down arrows or a number to choose, Enter or right to go, Esc or left to close the picker.
- Keys: Left = go to the parent, Right = go to the child (or open the picker), Esc closes the tooltip (or clears the component filter), numbers pick in the picker. Moving to a connected screen scrolls its card into view and re-opens the tooltip there.
- Page scroll (wheel, touch, space/page/arrow keys) is blocked while the tooltip is open; the picker list and the full-length dialog still scroll. Clicking outside closes it.

## Component filter (main page, not in the tooltip)
- A card under the header with the title "Components", tier tabs as a segmented control with counts, and chips that WRAP onto new rows: pill with a tier-coloured dot, the name, a count badge. Most used first.
- Selected chip fills with its tier colour; a chip no screen uses is dashed. A status "<Name>: N screens" with a Clear button appears in the tab row. Screens not using the component dim. Clicking a chip does NOT scroll the page.
- Search ("Find a screen") dims non-matching cards and scrolls the first hit into view.

## Header
- Logo (optional) and app name, "Screen Map" in muted text; a size slider (thumbnail width, default sits at about 30% of its range) and the search box. Header is sticky but ONLY this top row: transparent on the dotted canvas at the top; once scrolled it turns white with a bottom shadow and shows "› <current area>" after the title. The filter card scrolls away.

## Page behaviour
- Two separate light/dark controls. The **page** has a sun/moon button at the top that sets `data-theme` on `<html>` (overriding the system); its choice is the only thing saved (`localStorage` key `screens-map-theme`); with none saved it follows the system. The **screenshots** have "Screens" switches on the right of the Components card's tab row: one button per variant group (its `groupLabel`, for example "iOS 26+ | iOS 18"), then "Light | Dark". They change only which variant the cards show (a missing shot falls back to the same group's other appearance, then the same appearance in another group, then any); the group starts at the first one, the appearance at the system setting, and neither is saved. The group switch is hidden with only one group, the appearance switch with only one appearance, and the whole "Screens" label when both are; with no component scan the card keeps only these switches. The tooltip still shows every variant.
- No other `localStorage`, `sessionStorage` or cookies.
- The page always opens at the top: `history.scrollRestoration = "manual"`; a hash that is not a screen id is dropped. `#screen-id` opens that screen's tooltip.
- `screens.js` missing: a one-line hint instead of the map.
- **Devices** (only with two or more in `screens.js`): a Device switch in the header, one button per device, the chosen one in the accent colour. It sits above every other filter: it reloads the page with `?device=<id>`, and the map, the Components counts, the Screens switches and the tooltip show only that device's screens and variants, at that device's screenshot size. With no `?device` the first device shows. `index.html?device=<id>#<screen-id>` opens a screen on a device.
- **Poses** (only when the chosen device has two or more): a Pose switch right of the Device switch, quieter (the selected button in the card colour, not the accent). It reloads with `?pose=<id>` (switching device drops it); the device's screens stay, the variants, the Screens switches, the tooltip and the screenshot size follow the pose. With no `?pose` the first pose shows.
