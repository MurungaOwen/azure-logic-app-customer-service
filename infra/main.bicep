param location string = 'southafricanorth'
param appNamePrefix string = 'az-cust-agent'
param openAiName string = '${appNamePrefix}-openai-${uniqueString(resourceGroup().id)}'
param openAiDeploymentName string = 'gpt-4o-mini'
param functionAppName string = '${appNamePrefix}-func-${uniqueString(resourceGroup().id)}'
param storageAccountName string = '${toLower(appNamePrefix)}st${uniqueString(resourceGroup().id)}'
param zendeskSubdomain string = 'demo'
@secure() param zendeskApiToken string = ''
@secure() param twilioAccountSid string = ''
@secure() param twilioAuthToken string = ''
param twilioWhatsappNumber string = ''
@secure() param acsConnectionString string = ''
param acsSmsNumber string = ''
param conversationsTableName string = 'conversations'
@description('Resource ID of the Azure Communication Services resource, e.g. /subscriptions/.../communicationServices/name. Leave empty to skip the SMS Event Grid subscription.')
param acsResourceId string = ''

resource openAiService 'Microsoft.CognitiveServices/accounts@2023-05-01' = {
  name: openAiName
  location: location
  kind: 'OpenAI'
  sku: { name: 'S0' }
  properties: { customSubDomainName: toLower(openAiName) }
}

resource openAiDeployment 'Microsoft.CognitiveServices/accounts/deployments@2023-05-01' = {
  parent: openAiService
  name: openAiDeploymentName
  sku: { name: 'Standard', capacity: 10 }
  properties: { model: { format: 'OpenAI', name: 'gpt-4o-mini', version: '2024-07-18' } }
}

resource storage 'Microsoft.Storage/storageAccounts@2023-01-01' = {
  name: storageAccountName
  location: location
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
}

resource hostingPlan 'Microsoft.Web/serverfarms@2023-01-01' = {
  name: '${functionAppName}-plan'
  location: location
  sku: { name: 'Y1', tier: 'Dynamic' }
}

resource functionApp 'Microsoft.Web/sites@2023-01-01' = {
  name: functionAppName
  location: location
  kind: 'functionapp,linux'
  properties: {
    serverFarmId: hostingPlan.id
    siteConfig: {
      linuxFxVersion: 'python|3.11'
      appSettings: [
        { name: 'AZURE_OPENAI_ENDPOINT', value: openAiService.properties.endpoint }
        { name: 'AZURE_OPENAI_API_KEY', value: openAiService.listKeys().key1 }
        { name: 'AZURE_OPENAI_DEPLOYMENT_NAME', value: openAiDeploymentName }
        { name: 'ZENDESK_SUBDOMAIN', value: zendeskSubdomain }
        { name: 'ZENDESK_API_TOKEN', value: zendeskApiToken }
        { name: 'TWILIO_ACCOUNT_SID', value: twilioAccountSid }
        { name: 'TWILIO_AUTH_TOKEN', value: twilioAuthToken }
        { name: 'TWILIO_WHATSAPP_NUMBER', value: twilioWhatsappNumber }
        { name: 'ACS_CONNECTION_STRING', value: acsConnectionString }
        { name: 'ACS_SMS_NUMBER', value: acsSmsNumber }
        { name: 'CONVERSATIONS_TABLE_NAME', value: conversationsTableName }
        { name: 'TABLE_STORAGE_CONNECTION_STRING', value: 'DefaultEndpointsProtocol=https;AccountName=${storage.name};AccountKey=${storage.listKeys().keys[0].value};EndpointSuffix=core.windows.net' }
        { name: 'FUNCTIONS_EXTENSION_VERSION', value: '~4' }
        { name: 'FUNCTIONS_WORKER_RUNTIME', value: 'python' }
      ]
    }
  }
  dependsOn: [ storage, openAiService, hostingPlan ]
}

resource smsSystemTopic 'Microsoft.EventGrid/systemTopics@2022-06-15' = if (!empty(acsResourceId)) {
  name: '${appNamePrefix}-acs-sms-topic'
  location: 'global'
  properties: {
    source: acsResourceId
    topicType: 'Microsoft.Communication.CommunicationServices'
  }
}

resource smsEventSubscription 'Microsoft.EventGrid/systemTopics/eventSubscriptions@2022-06-15' = if (!empty(acsResourceId)) {
  parent: smsSystemTopic
  name: 'sms-received'
  properties: {
    filter: {
      includedEventTypes: [ 'Microsoft.Communication.SMSReceived' ]
      enableAdvancedFilteringOnArrays: false
    }
    destination: {
      endpointType: 'AzureFunction'
      properties: {
        resourceId: functionApp.id
        functionName: 'webhook_sms'
        maxEventsPerBatch: 1
        preferredBatchSizeInKilobytes: 64
      }
    }
  }
}

output functionAppName string = functionAppName
output openAiEndpoint string = openAiService.properties.endpoint
output storageAccountName string = storage.name
