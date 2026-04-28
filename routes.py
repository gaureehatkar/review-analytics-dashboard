from datetime import datetime, timezone

from flask import request, session, jsonify
from auth import check_credentials, login_required, get_seller_id


def apply_filters(df, seller_id=None, category=None, brand=None, product=None,
                  start_date=None, end_date=None):
    """Apply query filters to the DataFrame and return the filtered copy."""
    filtered = df

    if seller_id is not None:
        if "seller_id" in filtered.columns:
            filtered = filtered[filtered["seller_id"] == seller_id]

    if category is not None:
        if not isinstance(category, str):
            raise ValueError("invalid filter: category")
        if "category" in filtered.columns:
            filtered = filtered[filtered["category"] == category]

    if brand is not None:
        if not isinstance(brand, str):
            raise ValueError("invalid filter: brand")
        if "brand" in filtered.columns:
            filtered = filtered[filtered["brand"] == brand]

    if product is not None:
        if not isinstance(product, str):
            raise ValueError("invalid filter: product")
        filtered = filtered[filtered["asin"] == product]

    if start_date is not None:
        try:
            ts = datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc).timestamp()
            filtered = filtered[filtered["unixReviewTime"] >= ts]
        except (ValueError, TypeError):
            raise ValueError("invalid filter: start_date")

    if end_date is not None:
        try:
            ts = datetime.fromisoformat(end_date).replace(tzinfo=timezone.utc).timestamp()
            filtered = filtered[filtered["unixReviewTime"] <= ts]
        except (ValueError, TypeError):
            raise ValueError("invalid filter: end_date")

    return filtered


