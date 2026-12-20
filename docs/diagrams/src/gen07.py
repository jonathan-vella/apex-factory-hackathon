"""Private DNS resolution."""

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
    add(zone(30, 85, 1860, 790, "Private DNS resolution", kind="group",
             zone_id="dns-resolution",
             subtitle="Standard service hostnames · private endpoint addresses"))

    add(zone(55, 145, 430, 570, "Member caller", kind="vnet",
             zone_id="caller", parent_id="dns-resolution",
             subtitle="Datacenter or VNet-integrated workload"))
    add(tile(170, 300, "vm", "vm-dev01",
             node_id="caller-vm", parent_id="caller",
             sublabel="10.10.n.5"))
    add(tile(360, 300, "app", "App Service",
             node_id="caller-app", parent_id="caller",
             sublabel="VNet integration"))
    add(tile(265, 470, "dns", "Standard hostname",
             node_id="hostname", parent_id="caller",
             sublabel="*.blob.core.windows.net"))

    add(zone(530, 145, 690, 570, "Shared hub", kind="sub",
             zone_id="hub", parent_id="dns-resolution",
             subtitle="rg-hub · vnet-hub 10.100.0.0/16"))
    add(zone(555, 205, 640, 180, "vnet-hub", kind="vnet",
             zone_id="vnet-hub", parent_id="hub",
             subtitle="10.100.0.0/16"))
    add(tile(710, 300, "fw", "afw-hub",
             node_id="dns-proxy", parent_id="vnet-hub",
             sublabel="DNS proxy"))
    add(tile(970, 300, "dns", "Azure-provided DNS",
             node_id="azure-dns", parent_id="vnet-hub",
             sublabel="Hub VNet context"))

    add(zone(555, 420, 640, 240, "Central private DNS zones", kind="rg",
             zone_id="dns-zones", parent_id="hub"))
    add(tile(680, 500, "blob", "Blob",
             node_id="zone-blob", parent_id="dns-zones",
             sublabel="privatelink.blob.core.windows.net", max_w=240))
    add(tile(1060, 500, "sb", "Service Bus",
             node_id="zone-sb", parent_id="dns-zones",
             sublabel="privatelink.servicebus.windows.net", max_w=240))
    add(tile(680, 595, "acr", "ACR",
             node_id="zone-acr", parent_id="dns-zones",
             sublabel="privatelink.azurecr.io", max_w=240))
    add(tile(1060, 595, "kv", "Key Vault",
             node_id="zone-kv", parent_id="dns-zones",
             sublabel="privatelink.vaultcore.azure.net", max_w=240))

    add(zone(1265, 145, 600, 570, "Member spoke", kind="sub",
             zone_id="spoke", parent_id="dns-resolution",
             subtitle="rg-spoke · private endpoint subnet"))
    add(zone(1290, 205, 550, 220, "snet-pe", kind="subnet",
             zone_id="snet-pe", parent_id="spoke",
             subtitle="10.20.n.64/26"))
    add(tile(1430, 300, "pe", "Private endpoint",
             node_id="pe", parent_id="snet-pe",
             sublabel="Private IP"))
    add(tile(1650, 300, "blob", "PaaS service",
             node_id="service", parent_id="snet-pe",
             sublabel="Public network disabled", max_w=240))

    add(zone(1290, 465, 550, 200, "SQL MI exception", kind="rg",
             zone_id="sqlmi", parent_id="spoke"))
    add(tile(1565, 555, "sqlmi", "SQL Managed Instance",
             node_id="sqlmi-resource", parent_id="sqlmi",
             sublabel="Private IP; standard MI hostname", max_w=450))

    add(flow([(198, 300), (230, 300), (230, 470), (237, 470)], step=1, style="dns",
             source_id="caller-vm", target_id="hostname",
             label="DNS query"))
    add(flow([(293, 470), (500, 470), (500, 300), (682, 300)], step=2, style="dns",
             source_id="hostname", target_id="dns-proxy",
             label="To hub DNS proxy"))
    add(flow([(738, 300), (942, 300)], step=3, style="dns",
             source_id="dns-proxy", target_id="azure-dns",
             label="Forward"))
    add(flow([(998, 300), (1165, 300), (1165, 420)], step=4, style="dns",
             source_id="azure-dns", target_id="dns-zones",
             label="Hub-linked zones"))
    add(flow([(1195, 600), (1240, 600), (1240, 300), (1402, 300)], step=5,
             style="private", source_id="dns-zones", target_id="pe",
             label="Resolve, then connect"))
    add(flow([(1458, 300), (1622, 300)], step=6, style="private",
             source_id="pe", target_id="service",
             label="Private HTTPS"))

    add(dataflow_key(30, 898, 1860, [
        (1, "Callers use standard service hostnames."),
        (2, "Queries reach afw-hub as the VNet DNS server."),
        (3, "The firewall DNS proxy forwards in the hub VNet context."),
        (4, "Four central private DNS zones are linked to vnet-hub."),
        (5, "The answer is the private endpoint address in snet-pe."),
        (6, "The private endpoint connects to its PaaS service."),
        ("A", "SQL MI has no private endpoint or privatelink DNS zone."),
    ], title="Resolution and connection", cols=3))

    out = Path(os.environ.get("DIAGRAM_OUT", ""))
    kwargs = {"out_dir": out} if str(out) else {}
    finish("diagram-07-private-dns",
           "Standard service names resolve through central private DNS",
           footer="Partner Modernization Factory | Private resolution + private endpoints",
           description="Standard hostnames, firewall DNS proxy, central zones and private endpoint routing.",
           style="aac", **kwargs)


if __name__ == "__main__":
    main()
