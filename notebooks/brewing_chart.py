import marimo

__generated_with = "0.23.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    import importlib, widgets.brewing_chart as _bc
    importlib.reload(_bc)
    BrewingChart = _bc.BrewingChart

    lock_on = mo.ui.switch(value=False, label="Lock brew ratio")
    lock_ratio = mo.ui.slider(8, 25, step=0.5, value=16, label="Ratio 1:N (g water per g coffee)")
    attribute = mo.ui.dropdown(
        options=["", "bitter", "under-developed", "strong"],
        value="",
        label="Sensory contour (illustrative)",
    )
    mo.vstack([mo.hstack([lock_on, lock_ratio]), attribute])
    return BrewingChart, attribute, lock_on, lock_ratio


@app.cell(hide_code=True)
def _(BrewingChart, attribute, lock_on, lock_ratio, mo):
    chart = mo.ui.anywidget(
        BrewingChart(
            locked_ratio=(lock_ratio.value if lock_on.value else 0.0),
            attribute=attribute.value,
        )
    )
    chart
    return (chart,)


@app.cell(hide_code=True)
def _(chart, mo):
    v = chart.value
    ratio = v["extraction"] / v["tds"] if v["tds"] else 0
    mo.md(f"""
    **Current brew**

    - TDS: `{v["tds"]:.2f}%`
    - Extraction yield: `{v["extraction"]:.2f}%`
    - Implied brew ratio: `1:{ratio:.1f}`  ({ratio:.1f} g water per g coffee)
    - Split mode: `{v["split"]}`
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    dose_g = mo.ui.slider(10, 40, value=18, label="Dose (g)")
    water_g = mo.ui.slider(150, 600, value=300, label="Water (g)")
    mo.vstack([dose_g, water_g])
    return dose_g, water_g


@app.cell(hide_code=True)
def _(chart, dose_g, mo, water_g):
    ratio_from_recipe = water_g.value / dose_g.value
    ey_from_recipe = chart.value["tds"] * ratio_from_recipe
    mo.md(f"""
    Recipe **{dose_g.value}g : {water_g.value}g** → ratio **1:{ratio_from_recipe:.1f}**

    If TDS stayed at `{chart.value["tds"]:.2f}%`, EY would be `{ey_from_recipe:.2f}%`.
    """)
    return


if __name__ == "__main__":
    app.run()
