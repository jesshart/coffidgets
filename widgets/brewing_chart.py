"""
Brewing Control Chart Wiggler — draggable dot on the classic SCA chart.

Free mode: drag the dot anywhere on the TDS / extraction-yield plane.
Click: the dot splits in two — one falls to the X axis (extraction yield),
the other to the Y axis (TDS) — like reading off the chart.
Drag again to re-merge.

Usage:
    from widgets.brewing_chart import BrewingChart
    import marimo as mo

    widget = mo.ui.anywidget(BrewingChart())
    widget

    # Downstream cell:
    widget.value["tds"], widget.value["extraction"], widget.value["zone"]
"""

from typing import Any

import anywidget
import traitlets


# Classic SCA chart bounds
EY_MIN, EY_MAX = 14.0, 26.0
TDS_MIN, TDS_MAX = 1.00, 1.55

# Ideal bands
EY_IDEAL = (18.0, 22.0)
TDS_IDEAL = (1.15, 1.35)


# Illustrative linear sensory surfaces, eyeballed from Figure 2C of Frost et al. (SCA 2020).
# NOT fitted to the published data — coefficients chosen so contour slopes and overall
# trend (bitter in upper-right, under-developed on the left, strong up top) match the paper.
# Scale is nominally 0–15, matching typical sensory line-scale intensities.
SENSORY_SURFACES: dict[str, dict[str, float]] = {
    # bitterness rises with both TDS and EY (upper-right peak per 2C)
    "bitter":          {"a_tds":  9.0, "a_ey":  0.55, "c": -14.0},
    # under-developed/sour/grassy rises strongly as EY falls
    "under-developed": {"a_tds":  1.2, "a_ey": -0.95, "c":  18.0},
    # strength / body tracks TDS primarily
    "strong":          {"a_tds": 18.0, "a_ey":  0.05, "c": -20.0},
}


def _intensity(attr: str, tds: float, ey: float) -> float:
    s = SENSORY_SURFACES[attr]
    return max(0.0, s["a_tds"] * tds + s["a_ey"] * ey + s["c"])


def _zone_label(tds: float, ey: float) -> str:
    if ey < EY_IDEAL[0]:
        h = "under-developed"
    elif ey > EY_IDEAL[1]:
        h = "bitter"
    else:
        h = "ideal"
    if tds < TDS_IDEAL[0]:
        v = "weak"
    elif tds > TDS_IDEAL[1]:
        v = "strong"
    else:
        v = "ideal"
    if h == "ideal" and v == "ideal":
        return "ideal / optimal balance"
    return f"{v} / {h}"


