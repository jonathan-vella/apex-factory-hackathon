#Requires -Version 7.4

<#
.SYNOPSIS
Vends a member's workload subscription: places it under <MgPrefix>-corp and connects it to the hub.
.DESCRIPTION
Deploys infra/foundation/vending/main.bicep at the Tenant Root management group. It finds the team's hub
in the shared services subscription by the ALZ-lite names (vnet-hub, afw-hub, afwp-hub, rg-hub,
log-management) and prints what it found. Then it:
- moves the workload subscription into <MgPrefix>-corp;
- creates rg-spoke with vnet-spoke (10.20.n.0/24 for members 1-255, or 10.192.0.0/10 for 256+): snet-app (delegated to Microsoft.Web/serverFarms),
  snet-pe, snet-sqlmi (delegated to Microsoft.Sql/managedInstances, with nsg-sqlmi and rt-sqlmi);
- peers vnet-spoke and, if rg-datacenter exists, vnet-datacenter with vnet-hub, both ways;
- points both VNets' DNS at the firewall, and adds the UDRs: snet-app and snet-pe send everything to the
  firewall, snet-sqlmi sends the datacenter range, snet-servers sends the spoke range and keeps internet
  egress on the NAT gateway;
- adds rule collection group rcg-member-n to afwp-hub;
- verifies the member's foundation group Reader at <MgPrefix>, then gives the member workload Owner,
  shared-services Reader, Managed Identity Operator on id-sqlmi-directory, and Log Analytics Contributor
  on log-management if -MemberPrincipalId is set, adds a monthly
  budget with an alert at 80%, and sets Defender for Cloud to Foundational CSPM only (unless -SkipDefender).
The platform lead runs it for every member, because it writes to the shared services subscription;
members get only the Reader, Managed Identity Operator and Log Analytics Contributor grants above. It needs Owner at the Tenant Root management group. Run it after the
datacenter exists, and again after any datacenter redeploy, which resets the datacenter's DNS servers
and route table. A re-run converges. Use -WhatIf to see the changes without deploying.
.PARAMETER WorkloadSubscriptionId
The member's workload subscription.
.PARAMETER SharedSubscriptionId
The team's shared services subscription, which holds the hub.
.PARAMETER MemberIndex
The member index n (1 or greater).
.PARAMETER Location
The Azure region. Fallback: germanywestcentral.
.PARAMETER MgPrefix
Prefix of the kit's management groups, as passed to Deploy-AlzLite.ps1.
.PARAMETER ParentManagementGroupId
The management group the kit's groups sit under, as passed to Deploy-AlzLite.ps1. Empty means Tenant Root. The script also accepts a service principal or managed identity (a pipeline).
.PARAMETER MemberPrincipalId
Object ID of the member (user or supported security group). If empty, no member grants are made.
.PARAMETER ReaderGroupId
The Entra reader group's object ID from foundation. Required when MemberPrincipalId is set.
.PARAMETER NestedReaderGroup
For a manual repair with a group principal, verify its direct linkage in an existing delegated Graph session.
.PARAMETER BudgetAmount
Monthly budget on the workload subscription, in the billing currency.
.PARAMETER BudgetEmail
Email address for the budget alert at 80%.
.PARAMETER ShowIds
Print the hub's resource IDs in full. By default the summary masks the subscription ID in them, so the output
can go into your own repo's factory/evidence/ as evidence.
.PARAMETER SkipDefender
Leave the subscription's Defender for Cloud plans as they are. Without it, every paid plan is turned off
subscription-wide (Foundational CSPM only), including for resources the kit didn't create. Use it only in
a subscription that hosts other workloads; event subscriptions are dedicated, so leave it off there.
.EXAMPLE
./scripts/Deploy-Vending.ps1 -WorkloadSubscriptionId '<workload-subscription-id>' -SharedSubscriptionId '<shared-services-subscription-id>' -MemberIndex 1 -BudgetEmail 'lead@contoso.com'
.EXAMPLE
$s = Get-Content (Join-Path '.local' 'settings.json') | ConvertFrom-Json
./scripts/Deploy-Vending.ps1 -WorkloadSubscriptionId $s.subscriptionId -SharedSubscriptionId $s.sharedSubscriptionId -MemberIndex $s.memberIndex -BudgetEmail 'lead@contoso.com' -WhatIf
#>

