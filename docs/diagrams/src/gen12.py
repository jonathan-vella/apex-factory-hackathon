"""Working locations and the C5/C6/C7 go-live progression."""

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
add(zone(30, 72, 560, 790, "Azure Cloud Shell", kind="group", zone_id="cloud-shell",
         subtitle="Path A setup; Path B lead setup"))
add(tile(310, 190, "cli", "Step 1 preflight", node_id="shell-preflight", parent_id="cloud-shell",
         sublabel="Import kit, settings and pipeline", max_w=240))
add(tile(310, 330, "gh", "platform.yml", node_id="shell-actions", parent_id="cloud-shell",
         sublabel="Platform stages via Actions", max_w=260))
add(tile(310, 470, "cli", "Team lead setup", node_id="shell-lead", parent_id="cloud-shell",
         sublabel="Team or cohort setup", max_w=240))

add(zone(650, 72, 560, 790, "vm-dev01 on the private datacenter", kind="group", zone_id="dev-vm",
         subtitle="Private workstation; members do C1-C10"))
add(tile(930, 190, "dev", "VS Code + Copilot", node_id="vscode", parent_id="dev-vm",
         sublabel="C3 assessment; C6 modernization", max_w=220))
add(tile(930, 330, "code", "C5 archetype", node_id="c5", parent_id="dev-vm",
         sublabel="Adapt, preview and azd provision", max_w=220))
add(tile(930, 470, "app", "Local .NET 10 build", node_id="dotnet", parent_id="dev-vm",
         sublabel="Build and test before publish", max_w=220))
add(tile(930, 610, "cont", "C6 image publish", node_id="c6", parent_id="dev-vm",
         sublabel=".NET SDK publish to ACR", max_w=220))
add(tile(930, 750, "mi", "C7 gate and validation", node_id="c7", parent_id="dev-vm",
         sublabel="Prerequisites before go-live", max_w=250))

add(zone(1270, 72, 620, 790, "Azure application platform", kind="group", zone_id="azure-app",
         subtitle="Private endpoints; managed identities"))
add(tile(1580, 190, "acr", "ACR Premium", node_id="acr", parent_id="azure-app",
         sublabel="contoso-university image", max_w=220))
add(tile(1580, 330, "kv", "Key Vault", node_id="kv", parent_id="azure-app",
         sublabel="Database connection secret", max_w=220))
add(tile(1580, 470, "app", "App Service Linux", node_id="app-service", parent_id="azure-app",
         sublabel="Placeholder until C7 go-live", max_w=220))
add(tile(1580, 610, "sqlmi", "SQL Managed Instance", node_id="sqlmi", parent_id="azure-app",
         sublabel="Replication and cutover target", max_w=220))
add(tile(1580, 750, "ai", "Application Insights", node_id="appi", parent_id="azure-app",
         sublabel="OpenTelemetry telemetry", max_w=220))

add(flow([(338, 190), (902, 190)], step=1, style="sync",
         source_id="shell-preflight", target_id="vscode", label="Step 1"))
add(flow([(902, 190), (700, 190), (700, 470), (902, 470)], step=2, style="sync",
         source_id="vscode", target_id="dotnet", label="C3-C6"))
add(flow([(958, 470), (1100, 470), (1100, 610), (958, 610)], step=3, style="sync",
         source_id="dotnet", target_id="c6", label="C6"))
add(flow([(958, 610), (1230, 610), (1230, 190), (1552, 190)], step=4, style="async",
         source_id="c6", target_id="acr", label="private publish"))
add(flow([(958, 750), (1245, 750), (1245, 470), (1552, 470)], step=5, style="sync",
         source_id="c7", target_id="app-service", label="C7 switch"))
add(flow([(1608, 470), (1810, 470), (1810, 610), (1608, 610)], step=6, style="private",
         source_id="app-service", target_id="sqlmi"))

add(dataflow_key(
    30, 910, 1860,
    [
        (1, "Cloud Shell is used for repository and pipeline setup."),
        (2, "vm-dev01 is the one workstation for C1-C10."),
        (3, "C6 publishes the container image through the private network."),
        (4, "ACR stores the C6 image; C6 is publish only."),
        (5, "C7 validates, gates and switches App Service to the modernized image."),
        (6, "The live app reaches SQL MI through private connectivity."),
    ],
    title="Working locations and go-live (numbered steps are procedural, not invented traffic)",
    cols=3,
))

out = Path(os.environ.get("DIAGRAM_OUT", repo / "diagram-out"))
finish("diagram-12-working-locations-go-live",
       "Where you work: Cloud Shell, vm-dev01 and App Service",
       out_dir=out, footer="Partner Modernization Factory",
       description="Execution locations and the distinct C5, C6 and C7 milestones.",
       style="aac")
