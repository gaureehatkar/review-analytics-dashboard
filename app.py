import sys
import logging

from flask import Flask, send_from_directory
from data_loader import load_reviews
from nlp_pipeline import NLPPipeline, rating_to_sentiment
from routes import register_routes

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.secret_key = "change-me-in-production"


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


# Startup: load data and train model
try:
    df = load_reviews("data/reviews.csv")
except Exception as e:
    logger.error("Failed to load reviews: %s", e)
    sys.exit(1)

# Derive sentiment labels from ratings
df["sentiment_label"] = df["overall"].apply(rating_to_sentiment)

# Preprocess review text
pipeline = NLPPipeline()
df["processed_text"] = df["reviewText"].apply(pipeline.preprocess)

# seller_id is already in the CSV per seller

# Fit the NLP model on the full dataset
pipeline.fit(df["reviewText"].tolist(), df["sentiment_label"].tolist())

logger.info("NLP pipeline fitted on %d reviews", len(df))

# Register Flask routes
register_routes(app, df, pipeline)

if __name__ == "__main__":
    app.run(debug=True)
