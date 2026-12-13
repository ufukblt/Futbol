# Wyscout-derived xG experiment — implementation status

## Source and scope
- Source: Pappalardo et al. (2019), Figshare collection 4415000.
- Licence: CC BY 4.0; attribution must be retained.
- Coverage: 2017/18 only, five leagues, approximately 1,941 matches.
- Source data contains shot events, locations and observed outcomes; it does NOT contain provider xG.

## Model
- Independent logistic-regression model estimating non-penalty shot goal probability.
- Uses distance, angle, lateral distance and header interactions.
- Penalty events are not included: the dataset represents penalties as Free Kick events, while the model consumes Shot events only.
- Own-goal-tagged events and malformed coordinates are excluded.
- Chronological holdout: final 20% of distinct matches within each league. No match is split across train/test.
- Reports Brier score, log loss, ROC AUC and per-league metrics.

## Safety gates
- Model ID: wyscout-derived-xg-2017-18-v1.
- Never combine with XGMind, PitchAPI, OpenPlay or StrikerAPI xG.
- Experimental only; no current-season use and no production promotion based on this single season.
- Workflow publishes a model card and held-out predictions as a 30-day GitHub Actions artifact; it does not publish raw event data or alter the 529-match archive.
- The result is not a sportsbook feed or provider xG.

## Run
GitHub Actions → Wyscout derived xG experiment → Run workflow.
The workflow also runs on relevant code changes to main.
