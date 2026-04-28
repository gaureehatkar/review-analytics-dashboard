# Requirements Document

## Introduction

A full-stack web application that allows simulated sellers to log in and view an analysis dashboard for their product reviews. The system loads seller-specific reviews from a CSV dataset, applies user-defined filters, runs an NLP pipeline (text preprocessing, TF-IDF vectorization, Logistic Regression classification), and presents sentiment analysis results through interactive Plotly charts and summary statistics.

## Glossary

- **Dashboard**: The web-based UI that displays sentiment analysis results to a logged-in seller.
- **Seller**: A simulated user identity with a hardcoded `seller_id` used to filter reviews.
- **Review**: A single row in the CSV dataset containing review text, star rating, product metadata, and seller association.
- **NLP_Pipeline**: The sequence of text preprocessing, TF-IDF vectorization, and Logistic Regression classification applied to reviews.
- **Sentiment_Label**: A classification of a review as Positive (4–5 stars), Neutral (3 stars), or Negative (1–2 stars) derived from the star rating.
- **TF_IDF_Vectorizer**: A Scikit-learn component that converts preprocessed review text into numerical feature vectors.
- **Classifier**: A Logistic Regression model trained on labeled reviews to predict sentiment.
- **Filter**: A user-selected constraint (time range, category, brand, or product) applied to the review dataset before analysis.
- **Keyword**: A significant word extracted from reviews, ranked by TF-IDF weight within a sentiment class.
- **CSV_Loader**: The backend component responsible for reading and parsing `data/reviews.csv` into a Pandas DataFrame.

---

## Requirements

### Requirement 1: Seller Authentication

**User Story:** As a seller, I want to log in with my credentials, so that I can access only my own review data.

#### Acceptance Criteria

1. THE Dashboard SHALL present a login form with a username and password field on the initial page load.
2. WHEN a seller submits valid hardcoded credentials, THE Dashboard SHALL create a session identifying the seller by `seller_id` and redirect to the analysis view.
3. IF a seller submits invalid credentials, THEN THE Dashboard SHALL display an error message and remain on the login page.
4. WHILE a seller session is active, THE Dashboard SHALL restrict all data queries to reviews associated with that seller's `seller_id`.
5. WHEN a seller logs out, THE Dashboard SHALL invalidate the session and redirect to the login page.

---

### Requirement 2: CSV Data Loading

**User Story:** As a developer, I want the system to load review data from a CSV file, so that seller-specific reviews are available for analysis.

#### Acceptance Criteria

1. WHEN the application starts, THE CSV_Loader SHALL read `data/reviews.csv` into a Pandas DataFrame.
2. THE CSV_Loader SHALL assign a Sentiment_Label to each review row: Positive for ratings 4–5, Neutral for rating 3, and Negative for ratings 1–2.
3. IF `data/reviews.csv` is missing or unreadable, THEN THE CSV_Loader SHALL log a descriptive error and return an empty DataFrame to the caller.
4. WHEN a seller session is active, THE CSV_Loader SHALL return only rows where the `seller_id` column matches the authenticated seller's `seller_id`.

---

### Requirement 3: Review Filtering

**User Story:** As a seller, I want to filter my reviews by time range, category, brand, and product, so that I can focus analysis on a specific subset of data.

#### Acceptance Criteria

1. THE Dashboard SHALL provide filter controls for: date range (start date, end date), product category, brand, and product name.
2. WHEN a seller applies one or more filters, THE Dashboard SHALL send the selected filter values to the backend and re-run the NLP_Pipeline on the filtered subset.
3. WHILE no filters are applied, THE Dashboard SHALL run the NLP_Pipeline on all reviews belonging to the authenticated seller.
4. IF a filter combination produces zero matching reviews, THEN THE Dashboard SHALL display a message indicating no reviews match the selected filters.
5. THE Dashboard SHALL populate filter dropdown options dynamically from the distinct values present in the authenticated seller's dataset.

---

### Requirement 4: NLP Pipeline Execution

**User Story:** As a seller, I want the system to automatically classify my reviews, so that I can see accurate sentiment analysis without manual effort.

#### Acceptance Criteria

1. WHEN the application starts, THE NLP_Pipeline SHALL train the Classifier on the full labeled dataset loaded from `data/reviews.csv`.
2. THE NLP_Pipeline SHALL preprocess each review text by converting to lowercase, removing punctuation, removing English stop words using NLTK, and applying stemming.
3. THE TF_IDF_Vectorizer SHALL transform preprocessed review text into feature vectors using a maximum of 5000 features.
4. THE Classifier SHALL be a Logistic Regression model trained on TF-IDF feature vectors with Sentiment_Label as the target.
5. WHEN a filtered review subset is submitted for analysis, THE NLP_Pipeline SHALL apply the trained TF_IDF_Vectorizer and Classifier to produce a Sentiment_Label prediction for each review.
6. IF the filtered dataset contains fewer than 10 reviews, THEN THE NLP_Pipeline SHALL still execute and return results without error.

---

### Requirement 5: Sentiment Distribution Output

**User Story:** As a seller, I want to see the distribution of positive, neutral, and negative reviews, so that I can understand the overall sentiment of my customers.

#### Acceptance Criteria

1. WHEN analysis completes, THE Dashboard SHALL display the count and percentage of Positive, Neutral, and Negative reviews in the filtered dataset.
2. THE Dashboard SHALL render a Plotly pie chart or bar chart showing the sentiment distribution.
3. THE Dashboard SHALL display the total review count for the current filter selection.

---

### Requirement 6: Keyword Extraction Output

**User Story:** As a seller, I want to see the top keywords from positive and negative reviews, so that I can identify what customers praise or complain about.

#### Acceptance Criteria

1. WHEN analysis completes, THE Dashboard SHALL display the top 10 keywords from Negative reviews ranked by mean TF-IDF weight within that sentiment class.
2. WHEN analysis completes, THE Dashboard SHALL display the top 10 keywords from Positive reviews ranked by mean TF-IDF weight within that sentiment class.
3. THE Dashboard SHALL render the top keywords as a Plotly horizontal bar chart for each sentiment class.
4. IF a sentiment class contains zero reviews in the filtered dataset, THEN THE Dashboard SHALL display a message indicating no keywords are available for that class.

---

### Requirement 7: Sample Reviews Output

**User Story:** As a seller, I want to see a sample of actual reviews, so that I can read customer feedback directly.

#### Acceptance Criteria

1. WHEN analysis completes, THE Dashboard SHALL display up to 10 sample reviews from the filtered dataset.
2. THE Dashboard SHALL show the review text, star rating, product name, and predicted Sentiment_Label for each sample review.
3. THE Dashboard SHALL present sample reviews in a readable tabular or card layout.

---

### Requirement 8: Frontend Presentation

**User Story:** As a seller, I want a clean and functional dashboard UI, so that I can navigate and interpret results easily.

#### Acceptance Criteria

1. THE Dashboard SHALL be implemented as a single-page or multi-section HTML/CSS/JS frontend served by the backend.
2. THE Dashboard SHALL render all Plotly charts inline within the page without requiring a separate page load.
3. WHEN the backend is processing an analysis request, THE Dashboard SHALL display a loading indicator to the user.
4. THE Dashboard SHALL be functional on modern desktop browsers (Chrome, Firefox, Edge).
