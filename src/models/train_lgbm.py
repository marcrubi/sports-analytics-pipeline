# ── src/models/evaluate_gbm.py ─────────────────────────────────────────────

from __future__ import annotations
import lightgbm as lgb
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (
    roc_auc_score, accuracy_score, f1_score,
    precision_recall_curve
)
from src.config import ROLLING_DATA_CSV, PREDICTIONS_DIR

# ── CONFIG ───────────────────────────────────────────────────────
VAL_GAP           = 3          # rondas para calibrar
MIN_TRAIN_ROUNDS  = 8
USE_RATIO_FEATS   = True      # activa si quieres incluir ratio_
BASE_LGB_PARAMS = dict(
    n_estimators       = 1200,
    learning_rate      = 0.03,
    num_leaves         = 63,
    subsample          = 0.8,
    colsample_bytree   = 0.8,
    objective          = "binary",
    random_state       = 42,
    class_weight       = "balanced",
    n_jobs             = -1,
)
BIG_TEAMS = {"Real Madrid", "Barcelona", "Atlético Madrid", "Athletic Club"}
# ─────────────────────────────────────────────────────────────────


def _build_feature_set(df: pd.DataFrame) -> list[str]:
    """Devuelve las columnas de input al modelo, filtrando ratio_ si se pide."""
    tags   = ["_rolling_", "trend_", "diff_", "_pts_cum", "_rank", "elo",
              "home_dummy", "away_dummy", "home_big", "away_big"]
    if USE_RATIO_FEATS:
        tags.append("ratio_")
    return [c for c in df.columns if any(tag in c for tag in tags)]


def _best_threshold(y_true: pd.Series, probs: pd.Series) -> float:
    """Calcula el umbral que maximiza F1 en la curva P-R."""
    prec, rec, thr = precision_recall_curve(y_true, probs)
    f1 = 2 * prec * rec / (prec + rec + 1e-12)
    return thr[f1.argmax()] if len(thr) else 0.5


def main() -> None:
    df = pd.read_csv(ROLLING_DATA_CSV)

    # ── flags extra: localía y “big-team” ────────────────────────
    df["home_dummy"] = 1
    df["away_dummy"] = 0
    df["home_big"]   = df["home"].isin(BIG_TEAMS).astype(int)
    df["away_big"]   = df["away"].isin(BIG_TEAMS).astype(int)

    feat_cols = _build_feature_set(df)
    metrics_rows: list[dict] = []

    for r in range(df["round"].min() + MIN_TRAIN_ROUNDS + VAL_GAP,
                   df["round"].max() + 1):

        train = df[df["round"] <  r - VAL_GAP]
        val   = df[(df["round"] >= r - VAL_GAP) & (df["round"] < r)]
        test  = df[df["round"] == r]
        if val.empty or test.empty:
            continue

        X_tr, y_tr = train[feat_cols], train["over_9.5"]
        X_val, y_val = val[feat_cols],   val["over_9.5"]
        X_te,  y_te  = test[feat_cols],  test["over_9.5"]

        # ── 1) peso de clases dinámico ───────────────────────────
        pos = y_tr.sum(); neg = len(y_tr) - pos
        scale_pos_weight = (neg / pos) if pos else 1.0

        lgb_params = BASE_LGB_PARAMS | {"scale_pos_weight": scale_pos_weight}

        # ── 2) LightGBM + early-stopping ─────────────────────────
        gbm = lgb.LGBMClassifier(**lgb_params)
        gbm.fit(
            X_tr, y_tr,
            eval_set=[(X_val, y_val)],
            eval_metric="auc",
            callbacks=[lgb.early_stopping(100, verbose=False)]
        )

        # ── 3) calibración sigmoid en la ventana de validación ──
        cal = CalibratedClassifierCV(gbm, method="sigmoid", cv="prefit")
        cal.fit(X_val, y_val)

        val_prob = cal.predict_proba(X_val)[:, 1]
        te_prob  = cal.predict_proba(X_te)[:, 1]

        # ── 4) umbral óptimo usando la curva P-R en VALIDACIÓN ───
        thr = _best_threshold(y_val, val_prob)

        row = dict(
            round     = r,
            auc_val   = roc_auc_score(y_val, val_prob),
            auc_test  = roc_auc_score(y_te,  te_prob),
            acc_test  = accuracy_score(y_te, te_prob > thr),
            f1_test   = f1_score(y_te,      te_prob > thr),
            n_test    = len(test),
            threshold = round(thr, 3)
        )
        metrics_rows.append(row)

        # ── guardar predicciones de la ronda ────────────────────
        pred_path = PREDICTIONS_DIR / f"pred_round_{r}.csv"
        out = test[["round", "date", "home", "away"]].copy()
        out["prob_over_9.5"] = te_prob
        out["pred_over_9.5"] = (te_prob > thr).astype(int)
        out.to_csv(pred_path, index=False)

        print(f"▶ R{r:2d} | AUC val {row['auc_val']:.3f} | "
              f"AUC test {row['auc_test']:.3f} | Acc {row['acc_test']:.2f} "
              f"| thr {thr:.2f}")

    # ── resumen global ───────────────────────────────────────────
    res = pd.DataFrame(metrics_rows)
    print("\n────────  RESUMEN  ────────")
    print(res[["auc_val", "auc_test", "acc_test", "f1_test"]]
          .describe().loc[["mean", "std"]])

    PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)
    res.to_csv(PREDICTIONS_DIR / "evaluation_gbm.csv", index=False)
    print("\n✅  Métricas por ronda guardadas en evaluation_gbm.csv")


if __name__ == "__main__":
    main()
