# Production costs

**Local Demo uses $0 in API fees.** It consumes local CPU, disk and electricity. All external spending limits start at zero. There were no paid generation requests during verification.

## Control spending

Set the three backend ceilings in your private `.env` file. Each value is USD. A zero in any field blocks billable generation.

```dotenv
REELFORGE_MAX_JOB_USD=0
REELFORGE_MAX_DAY_USD=0
REELFORGE_MAX_MONTH_USD=0
REELFORGE_AI_REVIEW=0
REELFORGE_USD_ILS=
```

Set the studio's project budget separately. The smaller of this amount and the server job limit applies. Job limits span versions of the same project. Day and month boundaries use UTC. An optional `REELFORGE_USD_ILS` value sets the number of shekels per USD for display. Supply a current rate if you want a conversion. Charging and enforcement use USD.

Use Dry run to see assumptions and line items before spending. An estimate depends on final scene counts, prompt length and the selected providers. The ledger reserves enough headroom for each operation, so a low allowance can stop a job even when its estimate fits. A dry run never generates assets.

## Rates checked on 2026-12-13

| Service | Standard price in USD | Source |
| --- | --- | --- |
| GPT-6.3 Astra | $8 per million input tokens, $0.40 for cached input, $40 for output. Thirty-minute cache writes cost $10 per million. | [OpenAI](https://developers.openai.com/api/docs/models/gpt-6.3-astra) |
| GPT-5.4 mini | $0.75 per million input tokens, $0.075 cached, $4.50 output | [OpenAI](https://developers.openai.com/api/docs/models/gpt-5.4-mini) |
| GPT-Image-2.6 Flare | $5 per million text input tokens and $30 per million image output tokens | [OpenAI](https://developers.openai.com/api/docs/models/gpt-image-2.6-flare) |
| TTS-1 | $15 per million characters through its announced retirement | [OpenAI](https://developers.openai.com/api/docs/models/tts-1) |
| Runway Gen-4.5 | 12 credits per generated second at $0.01 per credit | [Runway](https://docs.dev.runwayml.com/guides/pricing/) |
| Pexels stock search | Free within API quotas and license terms | [Pexels](https://www.pexels.com/api/documentation/) |

For one 30-second, five-shot project, 2,500 input and 1,000 output tokens imply **$0.0600 for Astra** or **$0.006375 for Mini**. At 390 characters, TTS-1 adds about $0.00585. Five six-second Gen-4.5 clips add $3.60. Five generated stills instead add approximately $0.155 if each uses 200 text input tokens and 1,000 image output tokens. The image token figures are planning assumptions. OpenAI bills according to measured usage. Optional visual review, extra revisions, taxes, currency conversion and local resources can change totals.

## Reading and recovering a ledger

The backend stores operation fingerprints and receipts in `provider-costs.sqlite3` under the configured data directory. `cost.json` records pricing sources and the project report. Estimated USD is a forecast. Calculated USD uses reported usage or measured request units. Reserved USD includes pending calls and unconfirmed costs. Confirmed USD stays unknown for paid activity until billing is independently reconciled. The remaining server ceilings include outstanding reservations. OpenAI cache-write details, account discounts and provider adjustments may change the invoice.

Each paid call reserves capacity in an immediate SQLite transaction. An identical successful operation within a project reuses its stored result. A definitive pre-inference rejection releases the reserve. Requests with lost responses, post-acceptance errors or missing usage retain a hold. The worker avoids replaying uncertain submissions, including Runway tasks accepted before an interruption.

For a pending or uncertain operation, match its timestamp and remote task ID against the provider's billing records. Preserve the database and cached media. Restore a missing cached asset from backup. Manual ledger reconciliation requires verified provider evidence and a database backup. The studio currently has no automatic billing-import or dispute workflow.
