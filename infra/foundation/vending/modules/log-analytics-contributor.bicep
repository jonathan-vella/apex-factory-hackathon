// Log Analytics Contributor for the member on log-management, so the archetype they deploy can
// link Application Insights and create diagnostic settings targeting the central workspace.
targetScope = 'resourceGroup'

param memberPrincipalId string

var logAnalyticsContributorRole = '92aaf0da-9dab-42b6-94a3-d43ce8d16293'

resource workspace 'Microsoft.OperationalInsights/workspaces@2025-07-01' existing = {
  name: 'log-management'
}

resource memberLogAnalyticsContributor 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: workspace
  name: guid(workspace.id, memberPrincipalId, logAnalyticsContributorRole)
  properties: {
    principalId: memberPrincipalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', logAnalyticsContributorRole)
  }
}
