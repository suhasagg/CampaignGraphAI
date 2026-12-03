# Adobe Experience Cloud integration boundary

CampaignGraph AI is independent. It provides a normalized graph import API, not a live Adobe connector. No Adobe credentials, network calls, proprietary schemas or activation endpoints are bundled.

Suggested mapping from authorized aggregated exports (field names vary by source and version):

| Source | Graph model |
|---|---|
| AEP audience definitions / aggregate segment summaries | Audience nodes |
| Journey Optimizer campaign and journey metadata | Campaign, Journey, Channel nodes |
| Approved creative metadata | Creative nodes |
| Analytics and Target experiment summaries | Experiment, Metric nodes |
| Tenant consent and suppression policies | Policy nodes |

Create stable tenant-local IDs and preserve source references, timestamps, data lineage and classification in the source/text fields. Do not ingest profile identities, raw event streams, email addresses, or personal information into the demo. Required demo anchors for policy review are `consent`, `fatigue` and the selected `loyal`, `new` or `dormant` audience. The simulation uses those three fixed audience classes and three channels; importing additional graph entities does not create model parameters automatically.

`examples/graph-import.json` is CampaignGraph's own schema, not a representation of an Adobe API response. Import via admin:

```bash
curl -s http://localhost:8000/api/graph/import -H 'X-API-Key: demo-admin' -H 'Content-Type: application/json' --data @examples/graph-import.json
```

For a real connector, register an authorized OAuth Server-to-Server integration in Adobe Developer Console, scope access to the appropriate organization, product profile and sandbox, implement pagination and retries, and transform approved aggregates into the graph schema. Respect platform API limits, retention and consent. Validate against an isolated Adobe development sandbox. Never send real profile data to remote model services without authorization.

Official references:
- https://developer.adobe.com/journey-optimizer-apis/
- https://experienceleague.adobe.com/en/docs/journey-optimizer/using/campaigns/get-started-with-campaigns
- https://experienceleague.adobe.com/en/docs/journey-optimizer/using/connect-systems/apis/first-api-call