class BrewingChart(anywidget.AnyWidget):
    """Classic Brewing Control Chart with a draggable dot.

    Drag freely; click the dot to split it onto the two axes.
    """

    _esm = r"""
    const EY_MIN = 14, EY_MAX = 26;
    const TDS_MIN = 1.00, TDS_MAX = 1.55;
    const EY_LO = 18, EY_HI = 22;
    const TDS_LO = 1.15, TDS_HI = 1.35;
    const SURFACES = {
        "bitter":          { a_tds:  9.0, a_ey:  0.55, c: -14.0, color: "#8a2b2b" },
        "under-developed": { a_tds:  1.2, a_ey: -0.95, c:  18.0, color: "#5a7a2e" },
        "strong":          { a_tds: 18.0, a_ey:  0.05, c: -20.0, color: "#3a4a8a" },
    };
    function intensity(attr, tds, ey) {
        const s = SURFACES[attr];
        return Math.max(0, s.a_tds * tds + s.a_ey * ey + s.c);
    }

    // Brewing ratio in grams of coffee per liter of water (matches the paper's labels).
    // Relationship: TDS% = EY% * G / 1000, slope in (EY, TDS) plane = G/1000.
    // Higher G (more coffee per liter) => steeper line.
    const GPL = [40, 45, 50, 55, 60, 65, 70];

    const W = 560, H = 420;
    const M = { l: 60, r: 20, t: 20, b: 50 };
    const PW = W - M.l - M.r, PH = H - M.t - M.b;

    const xOf = ey  => M.l + (ey  - EY_MIN)  / (EY_MAX  - EY_MIN)  * PW;
    const yOf = tds => M.t + (TDS_MAX - tds) / (TDS_MAX - TDS_MIN) * PH;
    const eyOf = x  => EY_MIN  + (x - M.l) / PW * (EY_MAX  - EY_MIN);
    const tdsOf = y => TDS_MAX - (y - M.t) / PH * (TDS_MAX - TDS_MIN);

    function zoneLabel(tds, ey) {
        const h = ey < EY_LO ? "under-developed" : ey > EY_HI ? "bitter" : "ideal";
        const v = tds < TDS_LO ? "weak" : tds > TDS_HI ? "strong" : "ideal";
        if (h === "ideal" && v === "ideal") return "ideal / optimal balance";
        return `${v} / ${h}`;
    }

    function colorFor(tds, ey) {
        const h = ey < EY_LO ? 0 : ey > EY_HI ? 2 : 1;
        const v = tds < TDS_LO ? 0 : tds > TDS_HI ? 2 : 1;
        const grid = [
            ["#e8d9c0","#e8dcb0","#e8c9a0"],  // weak row
            ["#dbe8c0","#c9e6a6","#dbe0b0"],  // ideal row
            ["#e0c9b0","#d9c9a0","#d9b08a"],  // strong row
        ];
        return grid[v][h];
    }

    function svgEl(tag, attrs) {
        const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
        for (const k in attrs) e.setAttribute(k, attrs[k]);
        return e;
    }

    function render({ model, el }) {
        const wrapper = document.createElement("div");
        wrapper.style.cssText = "font-family: sans-serif; padding: 8px;";

        const svg = svgEl("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}` });
        svg.style.cssText = "background:#fafaf7; border:1px solid #ddd; border-radius:6px; cursor:crosshair; user-select:none;";

        // Zone layer (nine classic zones). Hidden when a sensory attribute is active.
        const zoneLayer = svgEl("g", {});
        svg.appendChild(zoneLayer);
        const xs = [EY_MIN, EY_LO, EY_HI, EY_MAX];
        const ys = [TDS_MAX, TDS_HI, TDS_LO, TDS_MIN];
        for (let i = 0; i < 3; i++) {
            for (let j = 0; j < 3; j++) {
                const tdsMid = (ys[i] + ys[i+1]) / 2;
                const eyMid  = (xs[j] + xs[j+1]) / 2;
                zoneLayer.appendChild(svgEl("rect", {
                    x: xOf(xs[j]), y: yOf(ys[i]),
                    width: xOf(xs[j+1]) - xOf(xs[j]),
                    height: yOf(ys[i+1]) - yOf(ys[i]),
                    fill: colorFor(tdsMid, eyMid),
                    opacity: 0.55,
                }));
            }
        }

        // Contour layer (illustrative iso-intensity lines for one attribute at a time).
        const contourLayer = svgEl("g", {});
        svg.appendChild(contourLayer);

        function drawContours() {
            while (contourLayer.firstChild) contourLayer.removeChild(contourLayer.firstChild);
            const attr = model.get("attribute");
            if (!attr || !SURFACES[attr]) return;
            const s = SURFACES[attr];
            // Intensity range over the chart box
            const corners = [
                intensity(attr, TDS_MIN, EY_MIN),
                intensity(attr, TDS_MIN, EY_MAX),
                intensity(attr, TDS_MAX, EY_MIN),
                intensity(attr, TDS_MAX, EY_MAX),
            ];
            const lo = Math.min(...corners), hi = Math.max(...corners);
            const levels = [];
            const step = Math.max(0.5, (hi - lo) / 8);
            for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) levels.push(v);

            for (const level of levels) {
                // level = a_tds*tds + a_ey*ey + c  =>  line in (ey, tds) plane
                const pts = [];
                if (Math.abs(s.a_tds) > 1e-9) {
                    for (const ey of [EY_MIN, EY_MAX]) {
                        const tds = (level - s.c - s.a_ey * ey) / s.a_tds;
                        if (tds >= TDS_MIN - 1e-6 && tds <= TDS_MAX + 1e-6) pts.push([ey, tds]);
                    }
                }
                if (Math.abs(s.a_ey) > 1e-9) {
                    for (const tds of [TDS_MIN, TDS_MAX]) {
                        const ey = (level - s.c - s.a_tds * tds) / s.a_ey;
                        if (ey > EY_MIN && ey < EY_MAX) pts.push([ey, tds]);
                    }
                }
                if (pts.length < 2) continue;
                pts.sort((a, b) => a[0] - b[0]);
                const a = pts[0], b = pts[pts.length - 1];
                // Opacity by relative intensity → darker for higher intensity
                const tNorm = (level - lo) / Math.max(hi - lo, 1e-9);
                contourLayer.appendChild(svgEl("line", {
                    x1: xOf(a[0]), y1: yOf(a[1]),
                    x2: xOf(b[0]), y2: yOf(b[1]),
                    stroke: s.color,
                    "stroke-width": 1 + 1.5 * tNorm,
                    opacity: 0.35 + 0.55 * tNorm,
                }));
                const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
                const lbl = svgEl("text", {
                    x: xOf(mid[0]), y: yOf(mid[1]) - 3,
                    "font-size": 10, fill: s.color, "text-anchor": "middle",
                });
                lbl.textContent = level.toFixed(1);
                contourLayer.appendChild(lbl);
            }
        }

        // Ideal box outline
        svg.appendChild(svgEl("rect", {
            x: xOf(EY_LO), y: yOf(TDS_HI),
            width: xOf(EY_HI) - xOf(EY_LO),
            height: yOf(TDS_LO) - yOf(TDS_HI),
            fill: "none", stroke: "#2d6a2d", "stroke-width": 2,
        }));

        // Brew ratio diagonals: TDS% = EY% * G / 1000 (G = g coffee per liter water).
        for (const G of GPL) {
            const slope = G / 1000;
            // Clip the line tds = ey*slope to the chart box.
            const pts = [];
            // intersect with ey = EY_MIN / EY_MAX
            for (const ey of [EY_MIN, EY_MAX]) {
                const tds = ey * slope;
                if (tds >= TDS_MIN && tds <= TDS_MAX) pts.push([ey, tds]);
            }
            // intersect with tds = TDS_MIN / TDS_MAX
            for (const tds of [TDS_MIN, TDS_MAX]) {
                const ey = tds / slope;
                if (ey > EY_MIN && ey < EY_MAX) pts.push([ey, tds]);
            }
            if (pts.length < 2) continue;
            pts.sort((a, b) => a[0] - b[0]);
            const a = pts[0], b = pts[pts.length - 1];
            svg.appendChild(svgEl("line", {
                x1: xOf(a[0]), y1: yOf(a[1]),
                x2: xOf(b[0]), y2: yOf(b[1]),
                stroke: "#8a8a8a", "stroke-dasharray": "4 3", "stroke-width": 1,
            }));
            // label at the upper end (higher TDS)
            const top = a[1] > b[1] ? a : b;
            const lbl = svgEl("text", {
                x: xOf(top[0]) + 4, y: yOf(top[1]) + 10,
                "font-size": 10, fill: "#666",
            });
            lbl.textContent = `${G}g/L`;
            svg.appendChild(lbl);
        }

        // Axes
        svg.appendChild(svgEl("line", { x1: M.l, y1: M.t + PH, x2: M.l + PW, y2: M.t + PH, stroke: "#333" }));
        svg.appendChild(svgEl("line", { x1: M.l, y1: M.t, x2: M.l, y2: M.t + PH, stroke: "#333" }));

        // X ticks
        for (let ey = EY_MIN; ey <= EY_MAX; ey += 2) {
            const x = xOf(ey);
            svg.appendChild(svgEl("line", { x1: x, y1: M.t + PH, x2: x, y2: M.t + PH + 4, stroke: "#333" }));
            const t = svgEl("text", { x, y: M.t + PH + 16, "text-anchor": "middle", "font-size": 11, fill: "#333" });
            t.textContent = ey.toFixed(0) + "%";
            svg.appendChild(t);
        }
        // Y ticks
        for (let tds = 1.0; tds <= 1.55 + 1e-9; tds += 0.05) {
            const y = yOf(tds);
            svg.appendChild(svgEl("line", { x1: M.l - 4, y1: y, x2: M.l, y2: y, stroke: "#333" }));
            const t = svgEl("text", { x: M.l - 6, y: y + 4, "text-anchor": "end", "font-size": 11, fill: "#333" });
            t.textContent = tds.toFixed(2) + "%";
            svg.appendChild(t);
        }
        // Axis labels
        const xlab = svgEl("text", { x: M.l + PW / 2, y: H - 10, "text-anchor": "middle", "font-size": 12, fill: "#222" });
        xlab.textContent = "Extraction Yield (%)";
        svg.appendChild(xlab);
        const ylab = svgEl("text", {
            x: 16, y: M.t + PH / 2, "text-anchor": "middle", "font-size": 12, fill: "#222",
            transform: `rotate(-90 16 ${M.t + PH / 2})`,
        });
        ylab.textContent = "Total Dissolved Solids (%)";
        svg.appendChild(ylab);

        // Highlighted locked-ratio diagonal
        const lockLine = svgEl("line", {
            stroke: "#2266cc", "stroke-width": 2, visibility: "hidden",
        });
        svg.appendChild(lockLine);

        // Guides from split dots
        const xGuide = svgEl("line", { stroke: "#c44", "stroke-dasharray": "3 3", "stroke-width": 1, visibility: "hidden" });
        const yGuide = svgEl("line", { stroke: "#c44", "stroke-dasharray": "3 3", "stroke-width": 1, visibility: "hidden" });
        svg.appendChild(xGuide);
        svg.appendChild(yGuide);

        // Dots
        const mainDot = svgEl("circle", { r: 8, fill: "#c44", stroke: "#fff", "stroke-width": 2, cursor: "grab" });
        const xDot = svgEl("circle", { r: 6, fill: "#c44", stroke: "#fff", "stroke-width": 2, visibility: "hidden" });
        const yDot = svgEl("circle", { r: 6, fill: "#c44", stroke: "#fff", "stroke-width": 2, visibility: "hidden" });
        svg.appendChild(xDot);
        svg.appendChild(yDot);
        svg.appendChild(mainDot);

        // Readout
        const readout = document.createElement("div");
        readout.style.cssText = "font-family: ui-monospace, monospace; font-size: 13px; margin-top: 8px; line-height: 1.5;";

        const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

        function draw() {
            const tds = model.get("tds");
            const ey  = model.get("extraction");
            const split = model.get("split");
            const cx = xOf(ey), cy = yOf(tds);

            mainDot.setAttribute("cx", cx);
            mainDot.setAttribute("cy", cy);
            mainDot.setAttribute("visibility", split ? "hidden" : "visible");

            xDot.setAttribute("cx", cx);
            xDot.setAttribute("cy", M.t + PH);
            xDot.setAttribute("visibility", split ? "visible" : "hidden");

            yDot.setAttribute("cx", M.l);
            yDot.setAttribute("cy", cy);
            yDot.setAttribute("visibility", split ? "visible" : "hidden");

            xGuide.setAttribute("x1", cx); xGuide.setAttribute("y1", cy);
            xGuide.setAttribute("x2", cx); xGuide.setAttribute("y2", M.t + PH);
            xGuide.setAttribute("visibility", split ? "visible" : "hidden");

            yGuide.setAttribute("x1", cx); yGuide.setAttribute("y1", cy);
            yGuide.setAttribute("x2", M.l); yGuide.setAttribute("y2", cy);
            yGuide.setAttribute("visibility", split ? "visible" : "hidden");

            const ratio = tds > 0 ? ey / tds : 0;
            const lockR = model.get("locked_ratio");
            if (lockR && lockR > 0) {
                let a = [TDS_MIN * lockR, TDS_MIN];
                let b = [TDS_MAX * lockR, TDS_MAX];
                if (a[0] < EY_MIN) a = [EY_MIN, EY_MIN / lockR];
                if (b[0] > EY_MAX) b = [EY_MAX, EY_MAX / lockR];
                lockLine.setAttribute("x1", xOf(a[0]));
                lockLine.setAttribute("y1", yOf(a[1]));
                lockLine.setAttribute("x2", xOf(b[0]));
                lockLine.setAttribute("y2", yOf(b[1]));
                lockLine.setAttribute("visibility", "visible");
            } else {
                lockLine.setAttribute("visibility", "hidden");
            }
            const lockBadge = (lockR && lockR > 0)
                ? ` &nbsp; <span style="color:#2266cc">🔒 locked 1:${lockR.toFixed(1)}</span>`
                : "";
            const attr = model.get("attribute");
            zoneLayer.setAttribute("visibility", attr ? "hidden" : "visible");
            let secondLine;
            if (attr && SURFACES[attr]) {
                const val = intensity(attr, tds, ey);
                secondLine = `<b style="color:${SURFACES[attr].color}">${attr}</b> intensity: <b>${val.toFixed(2)}</b> ` +
                    `<span style="color:#888">(illustrative 0–15 scale)</span>`;
            } else {
                secondLine = `Zone: <b>${zoneLabel(tds, ey)}</b>`;
            }
            readout.innerHTML =
                `TDS: <b>${tds.toFixed(2)}%</b> &nbsp; ` +
                `Extraction: <b>${ey.toFixed(2)}%</b> &nbsp; ` +
                `Ratio: <b>1:${ratio.toFixed(1)}</b>` + lockBadge + `<br>` +
                secondLine +
                (split ? ` &nbsp; <span style="color:#888">(click dot to merge)</span>`
                       : ` &nbsp; <span style="color:#888">(click dot to split)</span>`);
        }

        let dragging = false;
        let moved = false;

        function pt(evt) {
            const rect = svg.getBoundingClientRect();
            const sx = W / rect.width, sy = H / rect.height;
            return { x: (evt.clientX - rect.left) * sx, y: (evt.clientY - rect.top) * sy };
        }

        function setFromPoint(p) {
            let ey  = clamp(eyOf(p.x),  EY_MIN,  EY_MAX);
            let tds = clamp(tdsOf(p.y), TDS_MIN, TDS_MAX);
            const r = model.get("locked_ratio");
            if (r && r > 0) {
                // project (ey, tds) onto the diagonal tds = ey / r, in normalized chart coords
                // then clamp to valid chart range
                const eyRange  = EY_MAX  - EY_MIN;
                const tdsRange = TDS_MAX - TDS_MIN;
                // line direction in normalized space: (1, (1/r) / (tdsRange/eyRange))
                const dx = 1;
                const dy = (1 / r) * (eyRange / tdsRange);
                const px = (ey  - EY_MIN)  / eyRange;
                const py = (tds - TDS_MIN) / tdsRange;
                const t = (px * dx + py * dy) / (dx * dx + dy * dy);
                ey  = clamp(EY_MIN  + t * dx * eyRange,  EY_MIN,  EY_MAX);
                tds = clamp(ey / r, TDS_MIN, TDS_MAX);
                ey  = tds * r;  // re-solve so the point stays exactly on the diagonal
                ey  = clamp(ey, EY_MIN, EY_MAX);
                tds = clamp(ey / r, TDS_MIN, TDS_MAX);
            }
            model.set("extraction", ey);
            model.set("tds", tds);
        }

        mainDot.addEventListener("mousedown", (e) => {
            e.stopPropagation();
            dragging = true;
            moved = false;
            mainDot.style.cursor = "grabbing";
        });

        svg.addEventListener("mousedown", (e) => {
            if (e.target === mainDot) return;
            if (model.get("split")) {
                model.set("split", false);
            }
            setFromPoint(pt(e));
            model.save_changes();
            dragging = true;
            moved = true;
        });

        window.addEventListener("mousemove", (e) => {
            if (!dragging) return;
            moved = true;
            if (model.get("split")) model.set("split", false);
            setFromPoint(pt(e));
            model.save_changes();
        });

        window.addEventListener("mouseup", () => {
            if (!dragging) return;
            dragging = false;
            mainDot.style.cursor = "grab";
            if (!moved) {
                model.set("split", !model.get("split"));
                model.save_changes();
            }
        });

        model.on("change:tds", draw);
        model.on("change:extraction", draw);
        model.on("change:split", draw);
        model.on("change:attribute", () => { drawContours(); draw(); });
        model.on("change:locked_ratio", () => {
            // re-project current point onto the new diagonal (or release it)
            const ey = model.get("extraction"), tds = model.get("tds");
            setFromPoint({ x: xOf(ey), y: yOf(tds) });
            model.save_changes();
            draw();
        });

        wrapper.appendChild(svg);
        wrapper.appendChild(readout);
        el.appendChild(wrapper);

        drawContours();
        draw();
    }

    export default { render };
    """

    tds = traitlets.Float(1.25).tag(sync=True)
    extraction = traitlets.Float(20.0).tag(sync=True)
    split = traitlets.Bool(False).tag(sync=True)
    # None (or 0) = free movement. Positive = snap drags to TDS = EY/ratio diagonal.
    locked_ratio = traitlets.Float(0.0).tag(sync=True)
    # "" = classic nine-zone view. Otherwise one of SENSORY_SURFACES keys.
    attribute = traitlets.Unicode("").tag(sync=True)

    def __init__(
        self,
        tds: float = 1.25,
        extraction: float = 20.0,
        locked_ratio: float = 0.0,
        attribute: str = "",
        **kwargs: Any,
    ) -> None:
        super().__init__(
            tds=tds,
            extraction=extraction,
            locked_ratio=locked_ratio,
            attribute=attribute,
            **kwargs,
        )

    @traitlets.validate("attribute")
    def _valid_attribute(self, proposal: dict[str, Any]) -> str:
        v = proposal["value"]
        if v and v not in SENSORY_SURFACES:
            raise traitlets.TraitError(
                f"attribute must be '' or one of {list(SENSORY_SURFACES)}"
            )
        return v

    @property
    def intensity(self) -> float | None:
        if not self.attribute:
            return None
        return _intensity(self.attribute, self.tds, self.extraction)

    @traitlets.validate("tds")
    def _valid_tds(self, proposal: dict[str, Any]) -> float:
        v = float(proposal["value"])
        if not (TDS_MIN <= v <= TDS_MAX):
            raise traitlets.TraitError(f"tds must be in [{TDS_MIN}, {TDS_MAX}]")
        return v

    @traitlets.validate("extraction")
    def _valid_ey(self, proposal: dict[str, Any]) -> float:
        v = float(proposal["value"])
        if not (EY_MIN <= v <= EY_MAX):
            raise traitlets.TraitError(f"extraction must be in [{EY_MIN}, {EY_MAX}]")
        return v

    @property
    def brew_ratio(self) -> float:
        """Implied ratio: grams water per gram coffee."""
        return self.extraction / self.tds if self.tds else 0.0

    @property
    def zone(self) -> str:
        return _zone_label(self.tds, self.extraction)


if __name__ == "__main__":
    w = BrewingChart()
    print(f"tds={w.tds}% ey={w.extraction}% ratio=1:{w.brew_ratio:.1f} zone={w.zone}")