[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)]
    [ValidatePattern('^[0-9a-fA-F-]{36}$')]
    [string] $WorkloadSubscriptionId,
    [Parameter(Mandatory)]
    [ValidatePattern('^[0-9a-fA-F-]{36}$')]
    [string] $SharedSubscriptionId,
    [ValidateRange(1, [int]::MaxValue)]
    [int] $MemberIndex = 1,
    [string] $Location = 'swedencentral',
    [ValidatePattern('^[A-Za-z0-9-]{2,40}$')]
    [string] $MgPrefix = 'mg-factory',
    [ValidatePattern('^$|^[A-Za-z0-9._()-]{1,90}$')]
    [string] $ParentManagementGroupId = '',
    [ValidatePattern('^$|^[0-9a-fA-F-]{36}$')]
    [string] $MemberPrincipalId = '',
    [ValidatePattern('^$|^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$')]
    [string] $ReaderGroupId = '',
    [switch] $NestedReaderGroup,
    [switch] $PipelineVerifiedNestedGroup,
    [ValidateRange(1, 1000000)]
    [int] $BudgetAmount = 500,
    [Parameter(Mandatory)]
    [ValidatePattern('^[^@\s]+@[^@\s]+$')]
    [string] $BudgetEmail,
    [switch] $SkipDefender,
    [switch] $ShowIds
)

$ErrorActionPreference = 'Stop'
$InformationPreference = 'Continue'
. (Join-Path $PSScriptRoot 'FactoryReaderAccess.ps1')
$template = Join-Path -Path $PSScriptRoot -ChildPath '..' -AdditionalChildPath 'infra', 'foundation', 'vending', 'main.bicep'
$firewallPolicyTemplate = Join-Path -Path $PSScriptRoot -ChildPath '..' -AdditionalChildPath 'infra', 'foundation', 'alz-lite', 'modules', 'firewall-policy.bicep'
$budgetName = 'budget-factory-workload'

function Get-MemberNetworkPlan {
    param([int] $MemberIndex)
    $block = [int][Math]::Floor($MemberIndex / 256)
    if ($block -gt 64) {
        throw "MemberIndex $MemberIndex exceeds the IPv4 address pool capacity."
    }
    $dcOct2 = if ($block -eq 0) { 10 } else { 127 + $block }
    $spokeOct2 = if ($block -eq 0) { 20 } else { 191 + $block }
    $oct3 = $MemberIndex % 256
    return [pscustomobject]@{
        DcSecondOctet    = $dcOct2
        SpokeSecondOctet = $spokeOct2
        ThirdOctet       = $oct3
        DatacenterPrefix = "10.$dcOct2.$oct3.0/24"
        SpokePrefix      = "10.$spokeOct2.$oct3.0/24"
        AppVmIp          = "10.$dcOct2.$oct3.4"
        DevVmIp          = "10.$dcOct2.$oct3.5"
        AppSubnet        = "10.$spokeOct2.$oct3.0/26"
        PeSubnet         = "10.$spokeOct2.$oct3.64/26"
        MiSubnet         = "10.$spokeOct2.$oct3.128/26"
        SpokeUpperHalf   = "10.$spokeOct2.$oct3.128/25"
    }
}

$networkPlan = Get-MemberNetworkPlan -MemberIndex $MemberIndex

function Invoke-AzureCli {
    param([string[]] $Arguments)
    $PSNativeCommandUseErrorActionPreference = $false
    $output = & az @Arguments --only-show-errors --output json 2>&1
    if ($LASTEXITCODE -ne 0) {
        $operation = ($Arguments | Select-Object -First 3) -join ' '
        $message = ($output | ForEach-Object { $_.ToString() }) -join ' '
        throw "Azure CLI '$operation' failed (exit $LASTEXITCODE): $message"
    }
    $text = ($output | Where-Object { $_ -isnot [System.Management.Automation.ErrorRecord] } | ForEach-Object { $_.ToString() }) -join "`n"
    if ($text.Trim()) {
        return $text | ConvertFrom-Json
    }
}

function Format-ResourceId {
    param([string] $Id)
    if ($ShowIds) { return $Id }
    return $Id -replace '(?i)(/subscriptions/)[0-9a-f-]{36}', '$1<subscription-id>'
}

