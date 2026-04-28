# Implementation Plan: Customer Review Analysis Dashboard

## Overview

Incremental build starting from data loading and NLP pipeline, then Flask API, then frontend. Each step integrates with the previous so nothing is left orphaned.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create directory layout: `app.py`, `data_loader.py`, `nlp_pipeline.py`, `auth.py`, `routes.py`, `static/index.html`, `static/app.js`, `static/style.css`, `tests/`
  - Create `requirements.txt` with: flask, pandas, scikit-learn, nltk, hypothesis
  - Download required NLTK data (stopwords) in a setup block inside `nlp_pipeline.py`
  - _Requirements: 1.1, 1.2_

- [ ] 2. Implement data loader
  - [x] 2.1 Implement `load_reviews(path)` in `data_loader.py`
    - Read CSV with Pandas, validate required columns (`reviewText`, `overall`, `asin`, `reviewerID`, `unixReviewTime`)
    - Raise `ValueError` listing missing columns if any are absent
    - Fail fast with a clear message if file is not found
    - _Requirements: 1.1_

  - [ ]* 2.2 Write unit tests for data loader
    - `test_load_reviews_valid_csv`: fixture 10-row CSV loads with correct shape and columns
    - `test_load_reviews_missing_columns`: assert `ValueError` raised with missing column names
    - `test_load_reviews_file_not_found`: assert error on missing file
    - _Requirements: 1.1_

- [ ] 3. Implement NLP pipeline
  - [x] 3.1 Implement `NLPPipeline` class in `nlp_pipeline.py`
    - `preprocess(text)`: lowercase, strip punctuation, remove NLTK English stopwords, skip empty/whitespace rows with a warning
    - `fit(texts, labels)`: fit TF-IDF vectorizer then train Logistic Regression
    - `predict(texts)`: return list of `{sentiment, probability}` dicts; raise `RuntimeError("Model not fitted")` if called before `fit()`
    - `top_keywords(texts, n)`: return top-n TF-IDF scored tokens from the given texts
    - Sentiment label mapping: 1–2 → `"negative"`, 3 → `"neutral"`, 4–5 → `"positive"`
    - _Requirements: 1.3, 1.4, 1.5, 1.6, 1.7_

  - [ ]* 3.2 Write property test for text preprocessing (Property 1)
    - `# Feature: customer-review-dashboard, Property 1: Text preprocessing removes uppercase, punctuation, and stopwords`
    - Generate random strings with Hypothesis → preprocess → assert no uppercase chars, no punctuation, no NLTK stopword tokens
    - _Requirements: 1.3_

  - [ ]* 3.3 Write property test for rating-to-sentiment mapping (Property 2)
    - `# Feature: customer-review-dashboard, Property 2: Rating-to-sentiment mapping is correct and total`
    - Generate ratings from `st.sampled_from([1,2,3,4,5])` → assert label matches expected mapping exactly
    - _Requirements: 1.4, 1.5, 1.6_

  - [ ]* 3.4 Write property test for predict output validity (Property 3)
    - `# Feature: customer-review-dashboard, Property 3: Predictions always return a valid label and bounded probability`
    - Generate random non-empty strings → call `predict()` on fitted pipeline → assert `sentiment` in valid set and `probability` in `[0.0, 1.0]`
    - _Requirements: 1.7_

  - [ ]* 3.5 Write unit tests for NLP pipeline
    - `test_neutral_label`: rating 3 → `"neutral"`
    - `test_empty_text_skipped`: empty `reviewText` rows are skipped without crashing
    - `test_predict_before_fit`: assert `RuntimeError` raised
    - _Requirements: 1.3, 1.4, 1.5, 1.6, 1.7_

- [ ] 4. Checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 5. Implement auth and Flask app startup
  - [x] 5.1 Implement `auth.py`
    - Hardcoded `SELLERS` dict (e.g. `{"seller1": "password123"}`)
    - `check_credentials(username, password) -> bool`
    - `login_required` decorator that returns HTTP 401 `{"error": "unauthorized"}` if session is not set
    - _Requirements: 1.9, 1.10_

  - [x] 5.2 Implement `app.py` startup sequence
    - Call `load_reviews("data/reviews.csv")` — fail fast if it errors
    - Derive `sentiment_label` column from `overall` rating using the mapping
    - Preprocess `reviewText` into `processed_text` column
    - Fit `NLPPipeline` on the full dataset
    - Register Flask routes and start server
    - _Requirements: 1.1, 1.2, 1.3_

  - [ ]* 5.3 Write unit tests for auth
    - `test_login_valid_credentials`: POST `/api/login` with correct creds → 200 + session set
    - `test_login_invalid_credentials`: POST `/api/login` with wrong password → 401
    - `test_protected_route_no_session`: GET any protected endpoint without session → 401
    - _Requirements: 1.9, 1.10_

  - [ ]* 5.4 Write property test for unauthorized access (Property 4)
    - `# Feature: customer-review-dashboard, Property 4: Unauthorized requests are always rejected`
    - Generate random protected endpoint paths and random/missing credentials → assert HTTP 401 and no data payload returned
    - _Requirements: 1.9, 1.10_

