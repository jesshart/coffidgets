# coffidgets

Coffee-focused anywidget widgets for marimo notebooks.

## Widgets

- **`BrewingChart`** — interactive draggable-dot version of the SCA Classic
  Brewing Control Chart. Drag to set TDS and extraction yield; click to split
  the reading onto the axes; optionally lock to a fixed brew ratio
  (water:coffee); optionally overlay illustrative iso-intensity contours for
  bitter, under-developed, or strong. Inspired by Frost, Ristenpart &
  Guinard's "Towards a New Brewing Chart" (SCA, 2020).

## Try it

```bash
uv sync
uv run marimo edit notebooks/brewing_chart.py
```
