# Design: Customer Review Analysis Dashboard

## Overview

A single-page web dashboard for sellers to analyze customer reviews. The system loads a CSV dataset of Amazon product reviews, trains an NLP sentiment model on startup, and exposes a REST API consumed by a frontend built with HTML/CSS/JS and Plotly charts.

The seller authenticates with hardcoded credentials. All data is scoped to that seller. The dashboard supports filtering by time range, category, brand, and product, and displays sentiment distribution, top keywords, and sample reviews.

**Tech stack**: Python (Flask), Scikit-learn, NLTK, Pandas, Plotly (frontend JS), vanilla HTML/CSS/JS.

---

## Architecture

```mermaid
graph TD
    CSV[data/reviews.csv] --> Loader[Data Loader]
    Loader --> NLP[NLP Pipeline]
    NLP --> Model[Trained LR Model + TF-IDF]
    Model --> API[Flask REST API]
    API --> Auth[Auth Middleware]
    Auth --> Routes[API Routes]
    Routes --> Frontend[Single-Page Dashboard]
    Frontend --> Plotly[Plotly Charts]
```

**Startup sequence**:
1. Load `data/reviews.csv` into a Pandas DataFrame
2. Preprocess text and assign sentiment labels from ratings
3. Fit TF-IDF vectorizer and train Logistic Regression model
4. Start Flask server — model lives in memory for the app lifetime

**Request flow**:
1. Browser sends login credentials → Flask validates → returns session token (JWT or server-side session)
2. Authenticated requests hit filter endpoints → server queries in-memory DataFrame → runs predictions if needed → returns JSON
3. Frontend renders charts and tables from JSON responses

---

## Components and Interfaces

### 1. Data Loader (`data_loader.py`)

Responsible for reading and validating the CSV.

```python
def load_reviews(path: str) -> pd.DataFrame:
    """Load reviews CSV, validate required columns, return DataFrame."""
```

Required columns: `reviewText`, `overall`, `asin`, `reviewerID`, `unixReviewTime`, `category` (or derived), `brand` (if present).

### 2. NLP Pipeline (`nlp_pipeline.py`)

```python
class NLPPipeline:
    def __init__(self): ...
    def preprocess(self, text: str) -> str:
        """Lowercase, remove punctuation, remove NLTK stopwords."""
    def fit(self, texts: list[str], labels: list[str]) -> None:
        """Fit TF-IDF vectorizer and train Logistic Regression."""
    def predict(self, texts: list[str]) -> list[dict]:
        """Return list of {sentiment, probability} dicts."""
    def top_keywords(self, texts: list[str], n: int = 10) -> list[tuple]:
        """Return top-n TF-IDF keywords for a set of texts."""
```

Sentiment label mapping:
- `overall` 4–5 → `"positive"`
- `overall` 3   → `"neutral"`
- `overall` 1–2 → `"negative"`

### 3. Flask Application (`app.py`)

Initializes data loader and NLP pipeline on startup, registers routes.

### 4. API Routes (`routes.py`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/login` | Validate credentials, return session |
| POST | `/api/logout` | Clear session |
| GET | `/api/reviews` | Filtered reviews with sentiment |
| GET | `/api/sentiment-distribution` | Counts per sentiment for charts |
| GET | `/api/top-keywords` | Top-n keywords for filtered set |
| GET | `/api/sample-reviews` | Paginated sample reviews |
| GET | `/api/filters/options` | Available categories, brands, products |

All routes except `/api/login` require authentication.

**Filter query params** (shared across data endpoints):
- `start_date`, `end_date` (Unix timestamps or ISO dates)
- `category`
- `brand`
- `product` (ASIN)

### 5. Auth (`auth.py`)

Hardcoded seller credentials checked against environment variables or a config dict. Uses Flask `session` (server-side, secret key).

```python
SELLERS = {
    "seller1": "password123"  # loaded from config
}
```

### 6. Frontend (`static/index.html`, `static/app.js`, `static/style.css`)

Single HTML page. `app.js` handles:
- Login form → POST `/api/login`
- Filter controls → fetch data endpoints on change
- Render Plotly pie/bar chart for sentiment distribution
- Render keyword bar chart
- Render sample reviews table

---

## Data Models

### Review record (in-memory DataFrame row)

| Field | Type | Source |
|-------|------|--------|
| `review_id` | str | index / generated |
| `asin` | str | CSV `asin` |
| `reviewer_id` | str | CSV `reviewerID` |
| `text` | str | CSV `reviewText` |
| `processed_text` | str | after preprocessing |
| `rating` | float | CSV `overall` |
| `sentiment_label` | str | derived from `rating` |
| `unix_time` | int | CSV `unixReviewTime` |
| `category` | str | CSV `category` |
| `brand` | str | CSV `brand` (if present) |

### API response shapes

**`GET /api/sentiment-distribution`**
```json
{
  "positive": 120,
  "neutral": 45,
  "negative": 30
}
```

**`GET /api/top-keywords`**
```json
{
  "keywords": [
    {"word": "battery", "score": 0.42},
    {"word": "quality", "score": 0.38}
  ]
}
```

**`GET /api/sample-reviews`**
```json
{
  "reviews": [
    {
      "text": "Great product!",
      "rating": 5,
      "sentiment": "positive",
      "probability": 0.94,
      "asin": "B001234",
      "date": "2023-01-15"
    }
  ],
  "total": 195,
  "page": 1
}
```

