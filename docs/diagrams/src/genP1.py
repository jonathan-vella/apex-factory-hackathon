"""Pipeline stage ownership and human-only gates."""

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
times = [("T-14", "Step 1"), ("T-7", "Step 2"), ("T-3", "Step 3"), ("T-1", "Step 4"), ("T+2", "Cleanup")]
xs = [200, 550, 900, 1250, 1600]
for i, (time, step) in enumerate(times):
    add(zone(xs[i]-150, 72, 300, 52, f"{time}  {step}", kind="group", zone_id=f"time-{i}",
             subtitle=None))

add(zone(30, 150, 1860, 180, "Team lead and authorized people", kind="group", zone_id="lead-lane"))
add(tile(550, 235, "gh", "foundation", node_id="foundation", parent_id="lead-lane",
         sublabel="T-7: ALZ-lite and shared services", max_w=260))
add(tile(900, 235, "user", "Graph grant", node_id="graph-grant", parent_id="lead-lane",
         sublabel="PRA grants SQL MI directory read", max_w=250))
add(tile(1250, 235, "gh", "vending", node_id="vending", parent_id="lead-lane",
         sublabel="T-1: readiness, vending and probes", max_w=280))

add(zone(30, 350, 1860, 180, "Each member in Path A; team lead executes across cohort in Path B", kind="group", zone_id="member-lane"))
add(tile(200, 435, "gh", "whatif / preflight", node_id="preflight", parent_id="member-lane",
         sublabel="T-14: repo and settings", max_w=240))
add(tile(900, 435, "gh", "member", node_id="member-stage", parent_id="member-lane",
         sublabel="T-3: deploy, test, then Arc", max_w=290))
add(tile(1600, 435, "gh", "teardown", node_id="member-teardown", parent_id="member-lane",
         sublabel="T+2: member scope first", max_w=220))

add(zone(30, 550, 1860, 180, "Human-only setup and verification", kind="group", zone_id="human-lane"))
add(tile(200, 635, "user", "Roster private", node_id="roster", parent_id="human-lane",
         sublabel="Path A: member; Path B: lead", max_w=250))
add(tile(550, 635, "user", "Reader roster sync", node_id="reader-sync", parent_id="human-lane",
         sublabel="Group owner before vending", max_w=220))
add(tile(1250, 635, "user", "Remove pipeline identity", node_id="remove-pipeline", parent_id="human-lane",
         sublabel="Named admin after teardown", max_w=250))

add(zone(30, 750, 1860, 160, "Team teardown", kind="group", zone_id="team-lane"))
add(tile(1600, 830, "gh", "Lead teardown", node_id="lead-teardown", parent_id="team-lane",
         sublabel="Foundation after member scopes", max_w=220))

add(flow([(172, 435), (40, 435), (40, 235), (522, 235)], step=1, style="sync",
         source_id="preflight", target_id="foundation", label="Step 1"))
add(flow([(578, 235), (872, 235)], step=2, style="tel",
         source_id="foundation", target_id="graph-grant", label="Step 2"))
add(flow([(928, 235), (1070, 235), (1070, 435), (928, 435)], step=3, style="sync",
         source_id="graph-grant", target_id="member-stage"))
add(flow([(928, 435), (1100, 435), (1100, 235), (1222, 235)], step=4, style="sync",
         source_id="member-stage", target_id="vending", label="Step 4"))
add(flow([(1628, 435), (1800, 435), (1800, 830), (1628, 830)], step=6, style="sync",
         source_id="member-teardown", target_id="lead-teardown", label="T+2"))

add(dataflow_key(
    30, 930, 1860,
    [
        (1, "Step 1: private repo setup and whatif preflight."),
        (2, "Step 2: foundation, then the one-time human Graph grant."),
        (3, "Step 3: datacenter deployment, tests before Arc, then Arc."),
        (4, "Step 4: vending checks readiness and records/acts as three phases."),
        ("A", "On vending failure, earlier members remain vended; later members stop."),
        (6, "Teardown removes member scopes, then team scope; a human removes the identity."),
    ],
    title="Ownership and procedural dependencies (not network traffic)",
    cols=3,
))

out = Path(os.environ.get("DIAGRAM_OUT", repo / "diagram-out"))
finish("diagram-13-pipeline-who-runs-what",
       "GitHub Actions runs platform stages; people handle only human gates",
       out_dir=out, footer="Partner Modernization Factory",
       description="Stage timeline, profile ownership, automated readiness and teardown order.",
       style="aac")
