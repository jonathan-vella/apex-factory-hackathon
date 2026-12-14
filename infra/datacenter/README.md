# Datacenter kit

The datacenter is each member's simulated on-premises estate, the starting point of the modernization. It runs in the member's workload subscription, in `rg-datacenter`, and no VM in it is reachable from the internet (only Bastion's own endpoint is public):

- `vm-app01` plays both on-premises servers: Windows Server 2022 with IIS running the legacy Contoso University (.NET Framework 4.8, MSMQ for notifications) and SQL Server 2022 Developer holding its database, which the [DB perf kit](../../db/perf-kit/README.md) seeds with volume and five planted performance issues. SQL Server is prepared for MI link: the availability groups feature and the trace flags `-T1800` and `-T9567` are on.
- `vm-dev01` is the member's Windows 11 Enterprise workstation, with the tools for the modernization.
- The VNet has a NAT gateway for outbound traffic and Bastion Standard for access, with native client support so members can use their local Remote Desktop client. Later, vending peers it to the hub (simulated ExpressRoute).

Members deploy it for the readiness check, by T-3, and check it with `scripts/Test-Datacenter.ps1`.

```mermaid
flowchart LR
  user(["Member: Azure portal or<br/>local Remote Desktop client"]) -- "HTTPS 443" --> bas
  subgraph rg["rg-datacenter"]
    subgraph vnet["vnet-datacenter 10.10.n.0/24"]
      subgraph snet["snet-servers 10.10.n.0/25 (nsg-servers, no default outbound)"]
        app["vm-app01 10.10.n.4<br/>IIS + Contoso University<br/>SQL Server 2022 Developer<br/>MSMQ"]
        dev["vm-dev01 10.10.n.5<br/>Windows 11 Enterprise<br/>VS Code, Build Tools, SSMS"]
      end
      subgraph basnet["AzureBastionSubnet 10.10.n.192/26"]
        bas["bas-datacenter<br/>Bastion Standard<br/>pip-bas-datacenter"]
      end
    end
    nat["nat-datacenter<br/>pip-nat-datacenter"]
  end
  bas -- "RDP 3389" --> app
  bas -- "RDP 3389" --> dev
  dev -- "HTTP 80, SQL 1433" --> app
  snet -- "outbound only" --> nat --> internet(["Internet: downloads, GitHub"])
```

## Resources

`n` is a positive whole-number member index (`n >= 1`). For `n = 1..255`, the datacenter VNet is `10.10.n.0/24`; for `n >= 256`, it uses `10.(127 + floor(n/256)).(n%256).0/24` inside `10.128.0.0/10` (for example `10.128.0.0/24` for `n = 256`). The table below shows `10.10.n.*` for `n = 1..255` (substitute `10.(127 + floor(n/256)).(n%256).*` for `n >= 256`).

| Resource | Name | Notes |
|---|---|---|
| Resource group | `rg-datacenter` | In `location` (default `swedencentral`) |
| VNet | `vnet-datacenter` | `10.10.n.0/24` |
| Subnet | `snet-servers` | `10.10.n.0/25`, default outbound access off, NAT gateway and NSG attached |
| Subnet | `AzureBastionSubnet` | `10.10.n.192/26`, no NSG and no route table. `10.10.n.128/27` stays free for later items' subnets |
| NSG | `nsg-servers` | Allows RDP (TCP 3389) from `AzureBastionSubnet` (`10.10.n.192/26`). No inbound rules from the internet |
| NAT gateway | `nat-datacenter` | Standard, no zone |
| Public IP | `pip-nat-datacenter` | Standard, static, outbound only. No `zones` set: it's zone-redundant automatically in regions with zones |
| Bastion | `bas-datacenter` | Standard SKU (never Developer), in `AzureBastionSubnet`, with native client support (`enableTunneling`). Several sessions at once, and works across the hub peering |
| Public IP | `pip-bas-datacenter` | Standard, static, Bastion's endpoint. No `zones` set. With `pip-nat-datacenter`, the datacenter's only public IPs |
| App VM | `vm-app01` | `10.10.n.4`. `MicrosoftSQLServer:sql2022-ws2022:sqldev-gen2:latest`. NIC `nic-vm-app01`, OS disk `osdisk-vm-app01` (image default size), data disk `disk-data-vm-app01` (P30, 1,024 GiB, LUN 0, `ReadOnly` caching) as `F:` |
| Dev VM | `vm-dev01` | `10.10.n.5`. `MicrosoftWindowsDesktop:windows-11:win11-25h2-ent:latest`. NIC `nic-vm-dev01`, OS disk `osdisk-vm-dev01` (127 GiB image default) at performance tier P30. No data disk |

Both VMs are `Standard_D8as_v6` (AMD, 8 vCPU, 32 GiB) by default, Gen2 with Trusted Launch (Secure Boot and vTPM), the platform's default disk controller (NVMe on v6 and v7), Premium SSD disks, boot diagnostics with managed storage, no public IP, no zone and no auto-shutdown. The admin user is `labadmin` on both. `vm-app01` has no SQL IaaS Agent extension, because it conflicts with Arc onboarding later.

### What the VMs are configured with

The deployment configures both VMs through run commands. Each downloads its script from `infra/datacenter/scripts/` in the public kit repository (`-Repository`, default `jonathan-vella/apex-factory-hackathon`) at the `-ScriptsRef` git ref, logs to `C:\LabTools\logs`, and can be re-run safely. The VMs read `raw.githubusercontent.com` without signing in, so edits in a private copy, such as your `factory/` folder, are never used. An event copy of the kit passes its own public `owner/name` as `-Repository`.

| VM | Run command | Script | What it does |
|---|---|---|---|
| `vm-app01` | `app-00-admin-password` | `Set-LabAdminPassword.ps1` | Sets the `labadmin` password to the deployed value, so an existing VM converges (ARM sets it only at creation) |
| `vm-app01` | `app-01-data-disk` | `Initialize-AppDataDisk.ps1` | The only raw disk becomes `F:` (GPT, NTFS, 64 KB clusters, label `SQLData`) |
| `vm-app01` | `app-02-sql-server` | `Set-AppSqlServer.ps1` | Default data, log and backup folders `F:\SQLData`, `F:\SQLLog` and `F:\SQLBackup`; mixed-mode authentication; TCP 1433; availability groups on; trace flags `-T1800` and `-T9567`; `labadmin` and `SYSTEM` are sysadmins |
| `vm-app01` | `app-03-database` | `New-AppDatabase.ps1` | Empty `ContosoUniversity` database on `F:`, and the SQL login `contosoapp` as its `db_owner`. Changes the login's password if it differs from the deployed value |
| `vm-app01` | `app-04-web-features` | `Install-AppWebFeatures.ps1` | IIS with ASP.NET 4.8, and the MSMQ server feature |
| `vm-app01` | `app-05-legacy-site` | `Install-AppLegacySite.ps1` | `ContosoUniversity-legacy.zip` from the `legacy-v1` release in `C:\inetpub\ContosoUniversity`; site and app pool `ContosoUniversity` on port 80 instead of the Default Web Site; `DefaultConnection` pointed at `10.10.n.4`; the private queue `.\Private$\ContosoUniversityNotifications`; firewall rules for TCP 80 and 1433 from `10.0.0.0/8`; a warm-up request that creates and seeds the database |
| `vm-app01` | `app-06-perf-kit` | `Install-AppPerfKit.ps1` | The [DB perf kit](../../db/perf-kit/README.md): runs `db/perf-kit/sql/01`–`04` from the same `-ScriptsRef`, which add about 200,000 students and 2 million enrollments, plant the five performance issues, set compatibility level 110 and configure Query Store. Logs each script's time |
| `vm-app01` | `app-07-arc-prep` | `Install-AppArcPrep.ps1` | Places the Arc prep script `C:\LabTools\arc\Prepare-ArcOnAzureVm.ps1` from the same `-ScriptsRef`. Placed, not run: `Connect-DatacenterArc.ps1` runs it during Arc onboarding (the readiness check). Don't run it yourself first: it turns off the guest agent, and then `Connect-DatacenterArc.ps1` refuses to run. See **Known traps** |
| `vm-dev01` | `dev-00-admin-password` | `Set-LabAdminPassword.ps1` | Same as `app-00-admin-password` |
| `vm-dev01` | `dev-01-tools` | `Install-DevTools.ps1` | `C:\src`, VS Code (system installer), Git, the GitHub CLI, PowerShell 7, the Azure CLI, Bicep, Node.js 26 LTS (`>=26.13.1`), GitHub Copilot CLI (`>=1.0.115`), Python 3.15+ (with SQLite FTS5), the Azure Developer CLI (azd), the .NET 10 SDK, the .NET Framework 4.8 Developer Pack and the NuGet CLI. Clones the kit repo to `C:\src\factory` as a sparse checkout without the coach and facilitator material (see **The kit clone on `vm-dev01`**). The clone step is skipped if `C:\src\factory\.git` exists; students run `git pull` to refresh it |
| `vm-dev01` | `dev-02-build-tools` | `Install-DevBuildTools.ps1` | Visual Studio Build Tools (current release) with the web build tools workload and its recommended components |
| `vm-dev01` | `dev-03-ssms` | `Install-DevSsms.ps1` | SSMS 22 |
| `vm-dev01` | `dev-04-first-logon` | `Register-DevFirstLogon.ps1` | A logon task that installs the VS Code extensions for each user (see below) |
| `vm-dev01` | `dev-05-versions` | `Write-DevVersions.ps1` | The installed versions, in `C:\LabTools\versions.txt` |

`Prepare-MiLinkSource.ps1` in `infra/datacenter/scripts/` is not a run command: the deployment never runs it, and students run it in C7 requirement 1, in a Bastion session on `vm-app01`.

VS Code extensions install per user, so they install when you sign in, not during the deployment: GitHub Copilot, GitHub Copilot Chat, GitHub Copilot upgrade, C# Dev Kit, SQL Server (mssql), PowerShell and Bicep. The first sign-in takes a minute or two longer while they install.

### The kit clone on `vm-dev01`

`dev-01-tools` clones the public kit to `C:\src\factory` with a Git sparse checkout (non-cone patterns), so the coach and event-owner material isn't in the members' working tree on the VM. The clone leaves out `coach/`, `facilitator/`, `docs/`, `site/`, `test/` and the documentation and lint tooling at the repo root (`.vale/`, `.vale.ini`, `.markdownlint-cli2.mjs`, `.prettierignore`, `prettier.config.mjs`, `lefthook.yml`, `package.json`, `package-lock.json`, `.node-version` and `.nvmrc`). Everything members use on the VM stays: `app/`, `db/`, `scripts/`, `infra/`, `archetype/`, `templates/`, `.github/` (with `modernization/` and `copilot-instructions.md`), `README.md`, `LICENSE` and `NOTICE`.

Know the limits:

- **It hides files; it doesn't protect them.** The repo is public and the clone keeps its full history in `.git`, so a member who runs `git sparse-checkout disable` gets the files back. Coach material stays on the honor system.
- **New deployments only.** The deployment runs `dev-01-tools` again every time, but the clone step is skipped when `C:\src\factory\.git` exists. A VM deployed earlier keeps its full clone until you apply the commands below.
- **Branches behave normally.** The patterns apply to every branch. `git pull`, `git switch -c`, commits and pushes to the `member` remote work as before, and a lifeline branch (`git fetch origin lifeline/...`, then `git switch`) checks out without the left-out folders, even though the branch contains some of them. Commits never record the left-out files as deleted.
- **The kit is still a normal clone.** The patterns live in `C:\src\factory\.git\info\sparse-checkout`.

#### Slim an existing clone

For a `vm-dev01` that already has the full clone, run this on the VM, in PowerShell, for example in the Bastion session with the member. It's safe to run again, and it never changes the current branch, commits or untracked files:

```powershell
cd C:\src\factory
git sparse-checkout set --no-cone '/*' '!/coach/' '!/facilitator/' '!/docs/' '!/site/' '!/test/' '!/.vale/' '!/.vale.ini' '!/.markdownlint-cli2.mjs' '!/.prettierignore' '!/prettier.config.mjs' '!/lefthook.yml' '!/package.json' '!/package-lock.json' '!/.node-version' '!/.nvmrc'
```

Check it. The left-out folders must be gone and the others still there:

```powershell
Test-Path coach, facilitator, docs, site, app, db, scripts, infra, .github
git status --short
```

The first line prints `False` four times, then `True` five times. `git status` shows only the member's own changes.

What it does and doesn't touch:

- Uncommitted changes in the folders that stay (`app/`, `db/` and the others) aren't touched, and neither are untracked files.
- If the member edited a file in a left-out folder and didn't commit, Git keeps that file and the folder, and prints `The following paths are not up to date and were left despite sparse patterns`. Commit or discard that change (`git checkout -- <path>`), then run `git sparse-checkout reapply`.
- To go back to the full clone, run `git sparse-checkout disable`.

Both `Install-DevTools.ps1` and this block use the same patterns. `test/Test-DevSparse.Tests.ps1` checks that they match, and that a clone with these patterns behaves as described above.

The app's `Web.config` connects to SQL Server as `contosoapp` with the password in plain text, and has `debug="true"`. Both are deliberate: they're findings for the assessment.

## Deploy

You need PowerShell 7.4 or later and the Azure CLI, signed in to the member's tenant. Azure Cloud Shell has both. From the repo root:

```powershell
./scripts/Deploy-Datacenter.ps1 -SubscriptionId '<workload-subscription-id>' -MemberIndex <n>
```

| Parameter | Default | Notes |
|---|---|---|
| `SubscriptionId` | Required | The member's workload subscription |
| `MemberIndex` | `1` | Positive integer (`n >= 1`). Sets `10.10.n.0/24` (`1..255`) or `10.(127 + floor(n/256)).(n%256).0/24` (`256+`) |
| `Location` | `swedencentral` | Fallback: `germanywestcentral` |
| `VmSize` | `Standard_D8as_v6` | Any Gen2 size that supports Trusted Launch, for example a v7 size |
| `DevImageSku` | `win11-25h2-ent` | Windows 11 Enterprise image SKU for `vm-dev01` |
| `ScriptsRef` | `main` | Git ref the VMs download their scripts from |
| `Repository` | `jonathan-vella/apex-factory-hackathon` | `owner/name` of the public repository the VMs download from. An event copy of the kit passes its own |
| `NoHybridBenefit` | Off | Deploy `vm-app01` without Azure Hybrid Benefit |
| `AdminPassword` | Lab password | Secure string. Overrides the `labadmin` password on both VMs |
| `SqlAppPassword` | Lab password | Secure string. Overrides the `contosoapp` password |

The script:

1. Saves the credentials it deploys (the lab password, or your overrides) in the kit folder's git-ignored `.local/<subscription-id>/datacenter.json`, with the keys `adminUsername`, `adminPassword`, `sqlAppLogin` and `sqlAppPassword`. Later steps read this file.
2. Prints what it deploys, the cost and the Hybrid Benefit setting. It doesn't check quota.
3. Deploys `infra/datacenter/main.bicep` at subscription scope, passing the passwords in a temporary parameters file that it deletes afterwards. This takes up to 60 minutes, unattended.
4. Sets the `vm-dev01` OS disk to performance tier P30. The VM's `osDisk` block has no tier property, so it's set on the disk. It changes without downtime.
5. Prints how to connect, where the credentials are saved, and how to stop and start the VMs.

Running it again converges: nothing is replaced, and the run commands skip work that's already done. It also brings an existing datacenter to the deployed credentials: `labadmin` on both VMs, the `contosoapp` login and the app's `DefaultConnection`. It is safe before vending and Arc onboarding. After vending, a re-run resets `snet-servers` (dropping `rt-servers`) and the VNet's DNS servers, so run `Deploy-Vending.ps1` again, restart both VMs and record the policy exemptions again. After Arc onboarding the run commands can't run (see **Known traps**): to start over, delete `rg-datacenter` and deploy again. There is no `-Force`.

### Connect

Bastion Standard allows several sessions at once, so you can be connected to both VMs. Sign in as `labadmin` with the lab password (see **Credentials**). VS Code extensions install at first logon.

**From your local Remote Desktop client** (Windows only), through Bastion's native client support:

```powershell
./scripts/Connect-DatacenterVm.ps1 -SubscriptionId '<workload-subscription-id>' -VmName vm-dev01
```

`-VmName` is `vm-dev01` (default) or `vm-app01`. The script runs `az network bastion rdp`, which opens `mstsc` through `bas-datacenter`; keep the PowerShell window open while you're connected. It needs:

- a Windows computer, with the Azure CLI and its bastion extension: `az extension add --name bastion` (or `az extension update --name bastion`);
- `az login` to the member's tenant;
- Reader on the VM, its NIC and `bas-datacenter`. The member's Owner or Contributor role on the workload subscription covers it.

**From the Azure portal**, which also works from Cloud Shell, macOS and Linux, where native client RDP doesn't: open `rg-datacenter` > `vm-dev01` > **Connect** > **Bastion**.

From `vm-dev01`, browse to `http://10.10.n.4/` for the app, and connect SSMS to `10.10.n.4` with SQL authentication as `contosoapp`.

## Credentials

The datacenter uses fixed, documented lab credentials, which the script also saves in `.local/<subscription-id>/datacenter.json` (git-ignored, never committed):

| Account | Where | Password |
|---|---|---|
| `labadmin` | Local admin on `vm-app01` and `vm-dev01`, and a SQL Server sysadmin on `vm-app01` | `FactoryLab-2026-Pw` |
| `contosoapp` | SQL login on `vm-app01`, `db_owner` of `ContosoUniversity`, used by the legacy app | `FactoryLab-2026-Pw` |

This is an exception to the kit's rule that passwords are generated, and it applies to the datacenter only. It's acceptable because the VMs have no public IPs and are reachable only through Bastion, behind Entra ID and Azure RBAC, and because it's a throwaway lab, never production. Don't reuse this password anywhere else. To use your own, pass `-AdminPassword` and `-SqlAppPassword` (secure strings) to `Deploy-Datacenter.ps1`; a re-run applies them to an existing datacenter.

## Test

```powershell
./scripts/Test-Datacenter.ps1 -SubscriptionId '<workload-subscription-id>' -MemberIndex <n>
```

It checks, without changing anything:

- **Azure:** both VMs running, with the expected size, `licenseType`, Trusted Launch, no zone and private IP; the `vm-app01` P30 data disk; no data disk on `vm-dev01` and its OS disk at tier P30; no public IP in `rg-datacenter` except `pip-nat-datacenter` and `pip-bas-datacenter`; `bas-datacenter` on the Standard SKU in `AzureBastionSubnet`, with native client support on.
- **`vm-app01`**, through a run command: the app returns HTTP 200 with "Contoso University"; `F:` exists; the database files are on `F:`; the app's tables exist with at least 8 students (the app's seed data); availability groups are on; trace flags 1800 and 9567 are on; the MSMQ queue exists. For the DB perf kit: students and enrollments within 5% of 200,000 and 2,000,000; `dbo.usp_SearchStudents`, `dbo.usp_GetStudentEnrollments` and `dbo.vw_EnrollmentStatistics` exist; compatibility level 110; Query Store read-write.
- **`vm-dev01`**, through a run command: `http://10.10.n.4/` returns 200; TCP 1433 on `10.10.n.4` is open; `git`, `gh`, `pwsh`, `az`, `bicep`, the .NET 10 SDK, `code`, `msbuild` and SSMS are installed; `C:\src\factory` is a git clone with sparse checkout on and no `coach`, `facilitator`, `docs` or `site` folder (a VM deployed before the sparse checkout fails this until you apply **Slim an existing clone**); outbound HTTPS to `github.com` works.