- [ ] 6. Implement API routes
  - [x] 6.1 Implement `GET /api/filters/options` (maps to `/get_filters`)
    - Return distinct `categories`, `brands`, and `products` (asin + title if available) scoped to the logged-in seller
    - _Requirements: 1.11_

  - [x] 6.2 Implement shared filter logic helper
    - `apply_filters(df, seller_id, category, brand, product, start_date, end_date) -> pd.DataFrame`
    - Apply all active filters to the DataFrame before any analysis; return HTTP 400 with `{"error": "invalid filter: <param>"}` on bad param types
    - _Requirements: 1.11_

  - [x] 6.3 Implement `GET /api/sentiment-distribution` (maps to `/get_summary`)
    - Apply filters, count `positive / neutral / negative` from `sentiment_label` column, return counts dict
    - Return `{"positive": 0, "neutral": 0, "negative": 0}` for empty filtered sets
    - _Requirements: 1.12_

  - [x] 6.4 Implement `GET /api/top-keywords` (maps to `/get_keywords`)
    - Apply filters, call `pipeline.top_keywords(filtered_texts, n)`, return `{"keywords": [{word, score}]}`
    - Separate calls for positive and negative subsets to return top positive and negative words
    - _Requirements: 1.13_

  - [x] 6.5 Implement `GET /api/sample-reviews` (maps to `/get_reviews`)
    - Apply filters, paginate results, run `predict()` on each review text, return full record with `text`, `rating`, `sentiment`, `probability`, `asin`, `date`
    - _Requirements: 1.14_

  - [ ]* 6.6 Write property test for filter correctness (Property 5)
    - `# Feature: customer-review-dashboard, Property 5: Filtered results satisfy all active filter criteria`
    - Generate random filter combos and in-memory DataFrames → call `apply_filters()` → assert every returned row satisfies all active conditions
    - _Requirements: 1.11_

  - [ ]* 6.7 Write property test for sentiment distribution totals (Property 6)
    - `# Feature: customer-review-dashboard, Property 6: Sentiment distribution counts sum to filtered total`
    - Generate random review sets → call distribution endpoint → assert `positive + neutral + negative == len(filtered_df)`
    - _Requirements: 1.12_

  - [ ]* 6.8 Write property test for top-keywords bound (Property 7)
    - `# Feature: customer-review-dashboard, Property 7: Top-keywords list is bounded by requested n`
    - Generate random review sets and random `n` → call keywords endpoint → assert `len(result) <= n` and all tokens exist in preprocessed texts
    - _Requirements: 1.13_

  - [ ]* 6.9 Write property test for sample review fields (Property 8)
    - `# Feature: customer-review-dashboard, Property 8: Sample review records contain all required fields`
    - Generate random filter state → call sample-reviews → assert every record has non-null `text`, `rating`, `sentiment`, `probability`, `asin`, `date`
    - _Requirements: 1.14_

  - [ ]* 6.10 Write unit tests for API routes
    - `test_filters_options_returns_shape`: assert response has `categories`, `brands`, `products` keys
    - `test_empty_distribution`: empty filtered set → all counts are 0
    - `test_sample_reviews_pagination`: page 2 returns different records than page 1
    - `test_invalid_filter_param`: non-numeric date → HTTP 400
    - _Requirements: 1.11, 1.12, 1.13, 1.14_

- [ ] 7. Checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 8. Implement frontend
  - [-] 8.1 Build `static/index.html` and `static/style.css`
    - Login form (username + password fields, submit button)
    - Dashboard layout: filter bar (date range, category, brand, product dropdowns), sentiment chart area, keywords chart area, reviews table
    - Hide dashboard until login succeeds; show login form on logout
    - _Requirements: 1.9, 1.11, 1.12, 1.13, 1.14_

  - [-] 8.2 Implement `static/app.js` — login and filter wiring
    - POST `/api/login` on form submit; store session state in memory (no localStorage needed)
    - On login success, call `/api/filters/options` to populate dropdowns
    - On any filter change, re-fetch all three data endpoints and re-render charts
    - POST `/api/logout` on logout button click
    - _Requirements: 1.9, 1.10, 1.11_

  - [-] 8.3 Implement Plotly charts in `app.js`
    - Sentiment distribution: Plotly pie or bar chart from `/api/sentiment-distribution` response
    - Top keywords: two Plotly horizontal bar charts (positive keywords, negative keywords) from `/api/top-keywords`
    - _Requirements: 1.12, 1.13_

  - [ ] 8.4 Implement sample reviews table in `app.js`
    - Render paginated table from `/api/sample-reviews` with columns: text, rating, sentiment, probability, asin, date
    - Add next/previous page controls that re-fetch with updated `page` param
    - _Requirements: 1.14_

- [ ] 9. Final checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP
- All data endpoints apply filters before any analysis — never analyze the full dataset when filters are active
- The NLP model is trained once at startup and reused for all requests; no model persistence to disk
- Property tests use Hypothesis with a minimum of 100 iterations each
- Each property test includes the comment tag `# Feature: customer-review-dashboard, Property N: ...`