def register_routes(app, df, pipeline):

    @app.route("/api/login", methods=["POST"])
    def login():
        data = request.get_json(force=True)
        username = data.get("username", "")
        password = data.get("password", "")
        if check_credentials(username, password):
            session["user"] = username
            return jsonify({"status": "ok"}), 200
        return jsonify({"error": "unauthorized"}), 401

    @app.route("/api/logout", methods=["POST"])
    def logout():
        session.clear()
        return jsonify({"status": "ok"}), 200

    @app.route("/api/filters/options", methods=["GET"])
    @login_required
    def get_filter_options():
        username = session["user"]
        seller_id = get_seller_id(username)

        # Get current filter selections for cascading
        selected_category = request.args.get("category")
        selected_brand = request.args.get("brand")

        try:
            scoped = apply_filters(df, seller_id=seller_id)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

        # Categories — always show all for this seller
        categories = (
            sorted(scoped["category"].dropna().unique().tolist())
            if "category" in scoped.columns else []
        )

        # Brands — filter by selected category if provided
        brand_df = scoped
        if selected_category and "category" in scoped.columns:
            brand_df = scoped[scoped["category"] == selected_category]
        brands = (
            sorted(brand_df["brand"].dropna().unique().tolist())
            if "brand" in brand_df.columns else []
        )

        # Products — filter by selected category AND brand if provided
        prod_df = scoped
        if selected_category and "category" in scoped.columns:
            prod_df = prod_df[prod_df["category"] == selected_category]
        if selected_brand and "brand" in scoped.columns:
            prod_df = prod_df[prod_df["brand"] == selected_brand]

        if "product_name" in prod_df.columns:
            prod_map = (
                prod_df.dropna(subset=["asin", "product_name"])
                .drop_duplicates("asin")
                .set_index("asin")["product_name"]
                .to_dict()
            )
            products = [{"asin": a, "name": prod_map.get(a, a)} for a in sorted(prod_map.keys())]
        else:
            products = [{"asin": a, "name": a} for a in sorted(prod_df["asin"].dropna().unique().tolist())]

        return jsonify({"categories": categories, "brands": brands, "products": products}), 200

    @app.route("/api/sentiment-distribution", methods=["GET"])
    @login_required
    def get_sentiment_distribution():
        username = session["user"]
        seller_id = get_seller_id(username)

        category = request.args.get("category")
        brand = request.args.get("brand")
        product = request.args.get("product")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")

        try:
            filtered = apply_filters(df, seller_id=seller_id, category=category,
                                     brand=brand, product=product,
                                     start_date=start_date, end_date=end_date)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

        counts = filtered["sentiment_label"].value_counts().to_dict()
        result = {
            "positive": int(counts.get("positive", 0)),
            "neutral": int(counts.get("neutral", 0)),
            "negative": int(counts.get("negative", 0)),
            "total": len(filtered),
        }
        return jsonify(result), 200

    @app.route("/api/top-keywords", methods=["GET"])
    @login_required
    def get_top_keywords():
        username = session["user"]
        seller_id = get_seller_id(username)

        category = request.args.get("category")
        brand = request.args.get("brand")
        product = request.args.get("product")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")

        try:
            filtered = apply_filters(df, seller_id=seller_id, category=category,
                                     brand=brand, product=product,
                                     start_date=start_date, end_date=end_date)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

        aspects = ["product_quality", "packaging", "delivery", "overall"]
        aspect_labels = {
            "product_quality": "Product Quality",
            "packaging": "Packaging",
            "delivery": "Delivery",
            "overall": "Overall"
        }

        positive_aspects = {}
        negative_aspects = {}

        for asp in aspects:
            label = aspect_labels[asp]
            if "aspect" in filtered.columns:
                pos_count = len(filtered[(filtered["sentiment_label"] == "positive") & (filtered["aspect"] == asp)])
                neg_count = len(filtered[(filtered["sentiment_label"] == "negative") & (filtered["aspect"] == asp)])
            else:
                pos_count = 0
                neg_count = 0
            positive_aspects[label] = pos_count
            negative_aspects[label] = neg_count

        return jsonify({"positive": positive_aspects, "negative": negative_aspects}), 200

    @app.route("/api/sample-reviews", methods=["GET"])
    @login_required
    def get_sample_reviews():
        username = session["user"]
        seller_id = get_seller_id(username)

        category = request.args.get("category")
        brand = request.args.get("brand")
        product = request.args.get("product")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        try:
            page = int(request.args.get("page", 1))
            per_page = int(request.args.get("per_page", 10))
        except (ValueError, TypeError):
            return jsonify({"error": "invalid filter: page"}), 400

        try:
            filtered = apply_filters(df, seller_id=seller_id, category=category,
                                     brand=brand, product=product,
                                     start_date=start_date, end_date=end_date)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

        total = len(filtered)
        start = (page - 1) * per_page
        page_df = filtered.iloc[start: start + per_page]

        texts = page_df["reviewText"].fillna("").tolist()
        predictions = pipeline.predict(texts) if texts else []

        reviews = []
        for i, (_, row) in enumerate(page_df.iterrows()):
            pred = predictions[i] if i < len(predictions) else {"sentiment": "neutral", "probability": 0.0}
            unix_ts = row.get("unixReviewTime", 0)
            try:
                date_str = datetime.fromtimestamp(float(unix_ts), tz=timezone.utc).strftime("%Y-%m-%d")
            except (ValueError, TypeError, OSError):
                date_str = ""
            reviews.append({
                "text": row.get("reviewText", ""),
                "rating": float(row.get("overall", 0)),
                "sentiment": pred["sentiment"],
                "probability": pred["probability"],
                "asin": row.get("asin", ""),
                "date": date_str,
            })

        return jsonify({"reviews": reviews, "total": total, "page": page}), 200

    @app.route("/api/root-causes", methods=["GET"])
    @login_required
    def get_root_causes():
        username = session["user"]
        seller_id = get_seller_id(username)

        category = request.args.get("category")
        brand = request.args.get("brand")
        product = request.args.get("product")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")

        try:
            filtered = apply_filters(df, seller_id=seller_id, category=category,
                                     brand=brand, product=product,
                                     start_date=start_date, end_date=end_date)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

        ASPECT_INFO = {
            "product_quality": {
                "label": "Product Quality",
                "icon": "🔧",
                "root_causes": [
                    "Inconsistent manufacturing quality control",
                    "Use of low-grade or substandard materials",
                    "Products failing prematurely under normal use",
                    "Defective units shipped without inspection",
                ],
                "suggestions": [
                    "Implement strict QC checks before dispatch",
                    "Upgrade to higher-grade materials and components",
                    "Offer extended warranty to build customer trust",
                    "Set up a pre-shipment inspection process",
                ],
            },
            "packaging": {
                "label": "Packaging",
                "icon": "📦",
                "root_causes": [
                    "Insufficient cushioning for fragile items",
                    "Packaging not strong enough for transit stress",
                    "No 'fragile' or 'handle with care' labeling",
                    "Products loose inside oversized boxes",
                ],
                "suggestions": [
                    "Use bubble wrap and foam inserts for fragile products",
                    "Switch to double-walled corrugated boxes",
                    "Add 'Fragile' stickers and handling instructions",
                    "Right-size packaging to minimize product movement",
                ],
            },
            "delivery": {
                "label": "Delivery Service",
                "icon": "🚚",
                "root_causes": [
                    "Courier partner causing delays and mishandling",
                    "Poor last-mile delivery infrastructure",
                    "Lack of real-time tracking for customers",
                    "Incorrect address handling and failed deliveries",
                ],
                "suggestions": [
                    "Partner with more reliable courier services",
                    "Provide real-time shipment tracking to customers",
                    "Set realistic delivery timelines in product listings",
                    "Implement address verification before dispatch",
                ],
            },
            "overall": {
                "label": "Overall Experience",
                "icon": "⭐",
                "root_causes": [
                    "Product not matching description or images",
                    "Poor post-purchase customer support",
                    "Unmet customer expectations from marketing",
                    "No easy return or refund process",
                ],
                "suggestions": [
                    "Ensure product listings are accurate and honest",
                    "Set up a responsive customer support channel",
                    "Simplify the return and refund process",
                    "Follow up with customers after purchase",
                ],
            },
        }

        neg_df = filtered[filtered["sentiment_label"] == "negative"] if "sentiment_label" in filtered.columns else filtered.iloc[0:0]
        total_neg = len(neg_df)

        results = []
        for asp_key, info in ASPECT_INFO.items():
            if "aspect" in neg_df.columns:
                count = int((neg_df["aspect"] == asp_key).sum())
            else:
                count = 0

            if total_neg > 0:
                pct = round((count / total_neg) * 100, 1)
            else:
                pct = 0.0

            if pct >= 30:
                severity = "high"
            elif pct >= 15:
                severity = "medium"
            else:
                severity = "low"

            results.append({
                "aspect": asp_key,
                "label": info["label"],
                "icon": info["icon"],
                "count": count,
                "percentage": pct,
                "severity": severity,
                "root_causes": info["root_causes"],
                "suggestions": info["suggestions"],
            })

        results.sort(key=lambda x: x["count"], reverse=True)
        return jsonify({"total_negative": total_neg, "aspects": results}), 200

    @app.route("/api/reviews", methods=["GET"])
    @login_required
    def get_reviews():
        """Alias to /api/sample-reviews."""
        username = session["user"]
        seller_id = get_seller_id(username)

        category = request.args.get("category")
        brand = request.args.get("brand")
        product = request.args.get("product")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        try:
            page = int(request.args.get("page", 1))
            per_page = int(request.args.get("per_page", 10))
        except (ValueError, TypeError):
            return jsonify({"error": "invalid filter: page"}), 400

        try:
            filtered = apply_filters(df, seller_id=seller_id, category=category,
                                     brand=brand, product=product,
                                     start_date=start_date, end_date=end_date)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

        total = len(filtered)
        start = (page - 1) * per_page
        page_df = filtered.iloc[start: start + per_page]

        texts = page_df["reviewText"].fillna("").tolist()
        predictions = pipeline.predict(texts) if texts else []

        reviews = []
        for i, (_, row) in enumerate(page_df.iterrows()):
            pred = predictions[i] if i < len(predictions) else {"sentiment": "neutral", "probability": 0.0}
            unix_ts = row.get("unixReviewTime", 0)
            try:
                date_str = datetime.fromtimestamp(float(unix_ts), tz=timezone.utc).strftime("%Y-%m-%d")
            except (ValueError, TypeError, OSError):
                date_str = ""
            reviews.append({
                "text": row.get("reviewText", ""),
                "rating": float(row.get("overall", 0)),
                "sentiment": pred["sentiment"],
                "probability": pred["probability"],
                "asin": row.get("asin", ""),
                "date": date_str,
            })

        return jsonify({"reviews": reviews, "total": total, "page": page}), 200
