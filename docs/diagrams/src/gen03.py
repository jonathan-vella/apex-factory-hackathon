"""Foundation, vending and archetype placement."""

import os
import sys
from pathlib import Path

root = os.environ.get("APEX_DIAGRAMS_ROOT") or os.environ.get("APEX_PLUGIN_ROOT") or os.environ.get("PLUGIN_ROOT")
copilot_home = Path(os.environ.get("COPILOT_HOME", Path.home() / ".copilot"))
repo = Path(__file__).resolve().parents[3]
candidates = [
    *( [Path(root) / "skills/apex-python-diagrams/scripts",
        Path(root) / "plugins/apex-diagrams/skills/apex-python-diagrams/scripts",
        Path(root).parent / "apex-diagrams/skills/apex-python-diagrams/scripts"] if root else [] ),
    *sorted((copilot_home / "installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    *sorted((Path.home() / ".copilot/installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    repo / "plugins/apex-diagrams/skills/apex-python-diagrams/scripts",
    repo / ".github/skills/apex-python-diagrams/scripts",
]
scripts = next((p for p in candidates if (p / "dlib.py").is_file()), None)
if scripts is None:
    raise SystemExit("APEX diagrams skill not found")
sys.path.insert(0, str(scripts))
from dlib import *  # noqa: E402,F403


def main():
    reset()
    add(zone(30, 85, 560, 790, "Step 2 · Foundation", kind="sub",
             zone_id="step-foundation", subtitle="Team lead · T-7 · once per team"))
    add(zone(55, 145, 510, 310, "mg-factory hierarchy", kind="rg",
             zone_id="foundation-mg", parent_id="step-foundation",
             subtitle="Tenant Root → mg-factory → Platform / Corp"))
    add(tile(155, 260, "mg", "mg-factory-platform",
             node_id="mg-platform", parent_id="foundation-mg", sublabel="Shared subscription", max_w=170))
    add(tile(385, 260, "mg", "mg-factory-corp",
             node_id="mg-corp", parent_id="foundation-mg", sublabel="Member subscriptions"))

    add(zone(55, 470, 510, 280, "Shared services subscription", kind="rg",
             zone_id="shared-services", parent_id="step-foundation",
             subtitle="Placed under Platform"))
    add(tile(155, 580, "fw", "Azure Firewall Standard",
             node_id="firewall", parent_id="shared-services", sublabel="vnet-hub · DNS proxy"))
    add(tile(290, 580, "dns", "Central private DNS",
             node_id="dns-zones", parent_id="shared-services", sublabel="4 hub-linked zones"))
    add(tile(425, 580, "law", "log-management",
             node_id="law", parent_id="shared-services", sublabel="Central diagnostics"))
    add(tile(290, 680, "mi", "id-sqlmi-directory",
             node_id="sqlmi-id", parent_id="shared-services", sublabel="Separate Graph grant"))

    add(zone(630, 85, 680, 790, "Step 4 · Vending", kind="sub",
             zone_id="step-vending", subtitle="Team lead · T-1 · every workload"))
    add(zone(655, 145, 630, 510, "Member workload subscription", kind="rg",
             zone_id="workload", parent_id="step-vending",
             subtitle="Moved under mg-factory-corp"))
    add(tile(755, 270, "sub", "Subscription + budget",
             node_id="subscription", parent_id="workload", sublabel="$500 · 80% alert"))
    add(tile(955, 270, "vnet", "vnet-spoke",
             node_id="spoke", parent_id="workload", sublabel="10.20.n.0/24"))
    add(tile(1155, 270, "vm", "Existing datacenter",
             node_id="datacenter", parent_id="workload", sublabel="10.10.n.0/24"))
    add(tile(755, 430, "peer", "Hub peerings",
             node_id="peerings", parent_id="workload", sublabel="Datacenter + spoke"))
    add(tile(955, 430, "rt", "Routes + DNS",
             node_id="routes", parent_id="workload", sublabel="Firewall next hop"))
    add(tile(1155, 430, "fwp", "Firewall rules",
             node_id="firewall-rules", parent_id="workload", sublabel="rcg-member-n"))
    add(tile(955, 560, "arc", "Readiness gate",
             node_id="readiness", parent_id="workload", sublabel="Arc + VNet checked"))

    add(zone(1350, 85, 540, 790, "C5 · CoE archetype", kind="sub",
             zone_id="step-c5", subtitle="Member · azd provision on Day 1"))
    add(zone(1375, 145, 490, 510, "Existing member vended network", kind="rg",
             zone_id="c5-network", parent_id="step-c5",
             subtitle="No new network is created"))
    add(tile(1500, 300, "app", "App Service",
             node_id="app", parent_id="c5-network", sublabel="Public web front end"))
    add(tile(1700, 300, "sqlmi", "SQL Managed Instance",
             node_id="sqlmi", parent_id="c5-network", sublabel="No public endpoint"))
    add(tile(1500, 470, "pe", "Private endpoints",
             node_id="pes", parent_id="c5-network", sublabel="ACR · Blob · KV · SB"))
    add(tile(1700, 470, "blob", "Teaching uploads",
             node_id="blob", parent_id="c5-network", sublabel="Standard hostname"))

    add(flow([(590, 300), (630, 300)], step=1, style="sync",
             source_id="step-foundation", target_id="step-vending",
             label="Foundation precedes vending"))
    add(flow([(1310, 300), (1350, 300)], step=2, style="sync",
             source_id="step-vending", target_id="step-c5",
             label="C5 consumes existing spoke"))
    add(dataflow_key(30, 920, 1860, [
        (1, "Foundation (Step 2) is deployed once by the team lead at T-7."),
        (2, "Vending (Step 4) precedes C5; C5 consumes the existing vended spoke."),
        ("A", "Arrows show procedure and ownership, not network traffic."),
    ], title="Lifecycle and ownership", cols=3))

    out = Path(os.environ.get("DIAGRAM_OUT", ""))
    kwargs = {"out_dir": out} if str(out) else {}
    finish("diagram-03-alz-lite-and-vending",
           "Foundation, vending and archetype placement",
           footer="Partner Modernization Factory | Step 2 → Step 4 → C5",
           description="Foundation ownership, member vending, and C5 deployment of the CoE archetype.",
           style="aac", **kwargs)


if __name__ == "__main__":
    main()
