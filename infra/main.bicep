targetScope = 'subscription'

@description('Environment name used for resource naming.')
param environmentName string

@description('Azure region for all resources.')
param location string

@description('Resource group name for this deployment.')
param resourceGroupName string

@description('Container image used before azd deploy updates the app image.')
param imageName string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'

@description('App login username selected by the deployer.')
param appUsername string

@secure()
@description('App login password stored as a Container Apps secret.')
param appPassword string

@secure()
@description('Session signing secret stored as a Container Apps secret.')
param sessionSecret string

@secure()
@description('Database administrator password generated uniquely for each deployment.')
param postgresPassword string = 'Az!${newGuid()}'

@description('Optional custom host name to bind after DNS validation. Leave empty to use the Container Apps URL.')
param customDomainName string = ''

var suffix = uniqueString(subscription().id, environmentName, location)
var safeName = toLower(replace(environmentName, '-', ''))
var shortName = take(safeName, 10)
var acrName = take('${safeName}${suffix}acr', 50)
var logName = 'log-${environmentName}-${suffix}'
var envName = 'cae-${environmentName}-${suffix}'
var appName = 'ca-${shortName}-web-${suffix}'
var acrPullIdentityName = 'id-${shortName}-acr-${suffix}'
var storageName = take('${safeName}${suffix}st', 24)
var postgresName = 'pg-${environmentName}-${suffix}'
var vnetName = 'vnet-${environmentName}-${suffix}'
var databaseName = 'readiness'
var postgresAdmin = 'readinessadmin'
var databaseUrl = 'postgresql+asyncpg://${postgresAdmin}:${postgresPassword}@${postgresName}.postgres.database.azure.com:5432/${databaseName}?ssl=require'

resource rg 'Microsoft.Resources/resourceGroups@2025-04-01' = {
  name: resourceGroupName
  location: location
}

module app './resources.bicep' = {
  name: 'az-readiness-resources'
  scope: rg
  params: {
    location: location
    environmentName: environmentName
    imageName: imageName
    acrName: acrName
    logName: logName
    envName: envName
    appName: appName
    acrPullIdentityName: acrPullIdentityName
    storageName: storageName
    postgresName: postgresName
    databaseName: databaseName
    postgresAdmin: postgresAdmin
    postgresPassword: postgresPassword
    databaseUrl: databaseUrl
    appUsername: appUsername
    appPassword: appPassword
    sessionSecret: sessionSecret
    customDomainName: customDomainName
    vnetName: vnetName
  }
}

output AZURE_CONTAINER_REGISTRY_ENDPOINT string = app.outputs.acrLoginServer
output AZURE_CONTAINER_APPS_ENVIRONMENT_NAME string = envName
output AZURE_CONTAINER_APP_NAME string = appName
output SERVICE_WEB_URI string = app.outputs.appUrl
output CUSTOM_DOMAIN_NAME string = customDomainName
output CUSTOM_DOMAIN_VERIFICATION_ID string = app.outputs.customDomainVerificationId
output DNS_CNAME_TARGET string = app.outputs.appFqdn