**`GET /api/filters/options`**
```json
{
  "categories": ["Electronics", "Books"],
  "brands": ["Sony", "Samsung"],
  "products": [{"asin": "B001234", "title": "..."}]
}
```


---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Text preprocessing removes uppercase, punctuation, and stopwords

*For any* input string, after preprocessing the result should contain no uppercase characters, no punctuation characters, and no tokens that appear in the NLTK English stopwords list.

**Validates: Requirements 1.3**

### Property 2: Rating-to-sentiment mapping is correct and total

*For any* review rating value in {1, 2, 3, 4, 5}, the assigned sentiment label must be exactly `"negative"` for ratings 1–2, `"neutral"` for rating 3, and `"positive"` for ratings 4–5. No rating produces an unlabeled or unexpected value.

**Validates: Requirements 1.4, 1.5, 1.6**

### Property 3: Predictions always return a valid label and bounded probability

*For any* non-empty input text passed to `predict()`, the result must contain a `sentiment` field with value in `{"positive", "neutral", "negative"}` and a `probability` field with value in `[0.0, 1.0]`.

**Validates: Requirements 1.7**

### Property 4: Unauthorized requests are always rejected

*For any* request to a protected API endpoint that either has no session or has invalid credentials, the system must respond with HTTP 401 and must not return any data payload.

**Validates: Requirements 1.9, 1.10**

### Property 5: Filtered results satisfy all active filter criteria

*For any* combination of active filters (date range, category, brand, product ASIN), every review returned by the API must satisfy all of the active filter conditions simultaneously — no review outside the filter bounds should appear in the results.

**Validates: Requirements 1.11**

### Property 6: Sentiment distribution counts sum to filtered total

*For any* filtered review set, the sum of `positive + neutral + negative` counts returned by `/api/sentiment-distribution` must equal the total number of reviews in that filtered set.

**Validates: Requirements 1.12**

### Property 7: Top-keywords list is bounded by requested n

*For any* filtered review set and requested keyword count `n`, the list returned by `/api/top-keywords` must have length at most `n`, and every keyword in the list must be a token present in the preprocessed text of the filtered reviews.

**Validates: Requirements 1.13**

### Property 8: Sample review records contain all required fields

*For any* page of sample reviews returned by `/api/sample-reviews`, every record in the `reviews` array must contain non-null values for `text`, `rating`, `sentiment`, `probability`, `asin`, and `date`.

**Validates: Requirements 1.14**

---

## Error Handling

| Scenario | Behavior |
|----------|----------|
| `data/reviews.csv` missing or unreadable | App fails fast on startup with a clear error message — do not start the server |
| CSV missing required columns | Raise `ValueError` on load with the list of missing columns |
| Empty `reviewText` field | Skip row during preprocessing; log a warning with row index |
| Model not yet fitted when `predict()` called | Raise `RuntimeError("Model not fitted")` |
| Invalid filter param types (e.g. non-numeric date) | Return HTTP 400 with `{"error": "invalid filter: <param>"}` |
| Unauthenticated request | Return HTTP 401 `{"error": "unauthorized"}` |
| Internal server error | Return HTTP 500 `{"error": "internal server error"}` — never leak stack traces to client |
| Empty filtered result set | Return valid empty response shapes (counts of 0, empty arrays) — not an error |

---

## Testing Strategy

### Dual Testing Approach

Both unit tests and property-based tests are required. They are complementary:
- Unit tests cover specific examples, integration points, and edge cases
- Property tests verify universal correctness across randomized inputs

### Unit Tests

Focus areas:
- Data loader: valid CSV loads correctly, missing columns raise `ValueError`
- Sentiment label mapping: spot-check each rating value (1–5)
- Auth: valid credentials return 200 + session; invalid return 401
- API routes: each endpoint returns correct shape with a known fixture dataset
- Filter logic: date range, category, brand, and product filters applied individually and combined
- Edge cases: empty `reviewText`, all-whitespace text, single-review dataset

### Property-Based Tests

Library: **Hypothesis** (Python)

Each property test runs a minimum of **100 iterations**.

Each test is tagged with a comment in the format:
`# Feature: customer-review-dashboard, Property <N>: <property_text>`

| Property | Test Description |
|----------|-----------------|
| P1 | Generate random strings → preprocess → assert no uppercase, no punctuation, no stopwords |
| P2 | Generate random ratings from {1,2,3,4,5} → assert label matches mapping |
| P3 | Generate random non-empty strings → predict → assert label in valid set, probability in [0,1] |
| P4 | Generate random endpoint paths + random/missing credentials → assert 401 returned |
| P5 | Generate random filter combos + review datasets → assert all returned reviews satisfy filters |
| P6 | Generate random review sets → call distribution endpoint → assert counts sum to total |
| P7 | Generate random review sets + random n → call keywords endpoint → assert len(result) <= n |
| P8 | Generate random filter state → call sample-reviews → assert all required fields present |

### Example Tests (Unit)

- `test_load_reviews_valid_csv`: loads a 10-row fixture CSV, asserts shape and column names
- `test_login_valid_credentials`: POST `/api/login` with correct creds → 200
- `test_login_invalid_credentials`: POST `/api/login` with wrong password → 401
- `test_neutral_label`: rating 3 → `"neutral"`
- `test_empty_distribution`: empty filtered set → all counts are 0
