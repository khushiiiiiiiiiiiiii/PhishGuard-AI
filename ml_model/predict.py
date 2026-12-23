"""Load the trained model and explain its predictions.

Owner: Member 1 (Machine Learning Developer)
"""
import json

import joblib
import numpy as np

from .paths import METRICS_PATH, MODEL_PATH
from .train import feature_weights


class PhishingModel:
    def __init__(self, pipeline, name):
        self.pipeline = pipeline
        self.name = name
        self._weights = feature_weights(pipeline)
        self._names = pipeline.named_steps["tfidf"].get_feature_names_out()

    def predict(self, text, top_k=8):
        """Return the phishing probability plus the words that pushed the score.

        Each term's contribution = its TF-IDF value in this email x the model's
        weight for that term. That is a faithful explanation for linear models.
        """
        probability = float(self.pipeline.predict_proba([text])[0][1])
        X = self.pipeline.named_steps["tfidf"].transform([text]).tocsr()
        contrib = X.data * self._weights[X.indices]
        terms = self._names[X.indices]
        top_abs = float(np.max(np.abs(contrib))) if contrib.size else 0.0

        def pick(mask_positive):
            idx = [i for i in np.argsort(contrib) if (contrib[i] > 0) == mask_positive and contrib[i] != 0]
            idx = idx[::-1] if mask_positive else idx
            return [{"term": str(terms[i]), "weight": round(float(abs(contrib[i]) / top_abs), 3)} for i in idx[:top_k]]

        return {
            "probability": probability,
            "terms_phishing": pick(True),
            "terms_legitimate": pick(False),
        }


def load_model(auto_train=True):
    """Load the saved model, training it first if it does not exist yet."""
    if not MODEL_PATH.exists():
        if not auto_train:
            raise FileNotFoundError("Model not found. Run: python -m ml_model.train")
        print("Model not found - training it now (about 10-20 seconds)...")
        from .train import main as train
        train()
    try:
        bundle = joblib.load(MODEL_PATH)
        return PhishingModel(bundle["pipeline"], bundle["name"])
    except Exception as exc:  # e.g. the file was saved with a different scikit-learn version
        if not auto_train:
            raise
        print(f"Could not open the saved model ({type(exc).__name__}). Retraining it now...")
        from .train import main as train
        train()
        bundle = joblib.load(MODEL_PATH)
        return PhishingModel(bundle["pipeline"], bundle["name"])


def load_metrics():
    if METRICS_PATH.exists():
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    return None
