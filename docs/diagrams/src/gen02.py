"""Render the documented end-to-end kit architecture with APEX AAC."""

import os
import sys
import tempfile
from pathlib import Path

root = os.environ.get("APEX_DIAGRAMS_ROOT") or os.environ.get("APEX_PLUGIN_ROOT") or os.environ.get("PLUGIN_ROOT")
copilot_home = Path(os.environ.get("COPILOT_HOME", Path.home() / ".copilot"))
repo = Path(__file__).resolve().parents[3]
candidates = [
    *(
        [
            Path(root) / "skills" / "apex-python-diagrams" / "scripts",
            Path(root) / "plugins" / "apex-diagrams" / "skills" / "apex-python-diagrams" / "scripts",
            Path(root).parent / "apex-diagrams" / "skills" / "apex-python-diagrams" / "scripts",
        ] if root else []
    ),
    *sorted((copilot_home / "installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    *sorted((Path.home() / ".copilot" / "installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    repo / "plugins" / "apex-diagrams" / "skills" / "apex-python-diagrams" / "scripts",
    repo / ".github" / "skills" / "apex-python-diagrams" / "scripts",
]
scripts = next((path for path in candidates if (path / "dlib.py").is_file()), None)
if scripts is None:
    raise SystemExit("Install apex-diagrams or set APEX_DIAGRAMS_ROOT.")
sys.path.insert(0, str(scripts))

from dlib import AAC_INK, AAC_MUTED, add, dataflow_key, finish, flow, reset, t, tile, zone

reset()
add(zone(30, 72, 1280, 300, "Shared services subscription", kind="sub", zone_id="shared",
         subtitle="One per team; foundation at Step 2 (T-7)"))
add(zone(50, 130, 730, 224, "rg-hub", kind="rg", zone_id="hub-rg", parent_id="shared"))
add(zone(70, 180, 330, 152, "vnet-hub", kind="vnet", zone_id="hub", parent_id="hub-rg"))
add(tile(235, 253, "fw", "Azure Firewall Standard", node_id="firewall", parent_id="hub",
         sublabel="DNS proxy; inspected transit", max_w=270))
add(tile(600, 253, "dns", "Central private DNS zones", node_id="dns", parent_id="hub-rg",
         sublabel="Blob, Service Bus, ACR, Key Vault", max_w=270))
add(zone(800, 130, 490, 224, "rg-management", kind="rg", zone_id="management", parent_id="shared"))
add(tile(930, 235, "law", "log-management", node_id="law", parent_id="management",
         sublabel="Central Log Analytics", max_w=210))
add(tile(1150, 235, "mi", "id-sqlmi-directory", node_id="directory", parent_id="management",
         sublabel="SQL MI directory lookup", max_w=210))
add(zone(1420, 150, 450, 120, "External browser", kind="group", zone_id="browser",
         subtitle="Public HTTPS access to the website"))
add(t(1440, 232, "Website access is a documented exception.", 12, fill=AAC_MUTED, mw=410))

add(zone(30, 420, 1860, 466, "Member workload subscription", kind="sub", zone_id="member",
         subtitle="Repeated per member in the team tenant; datacenter Step 3, spoke vended Step 4"))
add(zone(50, 478, 520, 345, "rg-datacenter", kind="rg", zone_id="dc-rg", parent_id="member"))
add(zone(70, 520, 480, 281, "vnet-datacenter", kind="vnet", zone_id="dc", parent_id="dc-rg"))
add(tile(185, 585, "vm", "vm-dev01", node_id="dev", parent_id="dc",
         sublabel="Windows 11; development tools", max_w=210))
add(tile(435, 585, "vm", "vm-app01", node_id="legacy", parent_id="dc",
         sublabel="Legacy IIS + SQL Server 2022", max_w=210))
add(tile(185, 720, "bas", "Bastion Standard", node_id="bastion", parent_id="dc",
         sublabel="Private RDP access", max_w=210))
add(tile(435, 720, "nat", "NAT Gateway", node_id="nat", parent_id="dc",
         sublabel="Datacenter internet egress", max_w=210))
add(zone(630, 478, 385, 345, "rg-spoke", kind="rg", zone_id="spoke-rg", parent_id="member"))
add(zone(650, 520, 345, 281, "vnet-spoke", kind="vnet", zone_id="spoke", parent_id="spoke-rg"))
add(zone(670, 570, 305, 58, "snet-sqlmi", kind="subnet", zone_id="snet-sqlmi", parent_id="spoke",
         subtitle="Delegated to SQL Managed Instance"))
add(zone(670, 642, 305, 58, "snet-pe", kind="subnet", zone_id="snet-pe", parent_id="spoke",
         subtitle="Private endpoints for four backends"))
add(zone(670, 714, 305, 64, "snet-app", kind="subnet", zone_id="snet-app", parent_id="spoke",
         subtitle="Outbound App Service integration"))
add(zone(1080, 478, 790, 345, "rg-university-<suffix>", kind="rg", zone_id="university", parent_id="member",
         subtitle="C5: CoE archetype uses existing vended subnets"))
for cx, cy, key, label, sublabel, nid in [
    (1200, 560, "app", "App Service Linux", "C7: modernized app goes live", "app"),
    (1410, 560, "acr", "ACR Premium", "C6: SDK container image", "acr"),
    (1660, 560, "ai", "Application Insights", "Entra telemetry", "ai"),
    (1200, 730, "sqlmi", "SQL Managed Instance", "C7: database cutover", "sqlmi"),
    (1400, 730, "blob", "Blob Storage", "Teaching materials", "blob"),
    (1580, 730, "sb", "Service Bus Premium", "Notifications queue", "sb"),
    (1760, 730, "kv", "Key Vault", "Connection secret", "kv"),
]:
    add(tile(cx, cy, key, label, node_id=nid, parent_id="university", sublabel=sublabel, max_w=190))

add(flow([(400, 310), (420, 310), (420, 390), (40, 390), (40, 560), (70, 560)],
         step=1, style="private", bidirectional=True, source_id="hub", target_id="dc"))
add(flow([(400, 325), (600, 325), (600, 405), (822, 405), (822, 520)],
         step=2, style="private", bidirectional=True, source_id="hub", target_id="spoke"))
add(flow([(574, 253), (400, 253)], step=3, style="dns", source_id="dns", target_id="hub"))
add(flow([(975, 603), (1005, 603), (1005, 685), (1200, 685), (1200, 704)],
         step=4, style="private", source_id="snet-sqlmi", target_id="sqlmi"))
add(flow([(1200, 640), (1200, 650), (1065, 650), (1065, 746), (975, 746)],
         step=5, style="private", source_id="app", target_id="snet-app"))
add(flow([(975, 670), (1080, 670)],
         step=6, style="private", source_id="snet-pe", target_id="university"))
add(flow([(1420, 210), (1330, 210), (1330, 395), (1065, 395), (1065, 550), (1174, 550)],
         step=7, source_id="browser", target_id="app"))
add(flow([(550, 625), (590, 625), (590, 848), (1200, 848), (1200, 803)],
         step=8, style="async", source_id="legacy", target_id="sqlmi"))
add(t(60, 872, "Lifecycle: Step 2 foundation | Step 3 datacenter | Step 4 vending | C5 archetype | C6 modernize + publish | C7 cut over + go live",
      13, "700", AAC_INK, mw=1780))
add(dataflow_key(30, 910, 1860, [
    (1, "Hub peering to datacenter; no direct spoke peering."),
    (2, "Hub peering to spoke; transit uses the firewall."),
    (3, "Central private DNS zone link to the hub."),
    (4, "SQL MI binds to its delegated subnet."),
    (5, "App Service outbound VNet integration."),
    (6, "Private endpoints: ACR, Blob, Service Bus, Key Vault."),
    (7, "Public HTTPS to the website (documented exception)."),
    (8, "C7 MI link: source replication over hub transit."),
], title="Connectivity and bindings; dashed arrow is the migration path", cols=4))
finish(
    "diagram-02-end-to-end-overview",
    "From simulated datacenter to modernized application",
    out_dir=Path(os.environ.get("DIAGRAM_OUT", Path(tempfile.gettempdir()) / "diagram-out")),
    footer="Partner Modernization Factory | Non-production lab",
    description="Documented kit architecture, not live inventory. The modernized app first runs on App Service at the end of C7.",
    style="aac",
)