It prints PASS or FAIL per check and an overall verdict, and exits `0` only if every check passes. If you deployed with another size or without Hybrid Benefit, pass `-VmSize` or `-NoHybridBenefit` to the test too. The in-VM checks need the VMs running: start them first if they're deallocated.

## Cost

Approximate list prices in `swedencentral`, checked 2026-10-08, per hour:

| State | With Azure Hybrid Benefit (default) | Without |
|---|---|---|
| Running | About $1.55 | About $1.92 |
| Stopped (deallocated) | About $0.78 | About $0.78 |

Running means 2 × D8as_v6 at the Linux rate ($0.39 each with Hybrid Benefit), 2 × P30 ($0.20 each: the `vm-app01` data disk and the `vm-dev01` OS disk, billed at its P30 tier), 1 × P10 OS disk ($0.03), the NAT gateway and its IP ($0.05), and Bastion Standard ($0.29) and its IP ($0.005). Native client support has no extra charge. Stopped VMs still pay for their disks, the NAT gateway, Bastion and the IPs: Bastion bills while it exists.

There's no auto-shutdown. Stop the VMs when you're not using them:

```powershell
az vm deallocate -g rg-datacenter -n vm-app01 --no-wait
az vm deallocate -g rg-datacenter -n vm-dev01 --no-wait
```

