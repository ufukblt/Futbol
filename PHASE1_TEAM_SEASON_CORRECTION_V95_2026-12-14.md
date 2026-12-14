# PHASE 1 CORRECTION — V94 TEAM-SEASON REVIEW V95 — 2026-12-14

## Correction to V94
V94 correctly withheld further quarantine pending proof, but its wording listed several clubs as "review candidates" without checking the current 2026/27 official league rosters. That list must not be read as evidence that those clubs are contaminants. The 2026/27 official rosters show that many of the named clubs are valid current-season participants.

## Direct 2026/27 verification against official league sources
The XGMind candidate view's 2026 season team union was queried directly. The resulting names and counts were:

- Premier League: 20 teams — Arsenal, Aston Villa, Bournemouth, Brentford, Brighton, Chelsea, Coventry, Crystal Palace, Everton, Fulham, Hull City, Ipswich, Leeds, Liverpool, Manchester City, Manchester United, Newcastle, Nottingham Forest, Sunderland, Tottenham.
- La Liga: 20 teams — Alaves, Athletic Club, Atletico Madrid, Barcelona, Celta Vigo, Deportivo La Coruna, Elche, Espanyol, Getafe, Levante, Malaga, Osasuna, Racing Santander, Rayo Vallecano, Real Betis, Real Madrid, Real Sociedad, Sevilla, Valencia, Villarreal.
- Bundesliga: 18 teams — 1. FC Köln, 1899 Hoffenheim, Bayer Leverkusen, Bayern München, Borussia Dortmund, Borussia Mönchengladbach, Eintracht Frankfurt, FC Augsburg, FC Schalke 04, FSV Mainz 05, Hamburger SV, RB Leipzig, SC Freiburg, SC Paderborn 07, SV Elversberg, Union Berlin, VfB Stuttgart, Werder Bremen.
- Ligue 1: 18 teams — Angers, Auxerre, Estac Troyes, Le Havre, Le Mans, Lens, Lille, Lorient, Lyon, Marseille, Monaco, Nice, Paris FC, Paris Saint Germain, Rennes, Stade Brestois 29, Strasbourg, Toulouse.
- Serie A: 20 teams — AC Milan, AS Roma, Atalanta, Bologna, Cagliari, Como, Fiorentina, Frosinone, Genoa, Inter, Juventus, Lazio, Lecce, Monza, Napoli, Parma, Sassuolo, Torino, Udinese, Venezia.

These lists match the official 2026/27 league sources reviewed:
- Premier League official "Which teams play in the Premier League?" 2026/27 roster: https://www.premierleague.com/en/news/4365156/new-to-the-premier-league-heres-all-you-need-to-know
- LALIGA official 2026/27 clubs: https://www.laliga.com/en-US/laliga-easports/clubs
- Bundesliga official 2026/27 clubs: https://www.bundesliga.com/en/bundesliga/clubs
- Lega Serie A official 2026/27 club statistics: https://www.legaseriea.it/serie-a/statistiche/clubs
- Ligue 1 official 2026/27 fixture calendar includes the participating clubs: https://ligue1.com/en/articles/l1_article_5284-ligue-1-mc-donald-s-le-calendrier-de-la-saison-26-27

## Consequence
1. The 2026/27 XGMind candidate team membership check passes at the team-union/count level against these official sources.
2. This does NOT prove every individual XGMind match row belongs to the correct competition: provider competition IDs, match dates, round identity, and both team membership still need row-level validation.
3. V94's named club review list is a list of season-sensitive examples, not a verified contamination list. Do not quarantine those clubs merely because they appear there.
4. The earlier 882 explicitly identified foreign-competition rows remain quarantined; this correction does not restore them.
5. Historical seasons 2022/23–2025/26 still require independent official roster evidence. Do not extrapolate 2026/27 rosters backwards or forwards.
6. Keep the 6,719 candidate rows out of production training until row-level competition identity and historical season membership are validated.
7. No model coefficients, raw archive rows, or forecast locks were changed.

## Phase 1 status
HOLD. The current-season roster gate is materially improved, but full historical row-level integrity, XGMind upstream rights, prospective lock target (100 total; at least 20 per league), and walk-forward/calibration acceptance gates remain open.
