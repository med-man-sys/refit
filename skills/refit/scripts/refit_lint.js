// refit_lint.js - an in-page lint of a rendered UI. Runs in the page: window.__refitLint(cfg) returns a JSON-able report.
// Loaded by refit_shots.py; you can also paste it into a browser console and call __refitLint().
//
// What it measures (all on what is really rendered, at the current viewport):
//   text_under_min_px      visible text set under cfg.minPx
//   text_off_scale         visible text whose size is not in cfg.fontScale (only when a scale is given; display sizes from cfg.displayFrom aside)
//   text_low_contrast      text whose colour is under the WCAG floor against the colour actually behind it
//                          (cfg.minContrast, or cfg.minContrastLarge for large text)
//   text_contrast_unproven text over an image or gradient with no solid ground: contrast cannot be proven from colours
//   text_outside_window    text that starts left of the window or ends right of it (cut off sideways)
//   text_clipped           text in a box that hides overflow and is wider than the box (ellipsis or cut)
//   text_overlap           two runs of text drawn on top of each other
//   page_wider_than_window the document scrolls sideways
//   small_target           a control under cfg.minTarget px in either dimension (inline links in running text aside)
//   unnamed_control        a button, link or field with no accessible name
//   img_without_alt        an <img> with no alt attribute
// cfg.hard lists the keys that count as hard failures; the rest are warnings. cfg.allow is a list of
// {sel, why}: text inside a matching element is skipped by the text checks (for decorative, aria-hidden text only).
(function () {
  const DEFAULTS = {
    minPx: 12, fontScale: null, displayFrom: 30,
    minContrast: 4.5, minContrastLarge: 3, largePx: 24, largeBoldPx: 18.66,
    canvas: null,            // [r,g,b] assumed behind a transparent root; default: white, or black when color-scheme is dark
    minTarget: 24,
    allow: [],
    hard: ["text_under_min_px", "text_low_contrast", "text_outside_window", "page_wider_than_window", "text_overlap", "unnamed_control"],
    examples: 6,
  };
  const lin = c => { c = c / 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  const lum = c => 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
  const cr = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const rgba = s => {
    const m = /^rgba?\(([^)]*)\)$/.exec(s || ""); if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(v => v.endsWith("%") ? parseFloat(v) / 100 : parseFloat(v));
    return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
  };
  const over = (fg, bg) => [0, 1, 2].map(i => fg[i] * fg[3] + bg[i] * (1 - fg[3]));
  const hex = c => "#" + c.slice(0, 3).map(v => Math.round(v).toString(16).padStart(2, "0")).join("");

  window.__refitLint = function (userCfg) {
    const cfg = Object.assign({}, DEFAULTS, userCfg || {});
    const W = innerWidth, H = innerHeight;
    const out = { size: [W, H], url: location.href, problems: {}, hard: [], counts: {} };
    const add = (k, ex) => {
      const p = out.problems[k] || (out.problems[k] = { count: 0, examples: [] });
      p.count++; if (p.examples.length < cfg.examples) p.examples.push(ex);
    };
    const shownCache = new WeakMap();
    const shown = e => {
      if (!e || e.nodeType !== 1) return true;
      if (shownCache.has(e)) return shownCache.get(e);
      const cs = getComputedStyle(e);
      let v = cs.display !== "none" && cs.visibility !== "hidden" && cs.visibility !== "collapse" && +cs.opacity > 0.05;
      if (v && e.parentElement) v = shown(e.parentElement);
      shownCache.set(e, v); return v;
    };
    const path = e => { const p = []; let n = e;
      while (n && n.nodeType === 1 && p.length < 4) { let s = n.tagName.toLowerCase();
        if (n.id) s += "#" + n.id; else if (n.classList.length) s += "." + [...n.classList].slice(0, 2).join(".");
        p.unshift(s); n = n.parentElement; }
      return p.join(" > "); };
    const allowed = e => cfg.allow.some(a => { try { return !!e.closest(a.sel); } catch (_) { return false; } });
    const rootDark = () => /dark/.test(getComputedStyle(document.documentElement).colorScheme || "");
    const canvas = cfg.canvas || (rootDark() ? [0, 0, 0] : [255, 255, 255]);
    const opacityChain = e => { let o = 1; for (let n = e; n && n.nodeType === 1; n = n.parentElement) o *= +getComputedStyle(n).opacity; return o; };
    // the colour behind an element: composite the background colours of the element and its ancestors, nearest last
    const behind = e => {
      const layers = [];
      for (let n = e; n && n.nodeType === 1; n = n.parentElement) {
        const cs = getComputedStyle(n);
        const c = rgba(cs.backgroundColor);
        if (cs.backgroundImage && cs.backgroundImage !== "none" && !(c && c[3] >= 1)) return { unproven: true, why: "background image or gradient on " + path(n) };
        if (c && c[3] > 0) { layers.push(c); if (c[3] >= 1) break; }
      }
      let bg = canvas.slice(0, 3);
      for (let i = layers.length - 1; i >= 0; i--) bg = over(layers[i], bg);
      return { bg };
    };

    // ---- text runs: one entry per text node with visible characters
    const runs = [];
    const tw = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    for (let t = tw.nextNode(); t; t = tw.nextNode()) {
      if (!/\S/.test(t.nodeValue)) continue;
      const e = t.parentElement;
      if (!e || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|TITLE)$/.test(e.tagName) || !shown(e) || allowed(e)) continue;
      range.selectNodeContents(t);
      const rects = [...range.getClientRects()].filter(r => r.width > 0.5 && r.height > 0.5);
      if (!rects.length) continue;
      runs.push({ t, e, rects, text: t.nodeValue.replace(/\s+/g, " ").trim().slice(0, 60) });
    }
    out.counts.text_runs = runs.length;
    const scale = Array.isArray(cfg.fontScale) ? cfg.fontScale : null;
    for (const r of runs) {
      const cs = getComputedStyle(r.e), px = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight, 10) >= 700;
      const where = path(r.e);
      if (px < cfg.minPx - 0.01) add("text_under_min_px", { text: r.text, px, where });
      if (scale && px < cfg.displayFrom && !scale.some(s => Math.abs(s - px) < 0.26)) add("text_off_scale", { text: r.text, px, where });
      const fg = rgba(cs.color);
      if (fg) {
        const a = fg[3] * opacityChain(r.e), b = behind(r.e);
        if (b.unproven) add("text_contrast_unproven", { text: r.text, where, why: b.why });
        else {
          const ink = over([fg[0], fg[1], fg[2], a], b.bg), ratio = cr(ink, b.bg);
          const large = px >= cfg.largePx || (bold && px >= cfg.largeBoldPx);
          const floor = large ? cfg.minContrastLarge : cfg.minContrast;
          if (ratio < floor - 0.005) add("text_low_contrast", { text: r.text, ratio: +ratio.toFixed(2), floor, ink: hex(ink), ground: hex(b.bg), where });
        }
      }
      const L = Math.min(...r.rects.map(x => x.left)), R = Math.max(...r.rects.map(x => x.right));
      if (L < -1 || R > W + 1) add("text_outside_window", { text: r.text, left: Math.round(L), right: Math.round(R), window: W, where });
      for (let n = r.e, k = 0; n && n.nodeType === 1 && k < 3; n = n.parentElement, k++) {
        const ns = getComputedStyle(n);
        if ((ns.overflowX !== "visible" || ns.textOverflow === "ellipsis") && n.scrollWidth > n.clientWidth + 1 && n.clientWidth > 0) {
          add("text_clipped", { text: r.text, box: n.clientWidth, needs: n.scrollWidth, where: path(n) }); break;
        }
      }
    }
    // ---- overlap: two text runs whose boxes cover each other by more than a quarter of the smaller one
    const boxes = [];
    for (const r of runs) for (const x of r.rects) boxes.push({ r, x });
    boxes.sort((p, q) => p.x.top - q.x.top);
    const seen = new Set();
    for (let i = 0; i < boxes.length && i < 4000; i++) {
      const A = boxes[i].x;
      for (let j = i + 1; j < boxes.length && boxes[j].x.top < A.bottom; j++) {
        const B = boxes[j].x, ra = boxes[i].r, rb = boxes[j].r;
        if (ra === rb || ra.e.contains(rb.e) || rb.e.contains(ra.e)) continue;
        const w = Math.min(A.right, B.right) - Math.max(A.left, B.left), h = Math.min(A.bottom, B.bottom) - Math.max(A.top, B.top);
        if (w <= 0 || h <= 0) continue;
        const small = Math.min(A.width * A.height, B.width * B.height);
        if (w * h > 0.25 * small) {
          const key = ra.text + "|" + rb.text; if (seen.has(key)) continue; seen.add(key);
          add("text_overlap", { a: ra.text, b: rb.text, at: [Math.round(Math.max(A.left, B.left)), Math.round(Math.max(A.top, B.top))], where: path(ra.e) + "  /  " + path(rb.e) });
        }
      }
    }
    // ---- the page
    const sw = Math.max(document.documentElement.scrollWidth, document.body ? document.body.scrollWidth : 0);
    if (sw > W + 1) add("page_wider_than_window", { scrollWidth: sw, window: W });
    // ---- controls
    const CTRL = "a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [role=link], [role=tab], [role=checkbox], [role=switch], [tabindex]:not([tabindex='-1'])";
    const nameOf = e => {
      const lab = e.getAttribute("aria-label"); if (lab && lab.trim()) return lab.trim();
      const by = e.getAttribute("aria-labelledby");
      if (by) { const t = by.split(/\s+/).map(id => { const n = document.getElementById(id); return n ? n.textContent : ""; }).join(" ").trim(); if (t) return t; }
      if (e.labels && e.labels.length) { const t = [...e.labels].map(l => l.textContent).join(" ").trim(); if (t) return t; }
      const txt = (e.innerText || e.textContent || "").trim(); if (txt) return txt;
      const img = e.querySelector && e.querySelector("img[alt]"); if (img && img.alt.trim()) return img.alt.trim();
      for (const k of ["title", "placeholder", "value", "alt"]) { const v = e.getAttribute(k); if (v && v.trim()) return v.trim(); }
      return "";
    };
    let nCtrl = 0;
    for (const e of document.querySelectorAll(CTRL)) {
      if (!shown(e) || e.closest("[inert]")) continue;
      const b = e.getBoundingClientRect(); if (b.width < 1 || b.height < 1) continue;
      nCtrl++;
      if (!nameOf(e)) add("unnamed_control", { where: path(e), html: e.outerHTML.slice(0, 80) });
      if (b.width < cfg.minTarget - 0.01 || b.height < cfg.minTarget - 0.01) {
        const cs = getComputedStyle(e), par = e.parentElement;
        const inline = cs.display === "inline" && par && [...par.childNodes].some(n => n.nodeType === 3 && n.nodeValue.trim().length > 15);
        if (!inline) add("small_target", { where: path(e), w: Math.round(b.width), h: Math.round(b.height), name: nameOf(e).slice(0, 30) });
      }
    }
    out.counts.controls = nCtrl;
    for (const im of document.querySelectorAll("img")) if (shown(im) && !im.hasAttribute("alt")) add("img_without_alt", { where: path(im), src: (im.getAttribute("src") || "").slice(0, 60) });
    out.hard = cfg.hard.filter(k => out.problems[k] && out.problems[k].count > 0);
    return out;
  };
})();