function Get-OptionalResource {
    param([string[]] $Arguments)
    try {
        return Invoke-AzureCli -Arguments $Arguments
    }
    catch {
        $reason = ($_.Exception.Message -replace '[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}', '<id>')
        $what = $Arguments | Select-Object -First 3 | Join-String -Separator ' '
        # A resource that isn't there yet is the normal state on a first vend: say so without a warning. Any other failure
        # (a refused call, a throttled one) still warns, because a silent null looks like a missing hub.
        if ($reason -match 'ResourceGroupNotFound|ResourceNotFound|\(NotFound\)|Not Found|No budget found') {
            Write-Information "Not there yet: $what (it is created now)."
            return $null
        }
        Write-Warning "Lookup '$what' failed: $($reason.Substring(0, [Math]::Min(300, $reason.Length)))"
        return $null
    }
}

function Get-CallerRoleName {
    param([string] $Scope)
    $account = Invoke-AzureCli -Arguments @('account', 'show')
    if ($account.user.type -ne 'servicePrincipal') {
        $userId = (Invoke-AzureCli -Arguments @('ad', 'signed-in-user', 'show')).id
        return @(Invoke-AzureCli -Arguments @('role', 'assignment', 'list', '--assignee', $userId, '--scope', $Scope,
                '--include-inherited', '--include-groups') | ForEach-Object { $_.roleDefinitionName })
    }
    # A service principal or managed identity (a pipeline): take its object ID from the ARM token, so no Microsoft Graph call is needed.
    $token = Invoke-AzureCli -Arguments @('account', 'get-access-token', '--resource', 'https://management.azure.com/', '--query', 'accessToken')
    $payload = $token.Split('.')[1].Replace('-', '+').Replace('_', '/')
    $payload += '=' * ((4 - $payload.Length % 4) % 4)
    $objectId = ([System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($payload)) | ConvertFrom-Json).oid
    return @(Invoke-AzureCli -Arguments @('role', 'assignment', 'list', '--scope', $Scope, '--include-inherited') |
            Where-Object { $_.principalId -eq $objectId } | ForEach-Object { $_.roleDefinitionName })
}

function Assert-ParentOwner {
    param([string] $TenantId, [string] $ParentId)
    $scope = "/providers/Microsoft.Management/managementGroups/$ParentId"
    $where = if ($ParentId -eq $TenantId) { 'the Tenant Root management group' } else { "the management group '$ParentId'" }
    $roles = @(Get-CallerRoleName -Scope $scope)
    if ($roles -notcontains 'Owner') {
        throw @"
You need Owner at $where to move the workload subscription and write to
both subscriptions. You have: $(if ($roles) { $roles -join ', ' } else { 'no role' }).
The platform lead runs vending; see scripts/Deploy-AlzLite.ps1 for how to get the role.
"@
    }
}

$account = Invoke-AzureCli -Arguments @('account', 'show')
$tenantId = $account.tenantId
$parentId = if ($ParentManagementGroupId) { $ParentManagementGroupId } else { $tenantId }
$null = Invoke-AzureCli -Arguments @('account', 'show', '--subscription', $WorkloadSubscriptionId)
$null = Invoke-AzureCli -Arguments @('account', 'show', '--subscription', $SharedSubscriptionId)
Assert-ParentOwner -TenantId $tenantId -ParentId $parentId

