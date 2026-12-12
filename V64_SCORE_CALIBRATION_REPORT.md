# V64 Score Calibration Report

The available 356-match retrospective audit provides aggregate scoreline and 1X2 metrics, but the V64 run has not generated a new per-league reliability curve, calibration table or bootstrap interval. Therefore no HIGH CONFIDENCE score label is authorized.

V64 adds `scoreline_engine_v64.py` as a separate score-distribution challenger with independent Poisson, Dixon-Coles low-score adjustment and bivariate Poisson methods. It returns a normalized score matrix, top-1/top-3/top-5, 1X2, O/U 2.5, BTTS, total-goals and goal-difference distributions. Calibration remains `NOT_ESTABLISHED`; confidence is explicitly `NOT_ASSIGNED` until genuine chronological evaluation is available. CI run 49039062076 passed 116 tests, including the scoreline distribution consistency suite.

The score probability matrix must sum to 1 within numerical tolerance; exact score, top-3 and top-5 metrics must be calculated on the same eligible match sample. The production release gate remains open until per-league, chronological calibration evidence is generated from genuine pre-match snapshots.
