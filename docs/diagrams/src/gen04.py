"""Hub and spoke routing."""

import os, sys
from pathlib import Path

root = os.environ.get("APEX_DIAGRAMS_ROOT") or os.environ.get("APEX_PLUGIN_ROOT") or os.environ.get("PLUGIN_ROOT")
copilot_home = Path(os.environ.get("COPILOT_HOME", Path.home() / ".copilot"))
repo = Path(__file__).resolve().parents[3]
candidates = [
    *([Path(root)/"skills/apex-python-diagrams/scripts", Path(root)/"plugins/apex-diagrams/skills/apex-python-diagrams/scripts", Path(root).parent/"apex-diagrams/skills/apex-python-diagrams/scripts"] if root else []),
    *sorted((copilot_home/"installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    *sorted((Path.home()/".copilot/installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    repo/"plugins/apex-diagrams/skills/apex-python-diagrams/scripts",
    repo/".github/skills/apex-python-diagrams/scripts",
]
scripts = next((p for p in candidates if (p/"dlib.py").is_file()), None)
if scripts is None: raise SystemExit("APEX diagrams skill not found")
sys.path.insert(0, str(scripts))
from dlib import *  # noqa: E402,F403


def main():
    reset()
    add(zone(620, 75, 680, 210, "Shared services subscription", kind="sub",
             zone_id="sub-shared", subtitle="rg-hub · vnet-hub 10.100.0.0/16"))
    add(zone(640, 125, 640, 140, "rg-hub", kind="rg",
             zone_id="rg-hub", parent_id="sub-shared"))
    add(tile(800, 198, "fw", "afw-hub",
             node_id="fw-hub", parent_id="rg-hub",
             sublabel="Standard; 10.100.0.4"))
    add(tile(1050, 198, "dns", "Private DNS",
             node_id="dns-hub", parent_id="rg-hub",
             sublabel="4 private DNS zones"))

    add(zone(30, 330, 740, 510, "Member workload subscription", kind="sub",
             zone_id="sub-member", subtitle="Repeated for each member"))
    add(zone(55, 375, 690, 430, "rg-datacenter", kind="rg",
             zone_id="rg-dc", parent_id="sub-member"))
    add(zone(80, 420, 640, 350, "vnet-datacenter", kind="vnet",
             zone_id="vnet-dc", parent_id="rg-dc", subtitle="10.10.n.0/24"))
    add(zone(80, 495, 450, 260, "snet-servers", kind="subnet",
             zone_id="snet-servers", parent_id="vnet-dc",
             subtitle="10.10.n.0/25 · rt-servers → afw-hub"))
    add(tile(210, 610, "vm", "vm-app01",
             node_id="vm-app", parent_id="snet-servers", sublabel="10.10.n.4; SQL 2022"))
    add(tile(410, 610, "vm", "vm-dev01",
             node_id="vm-dev", parent_id="snet-servers", sublabel="10.10.n.5; tools"))
    add(tile(610, 560, "nat", "NAT Gateway",
             node_id="nat-dc", parent_id="vnet-dc", sublabel="Internet egress only"))

    add(zone(1150, 330, 740, 510, "Member workload subscription", kind="sub",
             zone_id="sub-spoke", subtitle="Repeated for each member"))
    add(zone(1175, 375, 690, 430, "rg-spoke", kind="rg",
             zone_id="rg-spoke", parent_id="sub-spoke"))
    add(zone(1200, 420, 640, 350, "vnet-spoke", kind="vnet",
             zone_id="vnet-spoke", parent_id="rg-spoke", subtitle="10.20.n.0/24"))
    add(tile(1330, 560, "subnet", "snet-app",
             node_id="snet-app", parent_id="vnet-spoke", sublabel="10.20.n.0/26"))
    add(tile(1520, 560, "pe", "snet-pe",
             node_id="snet-pe", parent_id="vnet-spoke", sublabel="10.20.n.64/26"))
    add(tile(1710, 560, "sqlmi", "snet-sqlmi",
             node_id="snet-sqlmi", parent_id="vnet-spoke", sublabel="10.20.n.128/26"))

    add(flow([(772, 198), (580, 198), (580, 280), (550, 280), (550, 420)], step=1,
             style="private", source_id="fw-hub", target_id="vnet-dc",
             label="Datacenter peering"))
    add(flow([(828, 198), (900, 198), (900, 280), (1510, 280), (1510, 420)], step=2,
             style="private", source_id="fw-hub", target_id="vnet-spoke",
             label="Spoke peering"))
    add(flow([(182, 610), (10, 610), (10, 300), (720, 300), (720, 198), (772, 198)], step=3,
             style="private", source_id="vm-app", target_id="fw-hub",
             label="MI link"))
    add(flow([(1330, 624), (1330, 650), (1620, 650), (1620, 310), (900, 310), (900, 198), (828, 198)], step=4,
             style="private", source_id="snet-app", target_id="fw-hub"))
    add(dataflow_key(30, 872, 1860, [
        (1, "Hub firewall transits both connected VNet paths."),
        (2, "Spoke and datacenter are peered to the hub, not to each other."),
        (3, "vm-app01 → firewall → snet-sqlmi carries the MI link."),
        (4, "Spoke routes with 0.0.0.0/0 use the firewall."),
        ("A", "NAT Gateway provides datacenter internet egress separately."),
    ], title="Network relationships", cols=3))

    out = Path(os.environ.get("DIAGRAM_OUT", ""))
    kwargs = {"out_dir": out} if str(out) else {}
    finish("diagram-04-hub-and-spoke-routing",
           "Datacenter-to-spoke traffic crosses the hub firewall",
           footer="Partner Modernization Factory | Peering + UDR + Firewall",
           description="Hub transit with separate datacenter NAT egress.",
           style="aac", **kwargs)


if __name__ == "__main__":
    main()