if ($MemberPrincipalId) {
    if (-not $ReaderGroupId) { throw 'Vending with a member principal requires the foundation reader group ID. Run Sync-FactoryReaderGroup.ps1.' }
    $kitMgScope = "/providers/Microsoft.Management/managementGroups/$MgPrefix"
    $binding = @(Invoke-AzureCli -Arguments @('role', 'assignment', 'list', '--scope', $kitMgScope, '--fill-principal-name', 'false') | Where-Object {
        Test-FactoryReaderAssignment -Assignment $_ -Scope $kitMgScope -GroupId $ReaderGroupId
    })
    if ($binding.Count -ne 1) { throw 'The expected reader group is not bound at the kit management group. Deploy foundation with the correct group ID.' }
    if ($PipelineVerifiedNestedGroup) {
        if ($account.user.type -ne 'servicePrincipal' -or $env:GITHUB_ACTIONS -ne 'true' -or $NestedReaderGroup) {
            throw 'Pipeline nested-group verification is only supported inside the lead workflow.'
        }
    }
    elseif ($NestedReaderGroup) {
        $null = & (Join-Path $PSScriptRoot 'Sync-FactoryReaderGroup.ps1') -Mode Verify -TenantId $tenantId `
            -MgPrefix $MgPrefix -ExpectedGroupId $ReaderGroupId -MemberPrincipalId $MemberPrincipalId -UseExistingSession
    }
    else {
        $verified = $false
        $attempts = if ($WhatIfPreference) { 1 } else { 5 }
        for ($attempt = 0; $attempt -lt $attempts -and -not $verified; $attempt++) {
            $verified = Test-FactoryUserReader -Scope $kitMgScope -PrincipalId $MemberPrincipalId -GroupId $ReaderGroupId
            if (-not $verified -and $attempt -lt ($attempts - 1)) { Start-Sleep -Seconds ([math]::Pow(2, $attempt + 1)) }
        }
        if (-not $verified) { throw 'The member does not resolve to the kit reader-group assignment. Sync the full roster, allow propagation, and retry.' }
    }
}

# The hub, by the ALZ-lite names.
$hubVnet = Get-OptionalResource -Arguments @('network', 'vnet', 'show', '--subscription', $SharedSubscriptionId, '-g', 'rg-hub', '-n', 'vnet-hub')
$firewall = Get-OptionalResource -Arguments @('resource', 'show', '--subscription', $SharedSubscriptionId, '-g', 'rg-hub', '-n', 'afw-hub',
    '--resource-type', 'Microsoft.Network/azureFirewalls', '--api-version', '2024-05-01')
$workspace = Get-OptionalResource -Arguments @('resource', 'show', '--subscription', $SharedSubscriptionId, '-g', 'rg-management', '-n', 'log-management',
    '--resource-type', 'Microsoft.OperationalInsights/workspaces', '--api-version', '2025-07-01')
$sqlMiIdentity = Get-OptionalResource -Arguments @('identity', 'show', '--subscription', $SharedSubscriptionId, '-g', 'rg-management', '-n', 'id-sqlmi-directory')
if (-not ($hubVnet -and $firewall -and $workspace -and $sqlMiIdentity)) {
    throw 'The hub is incomplete in the shared services subscription (vnet-hub, afw-hub, log-management or id-sqlmi-directory missing). Run scripts/Deploy-AlzLite.ps1 first.'
}
$hubRgId = (Invoke-AzureCli -Arguments @('group', 'show', '--subscription', $SharedSubscriptionId, '-n', 'rg-hub')).id
$firewallIp = $firewall.properties.ipConfigurations[0].properties.privateIPAddress
$firewallPolicyId = $firewall.properties.firewallPolicy.id
$firewallPolicy = Get-OptionalResource -Arguments @(
    'resource', 'show',
    '--subscription', $SharedSubscriptionId,
    '-g', 'rg-hub',
    '-n', 'afwp-hub',
    '--resource-type', 'Microsoft.Network/firewallPolicies',
    '--api-version', '2025-09-01'
)
$memberAppSubnet = $networkPlan.AppSubnet
$memberUpperHalf = $networkPlan.SpokeUpperHalf
[string[]] $existingSnat = @(
    if ($firewallPolicy -and $firewallPolicy.properties -and $firewallPolicy.properties.snat -and $firewallPolicy.properties.snat.privateRanges) {
        $firewallPolicy.properties.snat.privateRanges | ForEach-Object { [string] $_ }
    }
)

$datacenterVnet = Get-OptionalResource -Arguments @('network', 'vnet', 'show', '--subscription', $WorkloadSubscriptionId, '-g', 'rg-datacenter', '-n', 'vnet-datacenter')
$connectDatacenter = [bool] $datacenterVnet
# Re-runs leave nsg-sqlmi and rt-sqlmi alone: a PUT would remove the rules and routes SQL MI adds.
$miNsg = Get-OptionalResource -Arguments @('network', 'nsg', 'show', '--subscription', $WorkloadSubscriptionId, '-g', 'rg-spoke', '-n', 'nsg-sqlmi')
$miRouteTable = Get-OptionalResource -Arguments @('network', 'route-table', 'show', '--subscription', $WorkloadSubscriptionId, '-g', 'rg-spoke', '-n', 'rt-sqlmi')
$miNetworkExists = [bool] ($miNsg -and $miRouteTable)

# A member who already holds a direct Owner assignment of their own keeps it: ARM rejects a second
# identical assignment with a different GUID, and Remove-FactoryEnvironment.ps1 deletes only the ones carrying this description.
$ownerDescription = 'Created by Deploy-Vending.ps1 (Partner Modernization Factory)'
$assignMemberOwner = [bool] $MemberPrincipalId
if ($MemberPrincipalId) {
    $workloadScope = "/subscriptions/$WorkloadSubscriptionId"
    $ownApplied = @(Invoke-AzureCli -Arguments @('role', 'assignment', 'list', '--scope', $workloadScope, '--role', 'Owner', '--only-show-errors') |
            Where-Object { $_.principalId -eq $MemberPrincipalId -and $_.scope -eq $workloadScope -and $_.description -ne $ownerDescription })
    if ($ownApplied.Count -gt 0) { $assignMemberOwner = $false }

}
# A budget's start date can't change: keep the existing one on re-runs.
$budgetUri = "https://management.azure.com/subscriptions/$WorkloadSubscriptionId/providers/Microsoft.Consumption/budgets/${budgetName}?api-version=2024-08-01"
$budget = Get-OptionalResource -Arguments @('rest', '--method', 'get', '--uri', $budgetUri)
$budgetStart = if ($budget) { ([datetime] $budget.properties.timePeriod.startDate).ToString('yyyy-MM-dd') } else { (Get-Date).ToUniversalTime().ToString('yyyy-MM-01') }

Write-Information @"

Hub found in the shared services subscription:
  Hub VNet           $(Format-ResourceId $hubVnet.id)
  Firewall           afw-hub, private IP $firewallIp
  Firewall policy    $(Format-ResourceId $firewallPolicyId)
  DNS zones in       $(Format-ResourceId $hubRgId)
  Workspace          $(Format-ResourceId $workspace.id)
Vending member $MemberIndex to ${Location}:
  Placement          workload subscription into $MgPrefix-corp
  Spoke              rg-spoke, vnet-spoke $($networkPlan.SpokePrefix): snet-app .0/26, snet-pe .64/26, snet-sqlmi .128/26
  Datacenter         $(if ($connectDatacenter) { 'vnet-datacenter peered with the hub, DNS and rt-servers set' } else { 'not found: not connected. Re-run after deploying it.' })
  Firewall rules     rcg-member-$MemberIndex in afwp-hub
  Owner              $(if (-not $MemberPrincipalId) { 'skipped (no -MemberPrincipalId)' } elseif ($assignMemberOwner) { 'the member, on their workload subscription' } else { 'kept as it is: the member already holds a direct Owner assignment' })
  Hub Reader         $(if ($MemberPrincipalId) { 'the member, on the shared services subscription' } else { 'skipped (no -MemberPrincipalId)' })
  MG Reader          $(if ($MemberPrincipalId) { "verified via the foundation reader group on $MgPrefix" } else { 'not checked (no -MemberPrincipalId)' })
  Budget             $BudgetAmount a month from $budgetStart, alert at 80% to $BudgetEmail
  Defender for Cloud $(if ($SkipDefender) { 'left as it is (-SkipDefender)' } else { 'Foundational CSPM only on the workload subscription' })
Cost: no hourly cost. Peering traffic is billed per GB, and the hub's firewall processes it.

"@

$parametersFile = Join-Path ([System.IO.Path]::GetTempPath()) "vending-$([guid]::NewGuid()).parameters.json"
@{
    '$schema' = 'https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#'
    contentVersion = '1.0.0.0'
    parameters = @{
        location = @{ value = $Location }
        memberIndex = @{ value = $MemberIndex }
        mgPrefix = @{ value = $MgPrefix }
        workloadSubscriptionId = @{ value = $WorkloadSubscriptionId }
        sharedSubscriptionId = @{ value = $SharedSubscriptionId }
        hubVnetId = @{ value = $hubVnet.id }
        firewallPrivateIp = @{ value = $firewallIp }
        firewallPolicyId = @{ value = $firewallPolicyId }
        dnsZoneResourceGroupId = @{ value = $hubRgId }
        logAnalyticsWorkspaceId = @{ value = $workspace.id }
        memberPrincipalId = @{ value = $MemberPrincipalId }
        budgetAmount = @{ value = $BudgetAmount }
        budgetEmail = @{ value = $BudgetEmail }
        budgetStartDate = @{ value = $budgetStart }
        connectDatacenter = @{ value = $connectDatacenter }
        miNetworkExists = @{ value = $miNetworkExists }
        assignMemberOwner = @{ value = $assignMemberOwner }
        setDefenderFoundationalOnly = @{ value = -not $SkipDefender.IsPresent }
    }
} | ConvertTo-Json -Depth 5 | Set-Content -Path $parametersFile -Encoding utf8NoBOM -WhatIf:$false

$deploymentArgs = @('--management-group-id', $parentId, '--name', "vending-$MgPrefix-$MemberIndex", '--location', $Location,
    '--template-file', $template, '--parameters', "@$parametersFile")
$policyParametersFile = Join-Path ([System.IO.Path]::GetTempPath()) "vending-fwpolicy-$([guid]::NewGuid()).parameters.json"
try {
    if (-not $PSCmdlet.ShouldProcess("workload subscription of member $MemberIndex", 'Vend and connect to the hub')) {
        $PSNativeCommandUseErrorActionPreference = $false
        & az deployment mg what-if @deploymentArgs --only-show-errors
        return
    }
    $started = Get-Date
    Write-Information "Deployment started at $($started.ToString('HH:mm'))."
    if (-not $firewallPolicy) {
        throw 'afwp-hub could not be read in rg-hub of the shared services subscription. Run scripts/Deploy-AlzLite.ps1 first.'
    }
    if ($memberAppSubnet -notin $existingSnat -or $memberUpperHalf -notin $existingSnat) {
        $policyLocation = if ($hubVnet.location) { [string] $hubVnet.location } else { $Location }
        [string[]] $mergedSnat = @(@($existingSnat) + @($memberAppSubnet, $memberUpperHalf) | Where-Object { $_ } | Select-Object -Unique)
        @{
            '$schema' = 'https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#'
            contentVersion = '1.0.0.0'
            parameters = @{
                location = @{ value = $policyLocation }
                name = @{ value = 'afwp-hub' }
                extraSnatPrefixes = @{ value = @($mergedSnat) }
            }
        } | ConvertTo-Json -Depth 5 | Set-Content -Path $policyParametersFile -Encoding utf8NoBOM -WhatIf:$false
        Write-Information "Updating afwp-hub SNAT private ranges for member $MemberIndex before deploying child rule collections."
        $null = Invoke-AzureCli -Arguments @(
            'deployment', 'group', 'create',
            '--subscription', $SharedSubscriptionId,
            '-g', 'rg-hub',
            '--name', "vending-afwp-snat-$MemberIndex",
            '--template-file', $firewallPolicyTemplate,
            '--parameters', "@$policyParametersFile"
        )
    }
    $null = Invoke-AzureCli -Arguments (@('deployment', 'mg', 'create') + $deploymentArgs)
}
finally {
    Remove-Item -Path $parametersFile -Force -ErrorAction SilentlyContinue -WhatIf:$false
    Remove-Item -Path $policyParametersFile -Force -ErrorAction SilentlyContinue -WhatIf:$false
}

# Policy evaluation lags a subscription move: start a scan now rather than wait for the next cycle.
$PSNativeCommandUseErrorActionPreference = $false
& az policy state trigger-scan --subscription $WorkloadSubscriptionId --no-wait --only-show-errors
$elapsed = (Get-Date) - $started
Write-Information @"

Member $MemberIndex is vended ($([int] $elapsed.TotalMinutes) minutes). A policy compliance scan is running.
$(if ($connectDatacenter) { @"
The datacenter now uses the hub's DNS. Running VMs pick it up after a restart or ipconfig /renew:
  az vm restart --subscription <subscription-id> -g rg-datacenter -n vm-app01 --no-wait
  az vm restart --subscription <subscription-id> -g rg-datacenter -n vm-dev01 --no-wait
Then record the datacenter's policy exemptions and run the probes:
  ./scripts/New-DatacenterExemptions.ps1 -SubscriptionId <subscription-id> -Owner '<owner name>'
  ./scripts/Test-Connectivity.ps1 -SubscriptionId <subscription-id> -SharedSubscriptionId <shared-services-subscription-id> -MemberIndex $MemberIndex
"@ } else { 'Deploy the datacenter, then run this script again to connect it.' })
"@
