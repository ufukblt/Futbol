#!/usr/bin/env python3
"""Train an isolated Wyscout-derived shot-quality model on the CC BY 4.0 2017/18 archive.

This is NOT provider-supplied xG. It is a locally estimated probability of a non-penalty
shot resulting in a goal. The workflow publishes only a model card and held-out predictions.
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, re, sys, urllib.request, zipfile
from pathlib import Path
from datetime import datetime, timezone
import ijson
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score

COLLECTION_ID = 4415000
FIGSHARE_API = "https://api.figshare.com/v2"
COMPETITIONS = {
    "England": "Premier League",
    "Spain": "La Liga",
    "Germany": "Bundesliga",
    "Italy": "Serie A",
    "France": "Ligue 1",
}
GOAL_TAG = 101
OWN_GOAL_TAG = 102
HEADER_TAG = 403
MODEL_ID = "wyscout-derived-xg-2017-18-v1"
FEATURES = ["distance_m", "angle_rad", "abs_lateral_m", "is_header", "header_x_distance", "header_x_angle"]

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def safe_extract(zip_path: Path, out_dir: Path) -> None:
    root = out_dir.resolve()
    with zipfile.ZipFile(zip_path) as z:
        for item in z.infolist():
            target = (out_dir / item.filename).resolve()
            if root not in target.parents and target != root:
                raise ValueError("Unsafe archive path")
        z.extractall(out_dir)

def download_archive(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(f"{FIGSHARE_API}/collections/{COLLECTION_ID}/articles?page_size=100",
                                 headers={"User-Agent": "Futbol-Wyscout-Derived-XG/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        articles = json.load(r)
    wanted = {"events.zip", "matches.zip", "tags2name.csv", "eventid2name.csv"}
    found = {}
    for article in articles:
        req = urllib.request.Request(f"{FIGSHARE_API}/articles/{article['id']}",
                                     headers={"User-Agent": "Futbol-Wyscout-Derived-XG/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            detail = json.load(r)
        for f in detail.get("files", []):
            if f.get("name") in wanted:
                found[f["name"]] = f
    missing = wanted - set(found)
    if missing:
        raise RuntimeError("FIGSHARE_FILES_MISSING:" + ",".join(sorted(missing)))
    manifest = {}
    for name in sorted(wanted):
        meta = found[name]
        target = out_dir / name
        if not target.exists():
            req = urllib.request.Request(meta["download_url"], headers={"User-Agent": "Futbol-Wyscout-Derived-XG/1.0"})
            md5 = hashlib.md5()
            with urllib.request.urlopen(req, timeout=180) as r, target.open("wb") as w:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    md5.update(chunk)
                    w.write(chunk)
            if md5.hexdigest().lower() != str(meta["supplied_md5"]).lower():
                target.unlink(missing_ok=True)
                raise RuntimeError("FIGSHARE_MD5_MISMATCH:" + name)
        manifest[name] = {"size_bytes": target.stat().st_size, "sha256": sha256_file(target),
                          "figshare_file_id": meta["id"], "md5": meta["supplied_md5"]}
        if name.endswith(".zip"):
            safe_extract(target, out_dir)
    return manifest

def load_matches(data_dir: Path) -> dict:
    matches = {}
    for comp, league in COMPETITIONS.items():
        path = data_dir / f"matches_{comp}.json"
        if not path.exists():
            raise FileNotFoundError(f"Missing extracted file: {path.name}")
        with path.open(encoding="utf-8") as f:
            rows = json.load(f)
        for m in rows:
            try:
                match_id = str(m["wyId"])
                dt = str(m.get("dateutc") or m.get("date") or "")[:10]
                if not re.match(r"^\d{4}-\d{2}-\d{2}$", dt):
                    continue
                matches[(comp, match_id)] = {"league": league, "date": dt}
            except (KeyError, TypeError):
                continue
    return matches

def event_to_row(event: dict, competition: str, match_meta: dict):
    if not isinstance(event, dict) or event.get("eventName") != "Shot":
        return None
    tags = event.get("tags") or []
    tag_ids = {t.get("id") for t in tags if isinstance(t, dict)}
    if OWN_GOAL_TAG in tag_ids:
        return None
    positions = event.get("positions") or []
    if not positions or not isinstance(positions[0], dict):
        return None
    try:
        x = float(positions[0]["x"])
        y = float(positions[0]["y"])
        if not (0 <= x <= 100 and 0 <= y <= 100):
            return None
        match_id = str(event["matchId"])
        meta = match_meta.get((competition, match_id))
        if not meta:
            return None
        # Wyscout coordinates are attacking-direction normalized: x=100 is always the opponent goal.
        x_m = x * 1.05
        y_m = y * 0.68
        dx = 105.0 - x_m
        dy = 34.0 - y_m
        distance = math.hypot(dx, dy)
        post_y1, post_y2 = 34.0 - 3.66, 34.0 + 3.66
        v1 = (105.0 - x_m, post_y1 - y_m)
        v2 = (105.0 - x_m, post_y2 - y_m)
        dot = v1[0]*v2[0] + v1[1]*v2[1]
        n1 = math.hypot(*v1); n2 = math.hypot(*v2)
        angle = math.acos(max(-1.0, min(1.0, dot / max(n1*n2, 1e-9))))
        header = int(HEADER_TAG in tag_ids)
        goal = int(GOAL_TAG in tag_ids)
        return {
            "league": meta["league"], "competition": competition, "match_id": match_id,
            "event_id": str(event.get("id", "")), "match_date": meta["date"],
            "distance_m": distance, "angle_rad": angle,
            "abs_lateral_m": abs(y_m - 34.0), "is_header": header,
            "goal": goal
        }
    except (KeyError, TypeError, ValueError, OverflowError):
        return None

def extract_shots(data_dir: Path, match_meta: dict) -> list:
    rows = []
    for comp in COMPETITIONS:
        path = data_dir / f"events_{comp}.json"
        if not path.exists():
            raise FileNotFoundError(f"Missing extracted file: {path.name}")
        count = 0
        with path.open("rb") as f:
            for event in ijson.items(f, "item"):
                row = event_to_row(event, comp, match_meta)
                if row is not None:
                    rows.append(row)
                    count += 1
        print(f"SHOT_EVENTS:{comp}:{count}", flush=True)
    return rows

def chronological_split(rows: list, test_fraction: float = 0.20):
    holdout_ids = {}
    for comp in COMPETITIONS:
        league_rows = [r for r in rows if r["competition"] == comp]
        dated = sorted({(r["match_date"], r["match_id"]) for r in league_rows})
        if len(dated) < 50:
            raise ValueError(f"INSUFFICIENT_MATCHES_FOR_SPLIT:{comp}:{len(dated)}")
        cut = max(1, min(len(dated)-1, int(math.floor(len(dated)*(1-test_fraction)))))
        holdout_ids[comp] = {mid for _, mid in dated[cut:]}
    train = [r for r in rows if r["match_id"] not in holdout_ids[r["competition"]]]
    test = [r for r in rows if r["match_id"] in holdout_ids[r["competition"]]]
    if not train or not test:
        raise ValueError("EMPTY_TRAIN_OR_TEST_SPLIT")
    if any((r["match_id"] in holdout_ids[r["competition"]]) for r in train):
        raise ValueError("TEMPORAL_LEAKAGE_IN_TRAIN")
    return train, test, {k: len(v) for k, v in holdout_ids.items()}

def matrix(rows: list):
    X = np.asarray([[r["distance_m"], r["angle_rad"], r["abs_lateral_m"],
                     r["is_header"], r["is_header"]*r["distance_m"],
                     r["is_header"]*r["angle_rad"]] for r in rows], dtype=float)
    y = np.asarray([r["goal"] for r in rows], dtype=int)
    return X, y

def train_model(rows: list, dataset_manifest: dict):
    train, test, holdout_match_counts = chronological_split(rows)
    X_train, y_train = matrix(train)
    X_test, y_test = matrix(test)
    if len(set(y_train.tolist())) < 2 or len(set(y_test.tolist())) < 2:
        raise ValueError("BOTH_CLASSES_REQUIRED_IN_TRAIN_AND_HOLDOUT")
    model = LogisticRegression(alpha=1.0, solver="lbfgs", max_iter=3000, random_state=42)
    model.fit(X_train, y_train)
    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)
    metrics = {
        "holdout_shots": int(len(y_test)),
        "holdout_goals": int(y_test.sum()),
        "holdout_goal_rate": float(y_test.mean()),
        "brier_score": float(brier_score_loss(y_test, probabilities)),
        "log_loss": float(log_loss(y_test, probabilities, labels=[0,1])),
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
        "accuracy_at_0_5": float((predictions == y_test).mean())
    }
    per_league = {}
    for league in sorted({r["league"] for r in test}):
        idx = np.asarray([i for i,r in enumerate(test) if r["league"] == league], dtype=int)
        if len(idx) and len(set(y_test[idx].tolist())) == 2:
            per_league[league] = {
                "holdout_shots": int(len(idx)), "holdout_goals": int(y_test[idx].sum()),
                "brier_score": float(brier_score_loss(y_test[idx], probabilities[idx])),
                "log_loss": float(log_loss(y_test[idx], probabilities[idx], labels=[0,1])),
                "roc_auc": float(roc_auc_score(y_test[idx], probabilities[idx]))
            }
        else:
            per_league[league] = {"holdout_shots": int(len(idx)), "metrics_status": "INSUFFICIENT_CLASS_VARIATION"}
    model_card = {
        "model_id": MODEL_ID, "provider": "Wyscout-derived-local-model",
        "source_dataset": "Pappalardo et al. 2019 / Figshare collection 4415000",
        "source_license": "CC BY 4.0", "attribution": "Pappalardo et al. (2019); Wyscout",
        "source_doi": "10.1038/s41597-019-0247-7",
        "coverage": "2017/18 only; Premier League, La Liga, Bundesliga, Serie A, Ligue 1",
        "source_provides_xg": False, "xg_semantics": "locally estimated non-penalty shot goal probability",
        "model_type": "logistic_regression", "features": FEATURES,
        "split": "chronological per league; final 20% of distinct matches held out",
        "training_shots": int(len(y_train)), "training_goals": int(y_train.sum()),
        "holdout_match_counts": holdout_match_counts, "metrics_overall": metrics,
        "metrics_by_league": per_league,
        "coefficients": [float(v) for v in model.coef_[0]],
        "intercept": float(model.intercept_[0]),
        "dataset_files": dataset_manifest,
        "promotion_status": "EXPERIMENTAL_NOT_FOR_PRODUCTION",
        "limitations": [
            "One historical season only; do not assume temporal transportability to current seasons.",
            "No provider-supplied xG labels; target is observed goal outcome.",
            "Penalties are represented as Free Kick events in this dataset and are excluded by using Shot events only.",
            "Do not mix this derived model with XGMind, PitchAPI, OpenPlay or StrikerAPI values.",
            "Holdout metrics are required before any later model comparison or promotion."
        ],
        "created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    }
    holdout = []
    for row, prob in zip(test, probabilities):
        holdout.append({**row, "derived_xg": float(prob), "model_id": MODEL_ID})
    return model_card, holdout

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data/wyscout")
    ap.add_argument("--out-dir", default="artifacts/wyscout-derived-xg")
    ap.add_argument("--download", action="store_true")
    args = ap.parse_args()
    data_dir, out_dir = Path(args.data_dir), Path(args.out_dir)
    if args.download:
        manifest = download_archive(data_dir)
    else:
        manifest = {p.name: {"size_bytes": p.stat().st_size, "sha256": sha256_file(p)}
                    for p in sorted(data_dir.glob("*")) if p.is_file() and p.suffix in {".zip", ".csv"}}
    match_meta = load_matches(data_dir)
    shots = extract_shots(data_dir, match_meta)
    if len(shots) < 1000:
        raise SystemExit(f"INSUFFICIENT_SHOT_EVENTS:{len(shots)}")
    leagues = {r["league"] for r in shots}
    if leagues != set(COMPETITIONS.values()):
        raise SystemExit("FIVE_LEAGUE_COVERAGE_FAILURE:" + ",".join(sorted(leagues)))
    card, holdout = train_model(shots, manifest)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "model_card.json").write_text(json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8")
    import csv, gzip
    pred_path = out_dir / "holdout_predictions.csv.gz"
    fields = list(holdout[0].keys())
    with gzip.open(pred_path, "wt", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader(); writer.writerows(holdout)
    summary = {"status":"completed","model_id":MODEL_ID,"source":"Wyscout 2017/18",
               "shot_rows":len(shots),"training_shots":card["training_shots"],
               "holdout_shots":card["metrics_overall"]["holdout_shots"],
               "leagues":sorted(leagues),"metrics":card["metrics_overall"],
               "promotion_status":card["promotion_status"]}
    print("WYSCOUNT_DERIVED_XG_SUMMARY=" + json.dumps(summary, ensure_ascii=False), flush=True)
    if card["metrics_overall"]["brier_score"] >= card["metrics_overall"]["holdout_goal_rate"]:
        print("WARNING: BRIER_NOT_BETTER_THAN_CONSTANT_RATE_BASELINE", flush=True)

if __name__ == "__main__":
    main()
