"""Simulated datacenter."""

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
    add(zone(30, 85, 1860, 790, "Member workload subscription", kind="sub",
             zone_id="sub-member", subtitle="Step 3 readiness · simulated on-premises estate"))
    add(zone(55, 145, 1810, 690, "rg-datacenter", kind="rg",
             zone_id="rg-dc", parent_id="sub-member"))
    add(zone(80, 205, 1320, 580, "vnet-datacenter", kind="vnet",
             zone_id="vnet-dc", parent_id="rg-dc", subtitle="10.10.n.0/24"))
    add(zone(105, 260, 760, 445, "snet-servers", kind="subnet",
             zone_id="snet-servers", parent_id="vnet-dc",
             subtitle="10.10.n.0/25 · nsg-servers · no default outbound"))

    add(tile(250, 390, "vm", "vm-app01",
             node_id="vm-app", parent_id="snet-servers",
             sublabel="10.10.n.4 · IIS + SQL Server", max_w=260))
    add(tile(250, 530, "sqls", "ContosoUniversity",
             node_id="sql-app", parent_id="snet-servers",
             sublabel="SQL 2022 · ContosoUniversity", max_w=260))
    add(tile(250, 635, "disk", "F: SQL data",
             node_id="sql-disk", parent_id="snet-servers",
             sublabel="P30 · SQL data and logs", max_w=260))

    add(tile(610, 390, "vm", "vm-dev01",
             node_id="vm-dev", parent_id="snet-servers",
             sublabel="10.10.n.5 · Windows 11", max_w=260))
    add(tile(610, 530, "code", "Copilot workspace",
             node_id="dev-code", parent_id="snet-servers",
             sublabel=".NET 10 · Git · azd · SSMS", max_w=260))
    add(tile(610, 635, "arc", "Azure Arc",
             node_id="arc-app", parent_id="snet-servers",
             sublabel="vm-app01 onboarding in Step 3", max_w=260))

    add(zone(920, 260, 455, 445, "AzureBastionSubnet", kind="subnet",
             zone_id="snet-bastion", parent_id="vnet-dc",
             subtitle="10.10.n.192/26"))
    add(tile(1148, 390, "bas", "bas-datacenter",
             node_id="bastion", parent_id="snet-bastion",
             sublabel="Bastion Standard · native RDP", max_w=260))
    add(tile(1148, 530, "pip", "pip-bas-datacenter",
             node_id="pip-bastion", parent_id="snet-bastion",
             sublabel="Standard public IP"))

    add(zone(1440, 260, 400, 445, "Internet egress", kind="subnet",
             zone_id="egress", parent_id="rg-dc",
             subtitle="Separate from Bastion administration"))
    add(tile(1640, 390, "nat", "nat-datacenter",
             node_id="nat", parent_id="egress",
             sublabel="Associated with snet-servers", max_w=280))
    add(tile(1640, 530, "pip", "pip-nat-datacenter",
             node_id="pip-nat", parent_id="egress",
             sublabel="Standard static public IP", max_w=260))

    add(flow([(278, 390), (410, 390), (410, 530), (278, 530)], step=1, style="sync",
             source_id="vm-app", target_id="sql-app", label="IIS → SQL"))
    add(flow([(638, 390), (800, 390), (800, 530), (638, 530)], step=2, style="sync",
             source_id="vm-dev", target_id="dev-code"))
    add(flow([(1176, 390), (1320, 390), (1320, 530), (1176, 530)], step=3, style="private",
             source_id="bastion", target_id="pip-bastion"))
    add(flow([(1668, 390), (1800, 390), (1800, 530), (1668, 530)], step=4, style="sync",
             source_id="nat", target_id="pip-nat"))
    add(flow([(638, 635), (820, 635), (820, 790), (1410, 790), (1410, 390), (1612, 390)], step=5,
             style="tel", source_id="arc-app", target_id="nat",
             label="Step 3 Arc onboarding"))

    add(dataflow_key(30, 898, 1860, [
        (1, "IIS on vm-app01 uses SQL Server locally."),
        (2, "vm-dev01 provides the modernization and private data-plane workstation."),
        (3, "Bastion Standard provides inbound administrative access; no VM public IP."),
        (4, "NAT Gateway provides outbound internet access from snet-servers."),
        (5, "Step 3 tests first, then Arc onboarding; C2 does not deploy this datacenter."),
    ], title="Datacenter readiness", cols=3))

    out = Path(os.environ.get("DIAGRAM_OUT", ""))
    kwargs = {"out_dir": out} if str(out) else {}
    finish("diagram-05-simulated-datacenter",
           "Simulated datacenter readiness",
           footer="Partner Modernization Factory | Step 3 · Test, then Arc",
           description="Legacy application and SQL VM, development workstation, Bastion, NAT and Arc readiness.",
           style="aac", **kwargs)


if __name__ == "__main__":
    main()
