# Phase 1 Source Rights Audit V66

Audit date: 2027-01-01 (Europe/Istanbul)
Primary evidence: `source_rights_registry.csv` blob `f13cf4166dd9c81871ef468b08d86937c6c13e5a`, V65 source research reports and live Supabase registry/table evidence.

## Decisions

| Provider | Rights decision | Data-use boundary |
|---|---|---|
| OpenFootball | CC0 dataset candidate; upstream disclaimer remains | Historical Form/results only; no xG |
| OpenLigaDB | ODbL 1.0 | Attribution/share-alike; secondary results/team ID QA |
| Football Charts | Private personal use permitted by reviewed terms | Private Form training/storage only; no raw redistribution or public/commercial use |
| PitchAPI | Internal research only | Betting integration and upstream competition rights unresolved |
| XGMind | Unverified upstream provenance/licence | Restricted research only; no production training/locks |
| 11footy | CC BY-NC 4.0 | Non-commercial historical research only; isolated from XGMind |
| OpenPlay | Repository claims CC BY 4.0; underlying WhoScored/Opta rights unclear | Quarantined; no ingestion/production until upstream rights clarified and release checksums verified |
| BSD | Provider licence permits internal R&D; upstream rights unclear | Experimental/quarantined; no production feature or eligible locks |
| StrikerAPI | Limited/paid access; use-specific permissions | Do not resume paid calls without approval; only previously audited Form V2 locks remain counted |
| Understat | No official API; website scrape terms/upstream model unclear | Unavailable/unverified |
| StatsBomb Open Data | Research-oriented selected competitions/seasons | Historical benchmark only |
| Football-Data.co.uk | Private-individual conditions; automated AI/bot/scraper training excluded in reviewed notice | Manual private historical QA only |
| Football-Data.org | Model-training/betting terms unresolved | Written clarification required before automated model use |
| SportsDataIO | Free trial scrambled; soccer requires commercial quote | Not a free production source |
| Injury Wire | Public reference, bulk use restricted | Written permission required for ingestion |
| withqwerty availability-data | No explicit dataset licence found | Historical research only |
| SportStatsAPI Free | Free tier narrow and limited; no required advanced features | Exclude as primary source |

## Required legal/provenance blockers

1. XGMind: obtain the exact root licence and identify upstream xG provider/model and redistribution/training rights. Existing metadata label CC-BY-4.0 is not sufficient when GitHub root licence and upstream rights are unresolved.
2. PitchAPI: obtain written permission for private betting-model integration and clarify third-party competition-data rights.
3. BSD: identify upstream providers/rights and obtain explicit clarification for the intended private betting-model use. Provider terms alone do not settle third-party rights.
4. OpenPlay: verify official release files against advertised checksums and clarify Opta/WhoScored upstream rights.
5. Football-Data.org: written model training, betting and retention clarification.
6. Injury Wire: written bulk/API permission before any ingestion.

No new legal permission was inferred from free access, public visibility or repository metadata. No provider has been promoted by this audit.