Start them again with `az vm start -g rg-datacenter -n vm-app01` and `az vm start -g rg-datacenter -n vm-dev01`.

## Azure Hybrid Benefit

Hybrid Benefit is **on by default**:

| VM | `licenseType` | What it means |
|---|---|---|
| `vm-app01` | `Windows_Server` | Hybrid Benefit for Windows Server: compute is billed at the Linux rate. It assumes the partner holds eligible Windows Server licenses with Software Assurance or subscriptions, as partners in CSP usually do |
| `vm-dev01` | `Windows_Client` | Requires the user's eligible per-user Windows 11 multitenant hosting rights; this is separate from Windows Server AHB. It isn't optional, and compute is billed at the Linux rate |

SQL Server 2022 Developer is free, so it needs no license setting.

If you don't hold eligible licenses, deploy with `-NoHybridBenefit`, or turn it off after deployment:

```powershell
az vm update -g rg-datacenter -n vm-app01 --license-type None
```

To turn it back on, use `--license-type Windows_Server`. Leave `vm-dev01` on `Windows_Client`.

## Known traps

- **Run the whole thing again if it fails.** Every step converges, so re-running `Deploy-Datacenter.ps1` after a transient failure (a download timeout, for example) picks up where it failed. Each deployment passes a new `RunId` to the run commands, because Azure doesn't re-run a run command that hasn't changed. Look in `C:\LabTools\logs` on the VM for the failing step.
- **A re-run never changes the kit clone.** `dev-01-tools` runs on every deployment, but skips the clone when `C:\src\factory\.git` exists. That keeps a member's branches and work safe, and it means a clone made before the sparse checkout stays full until you apply **Slim an existing clone**. A clone that failed halfway is removed, so the next run starts it again.
- **Quota.** The script doesn't check quota. If the deployment fails for lack of D-family vCPUs, request more quota, or pick another size or region with `-VmSize` and `-Location`.
- **No default outbound access.** All outbound traffic goes through `nat-datacenter`. Without it, the downloads in the run commands fail.
- **NVMe disks.** v6 and v7 sizes are NVMe-only, so disk numbers inside Windows don't match LUNs. The data disk script finds the data disk as the only raw disk.
- **Bastion Standard** takes several minutes to deploy and bills (about $0.29/hour) while it exists, even with the VMs stopped. Its public IP, `pip-bas-datacenter`, is the documented exception to the datacenter's "no public IPs" rule, next to the NAT gateway's. Native client RDP (`Connect-DatacenterVm.ps1`) needs Windows; use the portal from Cloud Shell, macOS or Linux.
- **Subnets added later stay**, but `snet-servers` and the VNet's DNS don't. The subnets are child resources and the VNet doesn't list them, so re-running `Deploy-Datacenter.ps1` keeps subnets that later items add to `vnet-datacenter`. It does reset `snet-servers`' route table and the VNet's DNS servers that vending sets: run `Deploy-Vending.ps1` again after a datacenter re-run.
- **Connection strings use the IP**, `10.10.n.4`, not the VM name, because name resolution changes once the datacenter uses the hub's DNS.
- **Run commands stop working after Arc onboarding**, which turns off the Azure guest agent. Anything that needs a run command, including `Test-Datacenter.ps1`'s in-VM checks, has to happen before that. Onboard with `scripts/Connect-DatacenterArc.ps1`, which runs the prep script in `C:\LabTools\arc` and connects the agent; Arc on an Azure VM is a lab-only pattern.
- **Always On without a cluster.** SQL Server 2022 enables the availability groups feature without a Windows failover cluster, which is all MI link needs.
- **Restarts.** Nothing in the configuration needs a restart. Installers that ask for one (exit code 3010) are logged and ignored.
