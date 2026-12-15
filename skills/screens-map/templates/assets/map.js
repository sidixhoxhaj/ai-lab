// Screen Map: a screen flow of every screen the capture tour reached.
// One lane per area. In a lane the flow runs left to right: a screen, an arrow, the screen it opens. A run of
// screens is one straight row; where a screen opens several, the flow branches downwards.
// Click a screen for a tooltip with its screenshots (one card per variant group, Light | Dark) and a Layout card.
// Data: screens.js (window.SCREEN_MAP, written by scripts/screens_map.py) and ui.js (window.UI_MAP, written by
// scripts/ui_scan.py: each screen's view, its frame and the components it uses). Everything app-specific
// (name, areas, variants, tiers, wrappers) comes from those two files; see references/data-formats.md.
(() => {
  const data = window.SCREEN_MAP;
  const $ = (id) => document.getElementById(id);
  if (!data) {
    $("lanes").textContent = "No assets/screens.js yet. Run the capture tour, then scripts/screens_map.py.";
    return;
  }
  const UI = window.UI_MAP || { components: {}, views: {} };
  const app = data.app || {};
  // Tiers, in tab order, from ui.js: [{id, label}]. Tier N takes colour pair N of the page's palette.
  const TIERS = (UI.tiers && UI.tiers.length ? UI.tiers : [{ id: "component", label: "Components" }]).map((t) => [t.id, t.label]);
  const tierIndex = (id) => Math.max(0, TIERS.findIndex(([t]) => t === id)) % 8;
  const tierOf = (name) => UI.components[name]?.tier || (TIERS.some(([t]) => t === "helper") ? "helper" : TIERS[TIERS.length - 1][0]);
  // Lanes, in order, from screens.js: [{name, color?}]. Lane colours come from the page's palette unless a colour is given.
  const AREAS = (data.areas || []).map((a) => (typeof a === "string" ? { name: a } : a));
  // Devices: [{id, label, aspect}], only when the tour covered several (a phone, a tablet, a watch, a TV, a car...).
  // Each device is its own map: the Device switch in the header reloads the page with ?device=<id>, and only that
  // device's screens and variants are shown. With one device or none, there is no switch.
  const DEVICES = data.devices || [];
  const askedDevice = new URLSearchParams(location.search).get("device");
  const DEVICE = DEVICES.find((d) => d.id === askedDevice) || DEVICES[0] || null;
  const onDevice = (x) => !DEVICE || !x.device || x.device === DEVICE.id;
  const SCREENS = data.screens.filter(onDevice);
  // Poses: [{id, label, device, aspect}], a device's postures and orientations (closed, open portrait, open landscape).
  // Under the Device switch, a Pose switch reloads with ?pose=<id>; the device's screens stay, the variants and the
  // screenshot size follow the pose. With one pose or none on the device, there is no switch.
  const POSES = (data.poses || []).filter(onDevice);
  const askedPose = new URLSearchParams(location.search).get("pose");
  const POSE = POSES.find((p) => p.id === askedPose) || POSES[0] || null;
  const onPose = (x) => !POSE || !x.pose || x.pose === POSE.id;
  // Variants: [{id, group, groupLabel, mode, label?, device?, pose?}]. A tooltip card per group, a figure per variant.
  const VARIANTS = (data.variants || []).filter((v) => onDevice(v) && onPose(v));
  const GROUPS = [...new Map(VARIANTS.map((v) => [v.group, v.groupLabel || v.group])).entries()];
  const cap = (v) => v.label || v.mode.replace(/^\w/, (c) => c.toUpperCase());
  const vname = (v) => (GROUPS.length > 1 ? `${v.groupLabel || v.group} ` : "") + cap(v);
  const label = (id) => id.replace(/-/g, " ").replace(/^\w/, (c) => c.toUpperCase());
  const CARD_PAD = 8, COL_GAP = 40, BRANCH_GAP = 48;
  const SIZE = POSE?.aspect || DEVICE?.aspect || data.aspect;
  const ASPECT = SIZE ? SIZE[1] / SIZE[0] : 2.17;
  const WRAPPERS = UI.wrappers ? new RegExp(UI.wrappers) : null;
  document.documentElement.style.setProperty("--aspect", String(1 / ASPECT));
  document.documentElement.style.setProperty("--shot-k", String(1 / ((VARIANTS.length + 1) * (1 / ASPECT))));
  // Header: logo, name, page title.
  document.title = `${app.name ? app.name + " " : ""}Screen Map`;
  $("app-name").textContent = app.name || "";
  const logo = $("logo");
  if (app.logo) logo.src = app.logo; else logo.hidden = true;
  const dark = matchMedia("(prefers-color-scheme: dark)");

  function reloadSwitch(el, items, current, param) {
    el.replaceChildren(...items.map((d) => {
      const b = document.createElement("button");
      Object.assign(b, { type: "button", textContent: d.label || d.id });
      b.setAttribute("role", "radio");
      b.setAttribute("aria-checked", String(d === current));
      b.addEventListener("click", () => {
        if (d === current) return;
        const q = new URLSearchParams(location.search);
        q.set(param, d.id);
        if (param === "device") q.delete("pose");
        location.href = location.pathname + "?" + q.toString();
      });
      return b;
    }));
    el.hidden = false;
  }
  if (DEVICES.length > 1) reloadSwitch($("device"), DEVICES, DEVICE, "device");
  if (POSES.length > 1) reloadSwitch($("pose"), POSES, POSE, "pose");

  const ids = new Set(SCREENS.map((s) => s.id));
  const screens = SCREENS.map((s) => ({
    ...s,
    parent: s.from && ids.has(s.from) ? s.from : null,
    // The area's name is on the lane, so "settings-units" reads "Units" in the Settings lane.
    title: label(s.id.replace(new RegExp("^" + s.group.toLowerCase().replace(/[^a-z0-9]+/g, "-") + "-"), "")) || label(s.id),
  }));
  const byId = Object.fromEntries(screens.map((s) => [s.id, s]));
  // The view each screen is, and which screens use each component.
  const users = {};
  for (const s of screens) {
    s.ui = s.view ? UI.views[s.view] : null;
    for (const n of s.ui ? s.ui.uses : []) (users[n] ||= []).push(s);
  }
  let active = null;
  const kids = {};
  for (const s of screens) if (s.parent) (kids[s.parent] ||= []).push(s.id);
  const areas = AREAS.filter((a) => screens.some((s) => s.group === a.name));
  // A screen whose area is not in the list still gets a lane, after the listed ones.
  for (const g of new Set(screens.map((s) => s.group))) if (!areas.some((a) => a.name === g)) areas.push({ name: g });
  let current = null;

  // The lanes, each with its screens as buttons and an SVG layer for the arrows.
  const lanes = $("lanes");
  for (const [ai, areaDef] of areas.entries()) {
    const area = areaDef.name;
    const list = screens.filter((s) => s.group === area);
    const lane = document.createElement("section");
    lane.className = "lane";
    lane.style.setProperty("--c", areaDef.color || `var(--a${ai % 10})`);
    lane.innerHTML = `<div class="lane-head"><h2>${area}</h2><span class="sub">${list.length} screen${list.length === 1 ? "" : "s"}</span></div>`;
    const flow = document.createElement("div");
    flow.className = "flow";
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.innerHTML = `<defs><marker id="arrow-${ai}" viewBox="0 0 12 12" refX="12" refY="6" markerUnits="userSpaceOnUse" markerWidth="13" markerHeight="13" orient="auto"><path d="M0,0 L12,6 L0,12 z"/></marker></defs>`;
    flow.appendChild(svg);
    for (const s of list) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "screen";
      b.setAttribute("aria-label", `${area}: ${s.title}`);
      const shot = document.createElement("div");
      shot.className = "shot";
      s.img = document.createElement("img");
      s.img.loading = "lazy"; s.img.alt = "";
      shot.appendChild(s.img);
      s.badge = document.createElement("span");
      s.badge.className = "long"; s.badge.textContent = "Full length"; s.badge.hidden = true;
      shot.appendChild(s.badge);
      const name = document.createElement("span");
      name.className = "name"; name.textContent = s.title;
      // A red dot, like a notification badge, when any of the four screenshots is missing.
      s.missing = VARIANTS.filter((v) => !s.shots[v.id]).map(vname);
      if (s.missing.length) {
        const dot = document.createElement("span");
        dot.className = "dot"; dot.title = "Missing: " + s.missing.join(", ");
        b.appendChild(dot);
        b.setAttribute("aria-label", `${area}: ${s.title}, ${s.missing.length} screenshot${s.missing.length === 1 ? "" : "s"} missing`);
      }
      if (!s.ui) {
        const q = document.createElement("span");
        q.className = "unlinked"; q.textContent = "?"; q.title = "Not linked to a view yet";
        b.appendChild(q);
        b.setAttribute("aria-label", b.getAttribute("aria-label") + ", not linked to a view");
      }
      b.append(shot, name);
      b.addEventListener("click", (e) => { e.stopPropagation(); current === s ? close() : open(s); });
      s.el = b; s.svg = svg; s.lane = lane;
      flow.appendChild(b);
    }
    lane.appendChild(flow);
    lane.addEventListener("scroll", placeTip, { passive: true });
    lanes.appendChild(lane);
    Object.assign(lane, { flow, svg, list, area, ai });
  }

  // The cards show one variant's screenshots, chosen with the Screens switches in the Components card: the variant
  // group (for example the OS version) and the appearance. Appearance starts at the system's setting, the group at the
  // first one; neither is saved. A missing shot falls back to the same group's other appearance, then the same
  // appearance in another group, then whichever exists.
  let shotMode = dark.matches ? "dark" : "light";
  let shotGroup = GROUPS.length ? GROUPS[0][0] : null;
  function thumbs() {
    for (const b of document.querySelectorAll("#shots-appearance button")) b.setAttribute("aria-checked", String(b.dataset.mode === shotMode));
    for (const b of document.querySelectorAll("#shots-group button")) b.setAttribute("aria-checked", String(b.dataset.group === shotGroup));
    const rank = (v) => (v.group === shotGroup ? 0 : 2) + (v.mode === shotMode ? 0 : 1);
    const order = [...VARIANTS].sort((a, b) => rank(a) - rank(b)).map((v) => v.id);
    for (const s of screens) {
      const v = order.find((k) => s.shots[k]);
      if (v) s.img.src = s.shots[v]; else s.img.parentElement.classList.add("none");
      s.badge.hidden = !(v && (s.full?.[v] || s.pages?.[v]));
    }
  }

  // Layout per lane. Each first screen starts a row. A run of screens (each opening just the next) carries on in the
  // same row, and wraps onto a new row at the left when it reaches the lane's width. When a screen opens several,
  // they all go together in one new row below it, starting under it (moved left as far as needed to fit).
  function layout() {
    const thumb = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--thumb"));
    // A screen's card: the thumbnail plus the card's padding on each side.
    const cardW = thumb + 2 * CARD_PAD, colW = cardW + COL_GAP;
    for (const lane of document.querySelectorAll(".lane")) {
      const rowH = Math.max(...lane.list.map((s) => s.el.offsetHeight)) + BRANCH_GAP;
      let rows = 0, maxCol = 0;
      // The columns that fit in the lane without scrolling sideways (at least two).
      const fit = Math.max(2, Math.floor((lane.clientWidth - 2 * 16 - 14 + COL_GAP) / colW));
      // Places a screen and whatever runs on from it in its row; returns the last column used on that row.
      const inline = (s, row, col) => {
        s.row = row; s.col = col; maxCol = Math.max(maxCol, col);
        const ch = (kids[s.id] || []).map((id) => byId[id]);
        if (ch.length === 1) return col + 1 < fit ? inline(ch[0], row, col + 1) : (inline(ch[0], rows++, 0), col);
        if (ch.length > 1) {
          // States first, then screens that open nothing, then the ones that run on, so the long runs come last.
          const weight = (k) => (k.state ? 0 : kids[k.id] ? 2 : 1);
          ch.sort((x, y) => weight(x) - weight(y));
          let below = rows++;
          let c = Math.max(0, Math.min(col, fit - ch.length));
          for (const k of ch) {
            if (c >= fit) { below = rows++; c = 0; }  // no room left on this row: the rest go on a new one
            c = inline(k, below, c) + 1;
          }
        }
        return col;
      };
      for (const s of lane.list) if (!s.parent) inline(s, rows++, 0);
      for (const s of lane.list) {
        s.x = s.col * colW + 14; s.y = s.row * rowH;
        s.el.style.left = s.x + "px"; s.el.style.top = s.y + "px";
      }
      lane.flow.style.width = (maxCol + 1) * colW - COL_GAP + "px";
      lane.flow.style.height = rows * rowH - BRANCH_GAP + "px";
      // Arrows touch the cards at both ends, so they read as part of them. Along a row, straight from one screen to the next. Into a row below: down from under the parent's
      // name to a bar just above that row, along it, and down into the top middle of each screen.
      const midY = CARD_PAD + thumb * ASPECT / 2, r = 8;
      const edges = lane.list.filter((s) => s.parent).map((s) => {
        const p = byId[s.parent];
        let d;
        if (p.row === s.row) {
          d = `M${p.x + cardW},${p.y + midY} H${s.x}`;
        } else {
          const x1 = p.x + cardW / 2, y1 = p.y + p.el.offsetHeight, x2 = s.x + cardW / 2, y2 = s.y;
          const bar = s.y - BRANCH_GAP / 2;
          d = x1 === x2 ? `M${x1},${y1} V${y2}`
            : `M${x1},${y1} V${bar - r} Q${x1},${bar} ${x1 + r},${bar} H${x2 - r} Q${x2},${bar} ${x2},${bar + r} V${y2}`;
        }
        return `<path class="edge${s.state ? " state" : ""}" data-from="${p.id}" data-to="${s.id}" d="${d}" marker-end="url(#arrow-${lane.ai})"/>`;
      });
      lane.svg.querySelectorAll(".edge").forEach((e) => e.remove());
      lane.svg.insertAdjacentHTML("beforeend", edges.join(""));
    }
    placeTip();
  }

  // Tooltip beside the clicked screen, with its four screenshots in two rows.
  const tip = $("tip");
  // The whole length of a scrolled screen: one stitched image, or its scroll pages one under another.
  const full = $("full");
  function openFull(title, srcs, paged) {
    $("full-title").textContent = title;
    full.classList.toggle("wide", ASPECT < 1);
    full.classList.toggle("paged", paged);
    $("full-body").replaceChildren(...srcs.map((src, i) => {
      const img = document.createElement("img");
      img.src = src; img.alt = paged ? `${title}, page ${i + 1} of ${srcs.length}` : `${title}, full length`;
      return img;
    }));
    full.showModal();
    $("full-body").scrollTop = 0;
  }
  $("full-close").addEventListener("click", () => full.close());
  full.addEventListener("click", (e) => { if (e.target === full) full.close(); });
  full.addEventListener("keydown", (e) => e.stopPropagation());
  // The full-length boxes in a tooltip scroll together, each to the same share of its own length (the shots differ in
  // length per OS and appearance), so the same part of the screen shows in all of them.
  let syncing = null;
  function syncLong(from) {
    if (syncing && syncing !== from) return;
    syncing = from;
    const range = from.scrollHeight - from.clientHeight;
    const share = range > 0 ? from.scrollTop / range : 0;
    for (const box of document.querySelectorAll("#tip .longbox")) {
      if (box !== from) box.scrollTop = share * (box.scrollHeight - box.clientHeight);
    }
    requestAnimationFrame(() => { if (syncing === from) syncing = null; });
  }

  function open(s) {
    if (current) current.el.classList.remove("sel");
    current = s; s.el.classList.add("sel");
    $("tip-title").textContent = `${s.group} · ${s.title}`;
    $("tip-from").textContent = s.parent
      ? (s.state ? `A state of ${byId[s.parent].title}` : `Opened from ${byId[s.parent].title}${s.via ? ` (${s.via})` : ""}`)
      : "First screen of this area";
    const miss = $("tip-missing");
    miss.hidden = !s.missing.length;
    miss.textContent = "Missing: " + s.missing.join(", ");
    renderBuilt(s);
    // One row: a card per variant group (each with its variants, e.g. Light and Dark), then the Layout card.
    const grid = $("tip-grid");
    grid.replaceChildren();
    const phone = layoutCard(s);
    for (const [gid, title] of GROUPS) {
      const group = document.createElement("section");
      group.className = "os";
      const head = document.createElement("h3");
      head.textContent = title;
      const pair = document.createElement("div");
      pair.className = "pair";
      for (const v of VARIANTS.filter((x) => x.group === gid)) {
        const caption = cap(v);
        const fig = document.createElement("figure");
        const fc = document.createElement("figcaption");
        fc.textContent = caption;
        fig.appendChild(fc);
        if (s.shots[v.id]) {
          const long = s.full?.[v.id] ? [s.full[v.id]] : s.pages?.[v.id];
          const img = document.createElement("img");
          img.src = long ? long[0] : s.shots[v.id]; img.alt = `${s.title}, ${title} ${caption}`;
          img.addEventListener("load", placeTip);
          if (long) {
            const box = document.createElement("div");
            box.className = "longbox" + (s.full?.[v.id] ? "" : " paged");
            box.tabIndex = 0;
            box.setAttribute("aria-label", `${s.title}, ${title} ${caption}, full length: scroll to see all of it`);
            box.append(img, ...long.slice(1).map((src) => Object.assign(document.createElement("img"), { src, alt: "" })));
            box.addEventListener("scroll", () => syncLong(box), { passive: true });
            fig.appendChild(box);
          } else {
            fig.appendChild(img);
          }
          if (long) {
            const b = document.createElement("button");
            b.type = "button"; b.className = "fullbtn";
            b.textContent = "Full length";
            b.setAttribute("aria-label", `${s.title}, ${title} ${caption}: full length`);
            const show = (e) => { e.stopPropagation(); openFull(`${s.title} · ${title} ${caption}`, long, !s.full?.[v.id]); };
            b.addEventListener("click", show);
            img.classList.add("haslong");
            img.addEventListener("click", show);
            fig.appendChild(b);
          }
        } else {
          const none = document.createElement("div");
          none.className = "none";
          none.innerHTML = `<span class="dot" aria-hidden="true"></span>Not captured`;
          fig.appendChild(none);
        }
        pair.appendChild(fig);
      }
      group.append(head, pair);
      grid.appendChild(group);
    }
    grid.appendChild(phone);
    for (const e of document.querySelectorAll(".edge")) e.classList.toggle("hot", e.dataset.from === s.id || e.dataset.to === s.id);
    // Navigation at the bottom: back to the screen that opened this one (←), on to what it opens (→). Both are buttons
    // as well as key hints; one with nowhere to go is shown greyed out.
    const next = (kids[s.id] || []).map((id) => byId[id]);
    const nav = (key, label, hint, action) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "navkey"; b.disabled = !action;
      b.innerHTML = `${key === "←" ? `<kbd>←</kbd>` : ""}<span><small>${hint}</small>${label}</span>${key === "→" ? `<kbd>→</kbd>` : ""}`;
      if (action) b.addEventListener("click", (e) => { e.stopPropagation(); action(); });
      return b;
    };
    $("tip-keys").replaceChildren(
      nav("←", s.parent ? byId[s.parent].title : "First screen", s.state ? "State of" : "Opened from", s.parent ? () => go(byId[s.parent]) : null),
      nav("→", next.length === 1 ? next[0].title : next.length ? `${next.length} screens` : "Nothing further", "Opens",
        next.length === 1 ? () => go(next[0]) : next.length ? () => showPick(next) : null));
    hidePick();
    tip.hidden = false;
    placeTip();
  }
  // The Layout card: a phone skeleton as tall as the screenshots. The frame is a band at the top, then a block per component
  // in the order they first appear in the view's code. Modifiers that wrap the whole page or present a popup aren't
  // drawn on screen, so they go in the band as small tags instead of blocks.
  function layoutCard(s) {
    const card = document.createElement("section");
    card.className = "os layout";
    const head = document.createElement("h3"); head.textContent = "Layout";
    const pair = document.createElement("div"); pair.className = "pair";
    const fig = document.createElement("figure");
    const cap = document.createElement("figcaption"); cap.textContent = "Top to bottom";
    const phone = document.createElement("div"); phone.className = "phone";
    if (s.ui) {
      const band = document.createElement("div"); band.className = "band";
      const title = document.createElement("b"); title.textContent = s.ui.frame;
      const isWrap = (name) => !!WRAPPERS && WRAPPERS.test(name);
      const wraps = s.ui.uses.filter(isWrap), shown = s.ui.uses.filter((name) => !isWrap(name));
      const tags = document.createElement("span"); tags.className = "wraps"; tags.textContent = wraps.join(" · ");
      band.append(title, tags);
      // With no shared components on screen, the blocks are the screen's own view and the views inside it, by name.
      const own = !shown.length;
      const blocks = own ? [s.view, ...(s.ui.parts || [])] : shown;
      const n = blocks.length, fs = n > 22 ? 7 : n > 14 ? 8 : 9;
      phone.append(band, ...blocks.map((name) => {
        const b = document.createElement("div");
        b.className = `blk ${own ? "local" : ""}`; b.dataset.t = tierIndex(tierOf(name)); b.textContent = name; b.title = name; b.style.fontSize = fs + "px";
        return b;
      }));
      if (own) { const e = document.createElement("p"); e.className = "own-note"; e.textContent = "No shared components: the screen's own views"; phone.appendChild(e); }
    } else {
      const e = document.createElement("div"); e.className = "empty"; e.textContent = "Not linked to a view yet"; phone.appendChild(e);
    }
    fig.append(cap, phone); pair.appendChild(fig);
    const note = document.createElement("p"); note.className = "note"; note.textContent = "Order read from the code";
    card.append(head, pair, note);
    return card;
  }
  // "Built from": the view type, its frame and its component chips, coloured by tier.
  function chip(name, count) {
    const c = UI.components[name];
    const b = document.createElement("button");
    b.type = "button"; b.className = `chip${active === name ? " sel" : ""}${count === 0 ? " zero" : ""}`; b.dataset.t = tierIndex(tierOf(name));
    b.dataset.name = name; b.title = c ? c.file : name;
    b.textContent = name;
    if (count !== undefined) { const n = document.createElement("small"); n.textContent = count; b.appendChild(n); }
    b.addEventListener("click", (e) => { e.stopPropagation(); setActive(active === name ? null : name); });
    return b;
  }
  function tag(name) {
    const span = document.createElement("span");
    span.className = "chip"; span.dataset.t = tierIndex(tierOf(name)); span.textContent = name;
    return span;
  }
  function renderBuilt(s) {
    const box = $("tip-built");
    box.replaceChildren();
    if (!s.ui) {
      const none = document.createElement("span");
      none.className = "none"; none.textContent = "Not linked to a view yet";
      return box.appendChild(none);
    }
    const label = document.createElement("span"); label.textContent = "Built from";
    const view = document.createElement("span"); view.className = "view"; view.textContent = s.view; view.title = s.ui.file;
    const frame = document.createElement("span"); frame.className = "frame"; frame.textContent = s.ui.frame;
    box.append(label, view, frame, ...s.ui.uses.map((n) => tag(n)));
  }
  function refreshChips() {
    for (const b of document.querySelectorAll(".chip")) b.classList.toggle("sel", b.dataset.name === active);
  }

  // Lights the screens that use a component and dims the rest; null clears it.
  function setActive(name) {
    active = name;
    refreshDim();
    refreshChips();
    const list = name ? users[name] || [] : [];
    if (name && UI.components[name] && tierOf(name) !== tier) { tier = tierOf(name); buildBar(); }
    $("status").hidden = !name;
    $("status-text").textContent = name ? `${name}: ${list.length} screen${list.length === 1 ? "" : "s"}` : "";
  }
  function refreshDim() {
    for (const s of screens) s.el.classList.toggle("dim", (!!query && !hits.includes(s)) || (!!active && !(s.ui && s.ui.uses.includes(active))));
  }
  $("status-clear").addEventListener("click", () => setActive(null));

  // The filter bar: a tab per tier with its count, then that tier's chips, most used first.
  let tier = TIERS[0][0];
  const names = (t) => Object.keys(UI.components).filter((n) => tierOf(n) === t)
    .sort((a, b) => (users[b]?.length || 0) - (users[a]?.length || 0) || a.localeCompare(b));
  function buildBar() {
    $("tabs").replaceChildren(...TIERS.map(([t, title]) => {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.setAttribute("aria-selected", String(t === tier));
      b.innerHTML = `${title}<small>${names(t).length}</small>`;
      b.addEventListener("click", () => { tier = t; buildBar(); });
      return b;
    }));
    $("bar-chips").replaceChildren(...names(tier).map((n) => chip(n, users[n]?.length || 0)));
  }
  // No component scan yet (no ui.js, or nothing found): the Components card stays hidden.
  // No component scan yet: the card keeps only the Screens switch, and hides when that is hidden too.
  if (Object.keys(UI.components || {}).length) buildBar();
  else {
    for (const el of [document.querySelector(".filter-title"), $("tabs"), $("bar-chips")]) el.hidden = true;
    const switchHidden = () => $("shots-mode-wrap").hidden;
    queueMicrotask(() => { if (switchHidden()) document.querySelector(".filter-wrap").hidden = true; });
  }

  // Goes to a connected screen: scrolls its card into view and opens its tooltip there.
  function go(s) {
    s.el.scrollIntoView({ block: "nearest", inline: "center", behavior: "smooth" });
    open(s);
    // The scroll moves the card; keep the tooltip beside it while it settles.
    let frames = 30;
    const follow = () => { placeTip(); if (frames-- > 0) requestAnimationFrame(follow); };
    requestAnimationFrame(follow);
  }

  // The picker for → when a screen opens several: arrow keys or a number to choose, Enter to go, Esc to close it.
  const pick = $("pick");
  let choices = [], chosen = 0;
  function showPick(list) {
    choices = list; chosen = 0;
    pick.replaceChildren(...list.map((c, i) => {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "option");
      b.innerHTML = `<span class="n">${i + 1}</span><img alt="" src="${c.img.src}"><span>${c.title}</span>`;
      b.addEventListener("click", (e) => { e.stopPropagation(); go(c); });
      b.addEventListener("mouseenter", () => { chosen = i; markPick(); });
      return b;
    }));
    pick.hidden = false;
    markPick();
  }
  function markPick() {
    [...pick.children].forEach((b, i) => b.setAttribute("aria-selected", String(i === chosen)));
    pick.children[chosen]?.scrollIntoView({ block: "nearest" });
  }
  function hidePick() { pick.hidden = true; choices = []; }
  addEventListener("keydown", (e) => {
    if (!current || tip.hidden || e.target.closest?.("input")) return;
    if (!pick.hidden) {
      if (e.key === "ArrowDown") chosen = (chosen + 1) % choices.length;
      else if (e.key === "ArrowUp") chosen = (chosen - 1 + choices.length) % choices.length;
      else if (e.key === "Enter" || e.key === "ArrowRight") return (e.preventDefault(), go(choices[chosen]));
      else if (/^[1-9]$/.test(e.key) && choices[+e.key - 1]) return (e.preventDefault(), go(choices[+e.key - 1]));
      else if (e.key === "Escape" || e.key === "ArrowLeft") { e.preventDefault(); e.stopImmediatePropagation(); return hidePick(); }
      else return;
      e.preventDefault();
      return markPick();
    }
    if (e.key === "ArrowLeft" && current.parent) { e.preventDefault(); go(byId[current.parent]); }
    if (e.key === "ArrowRight") {
      const next = (kids[current.id] || []).map((id) => byId[id]);
      if (!next.length) return;
      e.preventDefault();
      next.length === 1 ? go(next[0]) : showPick(next);
    }
  });
  function close() {
    hidePick();
    tip.hidden = true;
    if (current) current.el.classList.remove("sel");
    current = null;
    for (const e of document.querySelectorAll(".edge.hot")) e.classList.remove("hot");
  }
  function placeTip() {
    if (!current || tip.hidden) return;
    const r = current.el.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight, gap = 14;
    const right = r.right + gap + w <= innerWidth - 8 || r.left - gap - w < 8;
    const x = right ? r.right + gap : r.left - gap - w;
    const cy = r.top + r.height / 2;
    const y = Math.min(Math.max(8, cy - 40), innerHeight - h - 8);
    // With five phones the tooltip can be wider than the space beside the card: it then slides over the card, without its arrow.
    const left = Math.max(8, Math.min(x, innerWidth - w - 8));
    tip.className = left !== x ? "over" : right ? "right" : "left";
    tip.style.left = left + "px"; tip.style.top = y + "px";
    tip.style.setProperty("--arrow-y", Math.min(Math.max(16, cy - y), h - 16) + "px");
  }
  // While the tooltip is open the page and its lanes don't scroll by wheel, trackpad, touch or keys. The picker list
  // inside it still scrolls, and moving to a connected screen still brings its card into view.
  const blockScroll = (e) => { if (current && !tip.hidden && !e.target.closest?.("#pick, #full, .longbox")) e.preventDefault(); };
  addEventListener("wheel", blockScroll, { passive: false });
  addEventListener("touchmove", blockScroll, { passive: false });
  addEventListener("keydown", (e) => {
    if (current && !tip.hidden && [" ", "PageUp", "PageDown", "Home", "End", "ArrowUp", "ArrowDown"].includes(e.key) && pick.hidden
      && !e.target.closest?.("input")) e.preventDefault();
  });
  $("tip-close").addEventListener("click", close);
  document.addEventListener("click", (e) => { if (!e.target.closest("#tip, .screen, #full")) close(); });
  addEventListener("keydown", (e) => { if (e.key === "Escape") { if (!tip.hidden) close(); else if (active) setActive(null); } });
  addEventListener("scroll", placeTip, { passive: true });
  // A wider or narrower window changes how many screens fit in a row.
  let relayout = 0;
  addEventListener("resize", () => { cancelAnimationFrame(relayout); relayout = requestAnimationFrame(layout); });

  // The pinned top row turns white with a shadow once the page has scrolled.
  const header = document.querySelector("header");
  // Once scrolled, it also names the area whose lane is under it, so a tall lane never leaves you guessing.
  const where = $("where");
  const onScroll = () => {
    const scrolled = scrollY > 4;
    header.classList.toggle("scrolled", scrolled);
    const line = header.getBoundingClientRect().bottom + 8;
    const lane = [...document.querySelectorAll(".lane")].find((l) => { const r = l.getBoundingClientRect(); return r.top <= line && r.bottom > line; });
    const name = scrolled && lane ? lane.area : "";
    if (where.textContent !== name) where.textContent = name;
    where.classList.toggle("on", !!name);
  };
  addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // Size and find.
  const size = $("size");
  const resize = () => {
    document.documentElement.style.setProperty("--thumb", size.value + "px");
    layout();
  };
  size.addEventListener("input", resize);
  let query = "", hits = [];
  $("find").addEventListener("input", (e) => {
    const q = e.target.value.trim().toLowerCase();
    query = q;
    hits = q ? screens.filter((s) => s.id.replace(/-/g, " ").includes(q) || s.title.toLowerCase().includes(q)) : [];
    refreshDim();
    for (const s of screens) s.el.classList.remove("hit");
    if (hits[0]) { hits[0].el.classList.add("hit"); hits[0].el.scrollIntoView({ block: "center", inline: "center", behavior: "smooth" }); }
  });

  for (const b of document.querySelectorAll("#shots-appearance button")) b.addEventListener("click", () => { shotMode = b.dataset.mode; thumbs(); });
  // One button per variant group, shown only when there are several groups.
  if (GROUPS.length > 1) {
    $("shots-group").replaceChildren(...GROUPS.map(([gid, title]) => {
      const b = document.createElement("button");
      Object.assign(b, { type: "button", textContent: title });
      b.setAttribute("role", "radio");
      b.dataset.group = gid;
      b.addEventListener("click", () => { shotGroup = gid; thumbs(); });
      return b;
    }));
    $("shots-group").hidden = false;
  }
  // Only one appearance captured: no appearance switch; with one group too, no Screens switches at all.
  const modes = new Set(VARIANTS.map((v) => v.mode));
  if (!(modes.has("light") && modes.has("dark"))) {
    $("shots-appearance").hidden = true;
    if (GROUPS.length < 2) $("shots-mode-wrap").hidden = true;
  }
  thumbs();

  // The page's own light/dark: the sun/moon button at the top. The choice is kept in this browser (the only thing the
  // page stores); with none saved it follows the system.
  const pageBtn = $("page-theme");
  let saved = null;
  try { saved = localStorage.getItem("screens-map-theme"); } catch {}
  let pageDark = saved ? saved === "dark" : dark.matches;
  const paintPage = () => {
    document.documentElement.dataset.theme = pageDark ? "dark" : "light";
    pageBtn.classList.toggle("is-dark", pageDark);
    pageBtn.setAttribute("aria-label", `Page theme: switch to ${pageDark ? "light" : "dark"}`);
  };
  pageBtn.addEventListener("click", () => {
    pageDark = !pageDark; paintPage();
    try { localStorage.setItem("screens-map-theme", pageDark ? "dark" : "light"); } catch {}
  });
  paintPage();
  resize();
    // The page always opens at the top: no restored scroll position, and a link target that isn't a screen (an old
  // #area-… link, say) is dropped. index.html#<screen-id> still opens that screen's tooltip.
  if ("scrollRestoration" in history) history.scrollRestoration = "manual";
  const start = byId[decodeURIComponent(location.hash.slice(1))];
  if (start) { start.el.scrollIntoView({ block: "center", inline: "center" }); open(start); }
  else { if (location.hash) history.replaceState(null, "", location.pathname + location.search); scrollTo(0, 0); }
})();
