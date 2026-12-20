"""Generate the C5 archetype placement diagram in AAC style."""

import os
import sys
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
        ]
        if root else []
    ),
    *sorted((copilot_home / "installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    *sorted((Path.home() / ".copilot" / "installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    repo / "plugins" / "apex-diagrams" / "skills" / "apex-python-diagrams" / "scripts",
    repo / ".github" / "skills" / "apex-python-diagrams" / "scripts",
]
scripts = next((path for path in candidates if (path / "dlib.py").is_file()), None)
if scripts is None:
    raise SystemExit("APEX diagrams skill not found.")
sys.path.insert(0, str(scripts))

from dlib import add, dataflow_key, finish, flow, reset, tile, zone


reset()

add(zone(
    30, 82, 1860, 720,
    "Member workload subscription",
    kind="sub", zone_id="sub-member",
    subtitle="Vended spoke and C5 workload scope",
))

add(zone(
    60, 150, 520, 650,
    "rg-spoke",
    kind="rg", zone_id="rg-spoke", parent_id="sub-member",
    subtitle="Existing network created by vending in Step 4",
))
add(zone(
    85, 210, 470, 280,
    "vnet-spoke",
    kind="vnet", zone_id="vnet-spoke", parent_id="rg-spoke",
    subtitle="10.20.<n>.0/24",
))
add(zone(
    105, 260, 430, 62,
    "snet-app  10.20.<n>.0/26",
    kind="subnet", zone_id="snet-app", parent_id="vnet-spoke",
    subtitle="Microsoft.Web/serverFarms delegation",
))
add(zone(
    105, 332, 430, 82,
    "snet-pe  10.20.<n>.64/26",
    kind="subnet", zone_id="snet-pe", parent_id="vnet-spoke",
))
add(zone(
    105, 424, 430, 62,
    "snet-sqlmi  10.20.<n>.128/26",
    kind="subnet", zone_id="snet-sqlmi", parent_id="vnet-spoke",
    subtitle="Microsoft.Sql/managedInstances delegation",
))
add(tile(180, 530, "pe", "Private endpoint", node_id="pe-acr", parent_id="rg-spoke", sublabel="pe-acr", max_w=170))
add(tile(320, 530, "pe", "Private endpoint", node_id="pe-blob", parent_id="rg-spoke", sublabel="pe-blob", max_w=170))
add(tile(460, 530, "pe", "Private endpoint", node_id="pe-sb", parent_id="rg-spoke", sublabel="pe-sb", max_w=170))
add(tile(180, 660, "pe", "Private endpoint", node_id="pe-kv", parent_id="rg-spoke", sublabel="pe-kv", max_w=170))
add(tile(320, 660, "kv", "Key Vault", node_id="kv-owned", parent_id="rg-spoke", sublabel="Public access disabled", max_w=170))

add(zone(
    620, 150, 1240, 650,
    "rg-university-<suffix>",
    kind="rg", zone_id="rg-university", parent_id="sub-member",
    subtitle="C5 deploys this resource group and workload resources",
))

add(tile(790, 275, "app", "App Service", node_id="app", parent_id="rg-university", sublabel="Linux P0v3; public HTTPS", max_w=220))
add(tile(790, 430, "acr", "ACR Premium", node_id="acr", parent_id="rg-university", sublabel="Public access disabled", max_w=220))
add(tile(790, 585, "blob", "Blob Storage", node_id="blob", parent_id="rg-university", sublabel="teaching-materials", max_w=220))
add(tile(790, 720, "sb", "Service Bus Premium", node_id="sb", parent_id="rg-university", sublabel="queue notifications", max_w=220))

add(tile(1120, 275, "asp", "App Service plan", node_id="asp", parent_id="rg-university", sublabel="Linux P0v3", max_w=220))
add(tile(1120, 430, "kv", "Key Vault", node_id="kv", parent_id="rg-university", sublabel="Secret written in C7", max_w=220))
add(tile(1120, 585, "sqlmi", "SQL Managed Instance", node_id="sqlmi", parent_id="rg-university", sublabel="GP_Gen5; 4 vCores", max_w=220))
add(tile(1120, 720, "ai", "Application Insights", node_id="ai", parent_id="rg-university", sublabel="Workspace-based", max_w=220))

add(tile(1450, 275, "mi", "App UAMI", node_id="app-identity", parent_id="rg-university", sublabel="id-university-<suffix>", max_w=220))
add(zone(
    620, 820, 1240, 92, "Shared services (existing)",
    kind="sub", zone_id="shared-services",
    subtitle="Foundation-owned references",
))
add(tile(1450, 848, "law", "Central Log Analytics", node_id="law", parent_id="shared-services", sublabel="log-management", max_w=220))
add(tile(1120, 848, "mi", "SQL MI directory identity", node_id="directory-identity", parent_id="shared-services", sublabel="id-sqlmi-directory", max_w=220))

add(flow([(535, 300), (610, 300), (610, 275), (762, 275)], step=1, style="private", source_id="snet-app", target_id="app", label="VNet integration"))
add(flow([(535, 366), (575, 366), (575, 430), (762, 430)], step=2, style="private", source_id="snet-pe", target_id="acr", label="Private endpoint"))
add(flow([(535, 366), (575, 366), (575, 585), (762, 585)], step=3, style="private", source_id="snet-pe", target_id="blob"))
add(flow([(535, 366), (600, 366), (600, 720), (762, 720)], step=4, style="private", source_id="snet-pe", target_id="sb"))
add(flow([(535, 366), (605, 366), (605, 390), (1030, 390), (1030, 430), (1092, 430)], step=5, style="private", source_id="snet-pe", target_id="kv"))
add(flow([(535, 455), (590, 455), (590, 670), (1015, 670), (1015, 585), (1092, 585)], step=6, style="private", source_id="snet-sqlmi", target_id="sqlmi"))
add(flow([(818, 275), (950, 275), (950, 205), (1300, 205), (1300, 275), (1422, 275)], step=7, style="sync", source_id="app", target_id="app-identity"))
add(flow([(1148, 585), (1280, 585), (1280, 848), (1148, 848)], step=8, style="sync", source_id="sqlmi", target_id="directory-identity"))
add(flow([(1148, 720), (1255, 720), (1255, 785), (1780, 785), (1780, 848), (1478, 848)], step=9, style="sync", source_id="ai", target_id="law"))

add(dataflow_key(
    30, 924, 1860,
    [
        (1, "The App Service app integrates with snet-app."),
        (2, "ACR private endpoint is attached in snet-pe."),
        (3, "Blob private endpoint is attached in snet-pe."),
        (4, "Service Bus private endpoint is attached in snet-pe."),
        (5, "Key Vault private endpoint is attached in snet-pe."),
        (6, "SQL MI is injected into snet-sqlmi."),
        (7, "App UAMI: AZURE_CLIENT_ID, data and pull."),
        (8, "The separate shared directory identity serves SQL MI lookup."),
        (9, "Application Insights uses the central workspace."),
    ],
    title="C5 placement and relationships (numbered arrows; not all traffic is private)",
    cols=4,
))

out = Path(os.environ.get("DIAGRAM_OUT", "diagram-out"))
finish(
    "diagram-08-archetype-placement",
    "CoE archetype placement in the vended spoke",
    out_dir=out,
    footer="Partner Modernization Factory | C5",
    description="C5 consumes existing vended subnets and private endpoint resources; no new spoke network is created.",
    style="aac",
)
