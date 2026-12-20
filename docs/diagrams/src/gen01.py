"""Generate the kit scope overview in the APEX diagrams skill's AAC style."""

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
    raise SystemExit("APEX diagrams skill not found. Install apex-diagrams or set APEX_DIAGRAMS_ROOT.")
sys.path.insert(0, str(scripts))

from dlib import (
    AAC_INK,
    AAC_MUTED,
    add,
    dataflow_key,
    finish,
    flow,
    reset,
    t,
    tile,
    zone,
)

reset()
add(zone(
    30, 72, 1860, 842, "Team Microsoft Entra tenant",
    kind="group", zone_id="tenant", icon_key="ten",
    subtitle="Documented kit scopes; dedicated non-production lab",
))
add(t(100, 204, "n members = n + 1 subscriptions", 16, "700", AAC_INK, mw=600))
add(t(100, 230, "The team lead also has a workload subscription.", 14, fill=AAC_MUTED, mw=600))
add(t(100, 253, "All subscriptions are pre-created.", 14, fill=AAC_MUTED, mw=600))

add(tile(960, 142, "mg", "Tenant Root Group", node_id="mg-root", parent_id="tenant", max_w=220))
add(tile(960, 260, "mg", "mg-factory", node_id="mg-factory", parent_id="tenant", max_w=220))
add(tile(
    450, 375, "mg", "mg-factory-platform",
    node_id="mg-platform", parent_id="tenant",
    sublabel="Shared platform scope", max_w=240,
))
add(tile(
    1380, 375, "mg", "mg-factory-corp",
    node_id="mg-corp", parent_id="tenant",
    sublabel="Workload scope", max_w=220,
))
add(tile(
    1660, 375, "pol", "Core policies",
    node_id="policies", parent_id="tenant",
    sublabel="Assigned at Corp", max_w=190,
))

add(zone(
    60, 490, 780, 404, "Shared services subscription",
    kind="sub", zone_id="sub-shared", parent_id="tenant",
    subtitle="One per team; placed in Platform by foundation",
))
add(zone(80, 548, 350, 324, "rg-hub", kind="rg", zone_id="rg-hub", parent_id="sub-shared"))
add(zone(100, 605, 310, 137, "vnet-hub", kind="vnet", zone_id="vnet-hub", parent_id="rg-hub"))
add(tile(
    255, 669, "fw", "Azure Firewall",
    node_id="firewall", parent_id="vnet-hub",
    sublabel="Standard; DNS proxy", max_w=240,
))
add(tile(
    255, 790, "dns", "Central private DNS zones",
    node_id="dns", parent_id="rg-hub",
    sublabel="Blob, Service Bus, ACR, Key Vault", max_w=270,
))
add(zone(
    450, 548, 370, 324, "rg-management",
    kind="rg", zone_id="rg-management", parent_id="sub-shared",
))
add(tile(
    635, 643, "law", "log-management",
    node_id="log-management", parent_id="rg-management",
    sublabel="Central Log Analytics", max_w=290,
))
add(tile(
    635, 773, "mi", "id-sqlmi-directory",
    node_id="sqlmi-directory", parent_id="rg-management",
    sublabel="SQL MI directory identity", max_w=290,
))

add(zone(
    900, 490, 960, 290, "Member workload subscription",
    kind="sub", zone_id="sub-member", parent_id="tenant",
    subtitle="One per member; moved under Corp by vending",
))
add(zone(
    920, 548, 280, 210, "rg-datacenter",
    kind="rg", zone_id="rg-datacenter", parent_id="sub-member",
))
add(tile(
    1060, 646, "vm", "vm-app01 + vm-dev01",
    node_id="datacenter-vms", parent_id="rg-datacenter",
    sublabel="Step 3: datacenter readiness", max_w=240,
))
add(zone(
    1220, 548, 290, 210, "rg-spoke",
    kind="rg", zone_id="rg-spoke", parent_id="sub-member",
))
add(tile(
    1365, 646, "vnet", "vnet-spoke",
    node_id="vnet-spoke", parent_id="rg-spoke",
    sublabel="Step 4: vending", max_w=240,
))
add(zone(
    1530, 548, 310, 210, "rg-university-<suffix>",
    kind="rg", zone_id="rg-university", parent_id="sub-member",
))
add(tile(
    1685, 646, "app", "CoE archetype",
    node_id="archetype", parent_id="rg-university",
    sublabel="Deployed in C5", max_w=240,
))
add(zone(
    900, 814, 960, 80, "Additional workload subscriptions",
    kind="sub", zone_id="sub-additional", parent_id="tenant",
    subtitle="Same pattern for every other member; n workload subscriptions in total",
))

# These relationships describe scope hierarchy, repetition and policy assignment, not traffic.
add(flow([(960, 193), (960, 234)], step=1, source_id="mg-root", target_id="mg-factory"))
add(flow([(960, 312), (960, 337), (450, 337), (450, 349)], step=2, source_id="mg-factory", target_id="mg-platform"))
add(flow([(960, 312), (960, 337), (1380, 337), (1380, 349)], step=3, source_id="mg-factory", target_id="mg-corp"))
add(flow([(450, 442), (450, 490)], step=4, source_id="mg-platform", target_id="sub-shared"))
add(flow([(1380, 442), (1380, 490)], step=5, source_id="mg-corp", target_id="sub-member"))
add(flow([(1380, 780), (1380, 814)], step=6, style="async", source_id="sub-member", target_id="sub-additional"))
add(flow([(1634, 375), (1406, 375)], step=7, style="async", source_id="policies", target_id="mg-corp"))
add(dataflow_key(
    30, 936, 1860,
    [
        (1, "Tenant Root Group contains mg-factory."),
        (2, "Platform management group is under mg-factory."),
        (3, "Corp management group is under mg-factory."),
        (4, "Foundation places the shared subscription (Step 2)."),
        (5, "Vending places workload subscriptions (Step 4)."),
        (6, "Repeat the workload pattern for every member."),
        (7, "Core policies at Corp are inherited by workloads."),
    ],
    title="Scope hierarchy and repetition (not network traffic)",
    cols=4,
))

out = Path(os.environ.get("DIAGRAM_OUT", Path(tempfile.gettempdir()) / "diagram-out"))
finish(
    "diagram-01-tenant-mg-subscriptions",
    "Tenant, management groups and subscriptions",
    out_dir=out,
    footer="Partner Modernization Factory | Non-production lab",
    description="Documented kit hierarchy, not live inventory: Tenant Root Group, mg-factory, Platform and Corp, one shared subscription and n member workload subscriptions.",
    style="aac",
)
