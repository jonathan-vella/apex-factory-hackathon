"""Reusable sources and the private repository workspace."""

import os
import sys
from pathlib import Path

root = os.environ.get("APEX_DIAGRAMS_ROOT") or os.environ.get("APEX_PLUGIN_ROOT") or os.environ.get("PLUGIN_ROOT")
copilot_home = Path(os.environ.get("COPILOT_HOME", Path.home() / ".copilot"))
repo = Path(__file__).resolve().parents[3]
candidates = [
    *([Path(root) / "skills/apex-python-diagrams/scripts",
       Path(root) / "plugins/apex-diagrams/skills/apex-python-diagrams/scripts",
       Path(root).parent / "apex-diagrams/skills/apex-python-diagrams/scripts"] if root else []),
    *sorted((copilot_home / "installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    *sorted((Path.home() / ".copilot/installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    repo / "plugins/apex-diagrams/skills/apex-python-diagrams/scripts",
    repo / ".github/skills/apex-python-diagrams/scripts",
]
scripts = next((p for p in candidates if (p / "dlib.py").is_file()), None)
if scripts is None:
    raise SystemExit("APEX diagrams skill not found")
sys.path.insert(0, str(scripts))

from dlib import add, dataflow_key, finish, flow, reset, tile, zone

reset()
add(zone(30, 72, 1860, 190, "Reusable upstream sources", kind="group", zone_id="upstream"))
add(tile(260, 190, "gh", "apex-plugins", node_id="plugins", parent_id="upstream",
         sublabel="4 APEX packages + 2 prerequisites", max_w=260))
add(tile(720, 190, "gh", "apex-factory-coe", node_id="coe", parent_id="upstream",
         sublabel="Public CoE authoring; APEX steps 1-5", max_w=280))

add(zone(30, 282, 1860, 210, "Published hackathon kit", kind="group", zone_id="kit"))
add(tile(300, 390, "gh", "apex-factory-hackathon", node_id="kit-repo", parent_id="kit",
         sublabel="Public kit: app, data, infra and guidance", max_w=340))
add(tile(790, 390, "code", "Review and packaging", node_id="review", parent_id="kit",
         sublabel="Review the documented kit output", max_w=220))
add(tile(1280, 390, "cli", "Import-Kit.ps1", node_id="import-kit", parent_id="kit",
         sublabel="Copies kit and repo settings", max_w=260))

add(zone(30, 512, 1860, 396, "One private working repository per member", kind="group", zone_id="member"))
add(tile(210, 625, "gh", "Clean private repo", node_id="member-repo", parent_id="member",
         sublabel="Path A: self; Path B: lead", max_w=240))
add(tile(540, 625, "folder-blank", "factory/", node_id="factory", parent_id="member",
         sublabel="Kit content and evidence", max_w=250))
add(tile(850, 625, "code", "Contoso University", node_id="app", parent_id="member",
         sublabel="Modernization work on vm-dev01", max_w=220))
add(tile(1160, 625, "code", "CoE archetype", node_id="archetype", parent_id="member",
         sublabel="C5: adapt; azd provision", max_w=220))
add(zone(1350, 575, 260, 140, "factory/evidence/", kind="group", zone_id="evidence",
         parent_id="member", subtitle="Member and team deliverables"))
add(tile(210, 805, "user", "Coaches", node_id="coach", parent_id="member",
         sublabel="Read member repos and evidence", max_w=220))

add(flow([(692, 190), (550, 190), (550, 330), (300, 330), (300, 362)], step=1, style="sync",
         source_id="coe", target_id="kit-repo", label="CoE artifacts"))
add(flow([(1308, 390), (1730, 390), (1730, 495), (40, 495), (40, 625), (182, 625)], step=2, style="sync",
         source_id="import-kit", target_id="member-repo", label="Import"))
add(flow([(238, 625), (512, 625)], step=3, style="sync",
         source_id="member-repo", target_id="factory"))
add(flow([(568, 625), (822, 625)], step=4, style="sync",
         source_id="factory", target_id="app"))
add(flow([(540, 689), (540, 755), (1160, 755), (1160, 689)], step=5, style="sync",
         source_id="factory", target_id="archetype"))
add(flow([(878, 625), (1000, 625), (1000, 735), (1640, 735), (1640, 625), (1610, 625)], step=6, style="async",
         source_id="app", target_id="evidence"))

add(dataflow_key(
    30, 930, 1860,
    [
        (1, "The public CoE repo packages reusable archetype sources."),
        (2, "Import-Kit.ps1 is run once in each member repository."),
        (3, "The member workspace contains factory/ and evidence."),
        (4, "Contoso University is modernized in the same private repo."),
        (5, "C5 imports and adapts the CoE archetype."),
        (6, "Evidence and challenge outputs are committed for review."),
    ],
    title="Repository relationships (not network traffic)",
    cols=3,
))

out = Path(os.environ.get("DIAGRAM_OUT", repo / "diagram-out"))
finish("diagram-11-github-repositories",
       "Reusable CoE assets and one private working repository per member",
       out_dir=out, footer="Partner Modernization Factory",
       description="Public upstream sources, the public kit and repeated private member repositories.",
       style="aac")
