import logging
import string
import nltk

# Download required NLTK data on import
nltk.download("stopwords", quiet=True)

from nltk.corpus import stopwords
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

logger = logging.getLogger(__name__)

_STOPWORDS = set(stopwords.words("english"))
_PUNCT_TABLE = str.maketrans("", "", string.punctuation)


def rating_to_sentiment(rating: float) -> str:
    """Map a numeric rating to a sentiment label."""
    if rating >= 4:
        return "positive"
    elif rating == 3:
        return "neutral"
    else:
        return "negative"


class NLPPipeline:
    def __init__(self):
        self._vectorizer = TfidfVectorizer(max_features=5000)
        self._model = LogisticRegression(max_iter=1000)
        self._fitted = False

    def preprocess(self, text: str) -> str:
        """Lowercase, remove punctuation, remove NLTK English stopwords."""
        if not text or not text.strip():
            logger.warning("Empty or whitespace-only text passed to preprocess()")
            return ""
        text = text.lower()
        text = text.translate(_PUNCT_TABLE)
        tokens = [t for t in text.split() if t not in _STOPWORDS]
        return " ".join(tokens)

    def fit(self, texts: list, labels: list) -> None:
        """Fit TF-IDF vectorizer and train Logistic Regression."""
        processed = [self.preprocess(t) for t in texts]
        X = self._vectorizer.fit_transform(processed)
        self._model.fit(X, labels)
        self._fitted = True

    def predict(self, texts: list) -> list:
        """Return list of {sentiment, probability} dicts."""
        if not self._fitted:
            raise RuntimeError("Model not fitted")
        processed = [self.preprocess(t) for t in texts]
        X = self._vectorizer.transform(processed)
        labels = self._model.predict(X)
        probs = self._model.predict_proba(X).max(axis=1)
        return [{"sentiment": lbl, "probability": float(p)} for lbl, p in zip(labels, probs)]

    def top_keywords(self, texts: list, n: int = 10) -> list:
        """Return top-n keywords by mention count from a set of texts."""
        if not texts:
            return []
        processed = [self.preprocess(t) for t in texts if t and t.strip()]
        if not processed:
            return []
        # Count word frequency across all texts
        from collections import Counter
        word_counts = Counter()
        for text in processed:
            for word in text.split():
                if len(word) > 2:  # skip very short words
                    word_counts[word] += 1
        top = word_counts.most_common(n)
        return [{"word": word, "count": count} for word, count in top]
