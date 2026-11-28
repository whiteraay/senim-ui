import argparse
import json
import os
import pickle

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

PAYMENT_FLAGS = [
    "early_booking",
    "direct_installment",
    "preliminary_contract",
    "share_scheme",
]


def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def train_models(train_rows):
    texts = [r.get("text", "") for r in train_rows]
    models = {}
    for flag in PAYMENT_FLAGS:
        y = [1 if flag in set(r.get("flags", [])) else 0 for r in train_rows]
        if len(set(y)) < 2:
            models[flag] = None
            continue
        clf = Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        analyzer="char_wb",
                        ngram_range=(3, 5),
                        min_df=1,
                        sublinear_tf=True,
                    ),
                ),
                ("lr", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
            ]
        )
        clf.fit(texts, y)
        models[flag] = clf
    return models


def predict_payment_flags(text, model_path="models/payment_classifier.pkl", threshold=0.5):
    if not os.path.exists(model_path):
        # Fallback to explicit rule keywords if model file is missing
        t = (text or "").lower()
        out = []
        if any(k in t for k in ["бронь", "брондау", "задаток", "резерв", "алдын ала төлем"]):
            out.append("early_booking")
        if any(k in t for k in ["рассрочка от застройщика", "напрямую застройщику", "тікелей бөліп төлеу"]):
            out.append("direct_installment")
        if any(k in t for k in ["предварительный договор", "алдын ала келісімшарт", "алдын ала сатып алу-сату"]):
            out.append("preliminary_contract")
        if any(k in t for k in ["жск", "паевой", "инвестиционный договор", "инвестициялық шарт", "кооператив"]):
            out.append("share_scheme")
        return out

    with open(model_path, "rb") as fh:
        models = pickle.load(fh)

    active = []
    for flag in PAYMENT_FLAGS:
        clf = models.get(flag)
        if clf is None:
            continue
        prob = float(clf.predict_proba([text or ""])[0][1])
        if prob >= threshold:
            active.append(flag)
    return active


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", default="data/listings_train.jsonl")
    parser.add_argument("--out", default="models/payment_classifier.pkl")
    args = parser.parse_args()

    train_rows = load_jsonl(args.train)
    models = train_models(train_rows)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "wb") as fh:
        pickle.dump(models, fh)
    print(f"Saved payment classifier to {args.out} ({len(train_rows)} train rows)")


if __name__ == "__main__":
    main()