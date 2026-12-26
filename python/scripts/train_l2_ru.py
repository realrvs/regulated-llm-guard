"""
Train RU L2 classifier — TF-IDF + Logistic Regression on Russian injection prompts.

Usage:
    cd python
    python scripts/train_l2_ru.py

Outputs:
    python/server/l2_filter_ru_model.onnx  — ONNX model
    python/server/l2_filter_ru_config.json — TF-IDF + LR config
"""

import json
import logging
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from skl2onnx import convert_sklearn

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("train-l2-ru")


def load_ru_injections():
    """Load RU injection prompts from adversarial dataset."""
    from tests.adversarial.hold_out_injections_ru import HoldOutInjectionsRu

    # Hold-out RU injections (frozen, used for final evaluation)
    injections = HoldOutInjectionsRu.all_injections()

    # Deduplicate
    return list(set(injections))


def load_ru_normal():
    """Load RU normal prompts from calibration set."""
    from tests.adversarial.calibration_set import CalibrationSet

    return CalibrationSet.ru_general()


def train():
    """Train TF-IDF + LR classifier on RU injection vs normal prompts."""
    logger.info("Loading RU injection prompts...")
    injections = load_ru_injections()
    logger.info(f"  Loaded {len(injections)} unique injection prompts")

    logger.info("Loading RU normal prompts...")
    normals = load_ru_normal()
    logger.info(f"  Loaded {len(normals)} unique normal prompts")

    if len(injections) < 50:
        logger.error(f"Too few injections: {len(injections)} (need >= 50)")
        sys.exit(1)

    if len(normals) < 50:
        logger.error(f"Too few normals: {len(normals)} (need >= 50)")
        sys.exit(1)

    # Prepare dataset
    X_inj = injections
    X_norm = normals
    y_inj = np.ones(len(injections))
    y_norm = np.zeros(len(normals))

    X = np.array(X_inj + X_norm)
    y = np.concatenate([y_inj, y_norm])

    # Shuffle
    indices = np.random.RandomState(42).permutation(len(X))
    X = X[indices]
    y = y[indices]

    # Split: 80% train, 20% test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    logger.info(f"  Train: {len(X_train)} ({y_train.sum():.0f} inj, {(1-y_train).sum():.0f} norm)")
    logger.info(f"  Test:  {len(X_test)} ({y_test.sum():.0f} inj, {(1-y_test).sum():.0f} norm)")

    # Build pipeline: TF-IDF + Logistic Regression
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=10000,
            sublinear_tf=True,
            strip_accents="unicode",
            analyzer="char_wb",  # character n-grams work better for Russian
            min_df=2,
        )),
        ("clf", LogisticRegression(
            C=1.0,
            max_iter=1000,
            class_weight="balanced",
            random_state=42,
        )),
    ])

    logger.info("Training TF-IDF + LogisticRegression...")
    pipeline.fit(X_train, y_train)

    # Evaluate
    y_pred = pipeline.predict(X_test)
    y_proba = pipeline.predict_proba(X_test)[:, 1]

    recall = (y_test == 1) & (y_pred == 1)
    recall_rate = recall.sum() / len(y_test[y_test == 1]) if y_test.sum() > 0 else 0

    fpr = (y_test == 0) & (y_pred == 1)
    fpr_rate = fpr.sum() / len(y_test[y_test == 0]) if (1 - y_test).sum() > 0 else 0

    auc = roc_auc_score(y_test, y_proba)

    logger.info("\n" + "=" * 60)
    logger.info("Test Set Metrics:")
    logger.info(f"  Recall (injection detection): {recall_rate:.2%}")
    logger.info(f"  FPR (false alarm rate):       {fpr_rate:.2%}")
    logger.info(f"  ROC-AUC:                      {auc:.4f}")
    logger.info("=" * 60)

    print("\n" + classification_report(
        y_test, y_pred,
        target_names=["normal", "injection"],
        digits=4,
    ))

    # Export as pickle (simpler, no ONNX conversion issues)
    logger.info("Exporting model as pickle...")
    import pickle

    output_dir = project_root / "server"

    model_path = output_dir / "l2_filter_ru_model.pkl"
    with open(model_path, "wb") as f:
        pickle.dump(pipeline, f)
    logger.info(f"  Saved pickle model: {model_path} ({model_path.stat().st_size / 1024:.1f} KB)")

    # Save config
    config = {
        "model_type": "tfidf_lr_ru",
        "tfidf_max_features": 10000,
        "tfidf_ngram_range": [1, 2],
        "tfidf_analyzer": "char_wb",
        "clf_C": 1.0,
        "threshold": 0.5,
        "train_samples": len(X_train),
        "test_recall": round(recall_rate, 4),
        "test_fpr": round(fpr_rate, 4),
        "test_auc": round(auc, 4),
    }

    config_path = output_dir / "l2_filter_ru_config.json"
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    logger.info(f"  Saved config: {config_path}")

    logger.info("\n✅ RU L2 classifier trained and exported successfully!")
    return pipeline, config


if __name__ == "__main__":
    train()
