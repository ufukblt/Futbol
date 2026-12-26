# Canonical team registry — V1

## Current verified scope

The registry now contains the official **2026/27 first-team competition memberships** for all five target leagues: 96 clubs total.

| Competition | Code | Clubs |
|---|---|---:|
| Premier League | PL | 20 |
| La Liga | LL | 20 |
| Bundesliga | BL | 18 |
| Serie A | SA | 20 |
| Ligue 1 | L1 | 18 |
| **Total** | | **96** |

Each current-season club has:
- a provider-independent canonical team ID;
- a curated persistent canonical key;
- a country code;
- an official competition-roster alias;
- a separate 2026/27 competition-membership row;
- a source URL and verification timestamp.

## Identity model

- A club's canonical identity is provider-independent and does not contain a league ID.
- team_id is deterministically generated from a curated country code and persistent canonical_key.
- Keep canonical_key stable across display-name changes and promotion/relegation.
- Competition membership is a separate, season-specific relation.
- Provider IDs and source spellings are aliases/crosswalks, never canonical IDs.
- Resolve only exact provider IDs or explicitly approved aliases. No fuzzy matching.
- A team is verified for a competition-season only when its membership row is VERIFIED and contains evidence.

## Official evidence used for 2026/27

- Premier League: https://www.premierleague.com/en/news/4365156
- La Liga: https://www.laliga.com/en-US/laliga-easports/clubs
- Bundesliga: https://www.bundesliga.com/en/bundesliga/clubs
- Serie A: FIGC National Licence participation list: https://www.figc-cru.com/comunicati_files/f146967c46ec00eb3ea474258b2444aa.pdf
- Ligue 1: https://ligue1.com/en/competitions/ligue1mcdonalds/standings?season=2026

## Files

- teams.csv: canonical club identities.
- team_aliases.csv: official roster names scoped to each league. Provider-specific aliases must be added separately after exact cross-check.
- team_season_memberships.csv: competition and season membership evidence.

The 2026/27 membership set is not a historical crosswalk. Earlier seasons, promotion/relegation timelines, and provider-specific team IDs remain to be reconciled. Existing forecast locks have not been modified; their home/away names must be linked by a separate immutable identity audit before they can be counted as fully canonicalized.

## Validation

Run:

    python canonical_team_registry.py --teams data/team_registry/teams.csv --aliases data/team_registry/team_aliases.csv --memberships data/team_registry/team_season_memberships.csv
    python -m unittest -v test_canonical_team_registry.py

A passing 2026/27 roster check does not by itself close Phase 1. Historical season memberships and source-specific alias crosswalks remain required.
