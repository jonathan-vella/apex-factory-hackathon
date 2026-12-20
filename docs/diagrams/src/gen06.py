"""Bastion versus NAT."""

import os, sys
from pathlib import Path

root = os.environ.get("APEX_DIAGRAMS_ROOT") or os.environ.get("APEX_PLUGIN_ROOT") or os.environ.get("PLUGIN_ROOT")
copilot_home = Path(os.environ.get("COPILOT_HOME", Path.home()/".copilot"))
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
    add(zone(30, 85, 910, 790, "Inbound administration", kind="group",
             zone_id="lane-inbound",
             subtitle="Bastion Standard · public endpoint, private RDP"))
    add(zone(55, 145, 580, 680, "vnet-datacenter", kind="vnet",
             zone_id="vnet-admin", parent_id="lane-inbound",
             subtitle="10.10.n.0/24"))
    add(zone(80, 205, 550, 170, "AzureBastionSubnet", kind="subnet",
             zone_id="sub-bastion", parent_id="vnet-admin",
             subtitle="10.10.n.192/26"))
    add(tile(260, 310, "pip", "pip-bas-datacenter",
             node_id="pip-bastion", parent_id="sub-bastion",
             sublabel="Standard · Bastion endpoint", max_w=250))
    add(tile(520, 310, "bas", "bas-datacenter",
             node_id="bastion", parent_id="sub-bastion",
             sublabel="Bastion Standard"))
    add(zone(650, 205, 240, 170, "Member workstation", kind="group",
             zone_id="laptop", parent_id="lane-inbound",
             subtitle="Portal or native RDP"))

    add(zone(80, 420, 550, 340, "snet-servers", kind="subnet",
             zone_id="snet-admin", parent_id="vnet-admin",
             subtitle="10.10.n.0/25 · NSG allows RDP from Bastion"))
    add(tile(330, 590, "vm", "vm-app01",
             node_id="vm-app", parent_id="snet-admin", sublabel="10.10.n.4"))
    add(tile(560, 590, "vm", "vm-dev01",
             node_id="vm-dev", parent_id="snet-admin", sublabel="10.10.n.5"))

    add(zone(980, 85, 910, 790, "Outbound egress", kind="group",
             zone_id="lane-egress",
             subtitle="NAT Gateway · source NAT, no inbound service"))
    add(zone(1005, 145, 860, 680, "vnet-datacenter", kind="vnet",
             zone_id="vnet-egress", parent_id="lane-egress",
             subtitle="10.10.n.0/24"))
    add(zone(1030, 205, 810, 170, "snet-servers", kind="subnet",
             zone_id="sub-egress", parent_id="vnet-egress",
             subtitle="10.10.n.0/25 · default outbound access disabled"))
    add(tile(1280, 310, "vm", "vm-app01",
             node_id="vm-app-egress", parent_id="sub-egress"))
    add(tile(1580, 310, "vm", "vm-dev01",
             node_id="vm-dev-egress", parent_id="sub-egress"))

    add(zone(1030, 420, 810, 340, "Internet egress path", kind="subnet",
             zone_id="nat-path", parent_id="vnet-egress"))
    add(tile(1280, 590, "nat", "nat-datacenter",
             node_id="nat", parent_id="nat-path",
             sublabel="Associated with snet-servers", max_w=260))
    add(tile(1580, 590, "pip", "pip-nat-datacenter",
             node_id="pip-nat", parent_id="nat-path",
             sublabel="Standard static public IP", max_w=240))

    add(flow([(650, 310), (548, 310)], step=1, style="private",
             source_id="laptop", target_id="bastion",
             label="HTTPS / Bastion"))
    add(flow([(520, 374), (520, 400), (85, 400), (85, 590), (302, 590)], step=2, style="private",
             source_id="bastion", target_id="vm-app",
             label="TCP 3389"))
    add(flow([(520, 374), (520, 390), (640, 390), (640, 590), (588, 590)], step=3, style="private",
             source_id="bastion", target_id="vm-dev",
             label="TCP 3389"))
    add(flow([(1308, 310), (1390, 310), (1390, 590), (1308, 590)], step=4, style="sync",
             source_id="vm-app-egress", target_id="nat",
             label="Outbound"))
    add(flow([(1552, 310), (1480, 310), (1480, 410), (1280, 410), (1280, 562)], step=5, style="sync",
             source_id="vm-dev-egress", target_id="nat",
             label="Outbound"))
    add(flow([(1308, 590), (1552, 590)], step=6, style="sync",
             source_id="nat", target_id="pip-nat",
             label="Source NAT"))

    add(dataflow_key(30, 900, 1860, [
        (1, "Bastion Standard provides inbound administration only."),
        (2, "Bastion reaches vm-app01 on private TCP 3389."),
        (3, "Bastion reaches vm-dev01 on private TCP 3389."),
        (4, "vm-app01 sends internet traffic through NAT Gateway."),
        (5, "vm-dev01 sends internet traffic through NAT Gateway."),
        (6, "NAT uses its static public IP; no VM public IP is used."),
        ("A", "Datacenter-to-spoke transit uses rt-servers → afw-hub, not NAT."),
    ], title="Separate ingress and egress", cols=3))

    out = Path(os.environ.get("DIAGRAM_OUT", ""))
    kwargs = {"out_dir": out} if str(out) else {}
    finish("diagram-06-bastion-vs-nat",
           "Bastion brings you in; NAT Gateway takes VM traffic out",
           footer="Partner Modernization Factory | Separate public capabilities",
           description="Distinct inbound Bastion and outbound NAT paths.",
           style="aac", **kwargs)


if __name__ == "__main__":
    main()
