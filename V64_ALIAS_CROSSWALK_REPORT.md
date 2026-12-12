# V64 Team Alias Crosswalk Report

The source-scoped alias registry is `team_alias_registry_v64.json`. Alias targets are canonical team keys; source names are not treated as interchangeable outside their league/source scope.

## Reviewed alias inventory

| League | Open-Matchday aliases | ESPN aliases | Canonical target sets equal |
|---|---:|---:|---|
| Premier League | 13 | 13 | Yes |
| La Liga | 15 | 15 | Yes |
| Bundesliga | 8 | 8 | Yes |
| Serie A | 2 | 2 | Yes |
| Ligue 1 | 14 | 14 | Yes |

The OpenFootball crosswalk currently contains 8 explicit Premier League mappings only. Other OpenFootball leagues remain unaliased; exact normalized names may still match, but no inferred/fuzzy mapping is accepted.

## Controls
- Aliases are league- and provider-specific.
- Normalized duplicate alias keys are rejected by `validate_alias_registry`.
- Fuzzy matching is not used for accepted reconciliation.
- Unknown names remain unmatched.
- The canonical target key for Manchester United is `manutd` across the currently reviewed PL source mappings.
- Equal canonical target sets for Open-Matchday and ESPN do not prove full club coverage or fixture reconciliation; counts above are only explicit alias entries.

## Validation
The 155-test regression run includes cross-source canonical-key set checks, source-scope checks, league-scope checks and normalized collision rejection. This validates the alias registry structure, not every season fixture identity.
