# Diagrams

The site diagrams are SVG files in `site/public/diagrams/`. Python scripts in `src/` generate them, so a label change is a one-line edit and a re-run.

## Regenerate

You need Python 3 and the installed `apex-diagrams` plugin, which supplies the diagram library and official Azure icons. PNG rendering uses CairoSVG when available, otherwise Microsoft Edge or Chromium.

All generators use the skill's Azure Architecture Center (AAC) style: neutral scope boundaries, standalone Azure icons and numbered relationships with matching keys. Arrows represent the traffic, authorization, hierarchy or procedural dependencies identified in each diagram. The kit sources are the specification, not a live resource inventory.

```powershell
$env:DIAGRAM_OUT = "$env:TEMP\diagram-out"
python docs\diagrams\src\gen03.py
```

Run a generator from any working directory using its path. It discovers the installed plugin before importing `dlib`, rather than using the legacy local renderer. If needed, set `APEX_DIAGRAMS_ROOT` to the `apex-diagrams` plugin root.

To render the whole set from the repository root:

```powershell
$env:DIAGRAM_OUT = "$env:TEMP\diagram-out"
Get-ChildItem docs\diagrams\src\gen*.py | ForEach-Object {
    python $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "Diagram generation failed: $($_.Name)" }
}
```

Inspect every PNG, resolve overflow warnings and verify each diagram against its source documentation before copying the SVGs from `DIAGRAM_OUT` to `site/public/diagrams/`. Keep existing filenames and page references. Commit the Python sources and SVGs, not the PNG previews.

| Script | Diagram |
| --- | --- |
| `gen01.py` | `diagram-01-tenant-mg-subscriptions` |
| `gen02.py` to `gen12.py` | `diagram-02` to `diagram-12` |
| `genP1.py` | `diagram-13-pipeline-who-runs-what` |
| `genP2.py` | `diagram-14-pipeline-sign-in` |

## Use one on a page

```mdx
import Diagram from "../../../components/Diagram.astro";

<Diagram name="diagram-13-pipeline-who-runs-what" alt="..." caption="..." wide />
```
