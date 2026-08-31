import pandas as pd
import numpy as np
import ast
import json
import os
import pickle
from collections import defaultdict
from nltk.stem.porter import PorterStemmer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import warnings
warnings.filterwarnings("ignore")

PREFS_FILE   = "user_prefs.json"
MODEL_FILE   = "model_rf.pkl"
TFIDF_FILE   = "tfidf_retrieval.pkl"
SIM_FILE     = "similarity.pkl"
LIKE_THRESH  = 7.0


class CineMatchRecommender:
    def __init__(self, movies_path="movies.csv"):
        self.ps = PorterStemmer()
        self.df = None
        self.X  = None
        self.similarity_matrix = None
        self.tfidf_retrieval   = None
        self.classifier        = None
        self.title_to_idx      = None

        self._load_data(movies_path)
        self._preprocess()
        self._build_retrieval()
        self._build_classifier()
        print(f"✅ CineMatch ready — {len(self.df)} movies loaded")

    # ── Data Loading ──────────────────────────────────────────

    def _load_data(self, path):
        self.df = pd.read_csv(path)
        self.df.dropna(subset=["overview", "genres", "keywords", "vote_average", "vote_count"], inplace=True)
        self.df.reset_index(drop=True, inplace=True)

        self.df["release_date"] = pd.to_datetime(self.df["release_date"], errors="coerce")
        self.df["release_year"] = self.df["release_date"].dt.year.fillna(0).astype(int)
        self.df["overview"]     = self.df["overview"].str.lower().str.strip()

        for col in ["budget", "revenue", "runtime", "popularity"]:
            if col in self.df.columns:
                self.df[col] = pd.to_numeric(self.df[col], errors="coerce").fillna(0)

    # ── Preprocessing ─────────────────────────────────────────

    def _parse_json(self, text):
        try:
            return [item["name"] for item in ast.literal_eval(text)]
        except:
            return []

    def _preprocess(self):
        self.df["genres_list"]   = self.df["genres"].apply(self._parse_json)
        self.df["keywords_list"] = self.df["keywords"].apply(self._parse_json)
        self.df["primary_genre"] = self.df["genres_list"].apply(lambda x: x[0] if x else "Unknown")
        self.df["genre_count"]   = self.df["genres_list"].apply(len)
        self.df["keyword_count"] = self.df["keywords_list"].apply(len)

        self.df["tags"] = (
            self.df["overview"].apply(lambda x: x.split() if isinstance(x, str) else []) +
            self.df["genres_list"].apply(lambda x: [i.replace(" ", "") for i in x]) +
            self.df["keywords_list"].apply(lambda x: [i.replace(" ", "") for i in x])
        ).apply(lambda x: " ".join([self.ps.stem(w) for w in x]))

        self.df["liked"] = (self.df["vote_average"] >= LIKE_THRESH).astype(int)
        self.title_to_idx = pd.Series(self.df.index, index=self.df["title"].str.lower()).drop_duplicates()

    # ── Stage 1: Content Retrieval ─────────────────────────────

    def _build_retrieval(self):
        if os.path.exists(TFIDF_FILE) and os.path.exists(SIM_FILE):
            with open(TFIDF_FILE, "rb") as f:
                self.tfidf_retrieval = pickle.load(f)
            with open(SIM_FILE, "rb") as f:
                self.similarity_matrix = pickle.load(f)
            print("✅ Retrieval artifacts loaded from disk")
        else:
            self.tfidf_retrieval = TfidfVectorizer(max_features=5000, stop_words="english")
            retrieval_matrix     = self.tfidf_retrieval.fit_transform(self.df["tags"])
            self.similarity_matrix = cosine_similarity(retrieval_matrix)
            with open(TFIDF_FILE, "wb") as f:
                pickle.dump(self.tfidf_retrieval, f)
            with open(SIM_FILE, "wb") as f:
                pickle.dump(self.similarity_matrix, f)
            print("✅ Retrieval artifacts built and saved")

    # ── Stage 2: ML Classifier ─────────────────────────────────

    def _build_features(self):
        tfidf_clf  = TfidfVectorizer(max_features=5000, stop_words="english")
        tag_matrix = tfidf_clf.fit_transform(self.df["tags"])
        svd        = TruncatedSVD(n_components=50, random_state=42)
        tag_feats  = svd.fit_transform(tag_matrix)

        num_cols = ["popularity", "vote_count", "runtime", "budget", "revenue",
                    "release_year", "genre_count", "keyword_count"]
        num_cols = [c for c in num_cols if c in self.df.columns]

        for col in ["popularity", "vote_count", "budget", "revenue"]:
            if col in self.df.columns:
                self.df[f"log_{col}"] = np.log1p(self.df[col])
                if f"log_{col}" not in num_cols:
                    num_cols.append(f"log_{col}")

        tag_df = pd.DataFrame(tag_feats, columns=[f"tag_{i}" for i in range(50)])
        num_df = self.df[num_cols].reset_index(drop=True)
        self.X = pd.concat([num_df, tag_df], axis=1)
        self.feature_cols = list(self.X.columns)
        return self.X

    def _build_classifier(self):
        if os.path.exists(MODEL_FILE):
            with open(MODEL_FILE, "rb") as f:
                self.classifier = pickle.load(f)
            self._build_features()
            print("✅ Classifier loaded from disk")
        else:
            X = self._build_features()
            y = self.df["liked"]
            X_train, _, y_train, _ = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
            self.classifier = RandomForestClassifier(
                n_estimators=200, max_depth=15, min_samples_split=5,
                class_weight="balanced", random_state=42, n_jobs=-1
            )
            self.classifier.fit(X_train, y_train)
            with open(MODEL_FILE, "wb") as f:
                pickle.dump(self.classifier, f)
            print("✅ Classifier trained and saved")

    # ── Core Recommendation Logic ──────────────────────────────

    def _get_adjusted_similarity(self, movie_idx, user_id="default"):
        prefs  = self.get_user_prefs(user_id)
        scores = self.similarity_matrix[movie_idx].copy().astype(float)
        scores[movie_idx] = 0  # exclude self

        for title in prefs.get("liked", []):
            key = title.lower()
            if key in self.title_to_idx:
                li = self.title_to_idx[key]
                scores += self.similarity_matrix[li] * 0.20

        for title in prefs.get("disliked", []):
            key = title.lower()
            if key in self.title_to_idx:
                di = self.title_to_idx[key]
                scores -= self.similarity_matrix[di] * 0.15

        for title in prefs.get("watched", []):
            key = title.lower()
            if key in self.title_to_idx:
                scores[self.title_to_idx[key]] = 0

        return scores

    def more_like_this(self, movie_title, user_id="default", top_n=10, pool=50):
        key = movie_title.lower()
        if key not in self.title_to_idx:
            raise ValueError(f"Movie '{movie_title}' not found")

        movie_idx = self.title_to_idx[key]
        scores    = self._get_adjusted_similarity(movie_idx, user_id)

        top_indices = np.argsort(scores)[::-1][:pool]
        X_candidates = self.X.iloc[top_indices]
        like_probs   = self.classifier.predict_proba(X_candidates)[:, 1]

        results = []
        for i, idx in enumerate(top_indices):
            row = self.df.iloc[idx]
            results.append({
                "id":               int(row.get("id", idx)),
                "title":            row["title"],
                "overview":         row["overview"] if isinstance(row["overview"], str) else "",
                "genres":           row["genres_list"][:3],
                "primary_genre":    row["primary_genre"],
                "vote_average":     float(row["vote_average"]),
                "popularity":       float(row.get("popularity", 0)),
                "release_year":     int(row["release_year"]),
                "similarity_score": round(float(scores[idx]) * 100, 1),
                "like_probability": round(float(like_probs[i]) * 100, 1),
                "match_score":      round((float(scores[idx]) * 0.5 + float(like_probs[i]) * 0.5) * 100, 1),
                "tmdb_id":          int(row.get("id", 0)),
            })

        results.sort(key=lambda x: x["like_probability"], reverse=True)
        return results[:top_n]

    def get_similar(self, movie_title, top_n=6):
        key = movie_title.lower()
        if key not in self.title_to_idx:
            raise ValueError(f"Movie '{movie_title}' not found")
        movie_idx = self.title_to_idx[key]
        scores    = list(enumerate(self.similarity_matrix[movie_idx]))
        scores[movie_idx] = (movie_idx, 0)
        scores    = sorted(scores, key=lambda x: x[1], reverse=True)[1:top_n+1]

        results = []
        for idx, score in scores:
            row = self.df.iloc[idx]
            results.append({
                "id":            int(row.get("id", idx)),
                "title":         row["title"],
                "overview":      row["overview"] if isinstance(row["overview"], str) else "",
                "genres":        row["genres_list"][:3],
                "primary_genre": row["primary_genre"],
                "vote_average":  float(row["vote_average"]),
                "similarity":    round(float(score) * 100, 1),
                "tmdb_id":       int(row.get("id", 0)),
            })
        return results

    def get_trending(self, n=20):
        top = self.df.nlargest(n, "popularity")
        results = []
        for _, row in top.iterrows():
            results.append({
                "id":            int(row.get("id", 0)),
                "title":         row["title"],
                "overview":      row["overview"] if isinstance(row["overview"], str) else "",
                "genres":        row["genres_list"][:3],
                "primary_genre": row["primary_genre"],
                "vote_average":  float(row["vote_average"]),
                "popularity":    float(row["popularity"]),
                "release_year":  int(row["release_year"]),
                "tmdb_id":       int(row.get("id", 0)),
            })
        return results

    def search(self, query, limit=10):
        q = query.lower().strip()
        mask = self.df["title"].str.lower().str.contains(q, na=False)
        results = []
        for _, row in self.df[mask].head(limit).iterrows():
            results.append({
                "id":    int(row.get("id", 0)),
                "title": row["title"],
                "tmdb_id": int(row.get("id", 0)),
                "year":  int(row["release_year"]),
                "genre": row["primary_genre"],
            })
        return results

    def get_explanation(self, movie_title, user_id="default"):
        prefs = self.get_user_prefs(user_id)
        liked = prefs.get("liked", [])
        if liked:
            names = " & ".join(liked[:2])
            return f"Recommended because you liked {names}"
        return f"Recommended because you searched for {movie_title}"

    # ── User Preferences ──────────────────────────────────────

    def _load_all_prefs(self):
        if os.path.exists(PREFS_FILE):
            with open(PREFS_FILE) as f:
                return json.load(f)
        return {}

    def _save_all_prefs(self, all_prefs):
        with open(PREFS_FILE, "w") as f:
            json.dump(all_prefs, f, indent=2)

    def get_user_prefs(self, user_id="default"):
        all_prefs = self._load_all_prefs()
        prefs = all_prefs.get(user_id, {})
        prefs.setdefault("liked", [])
        prefs.setdefault("disliked", [])
        prefs.setdefault("watched", [])
        prefs.setdefault("list", [])
        prefs.setdefault("new_ratings", [])
        return prefs

    def reset_user_prefs(self, user_id="default"):
        all_prefs = self._load_all_prefs()
        all_prefs[user_id] = {"liked": [], "disliked": [], "watched": [], "list": [], "new_ratings": []}
        self._save_all_prefs(all_prefs)

    def record_feedback(self, user_id, movie_title, action):
        all_prefs = self._load_all_prefs()
        prefs     = all_prefs.get(user_id, {"liked": [], "disliked": [], "watched": [], "list": [], "new_ratings": []})
        prefs.setdefault("liked", [])
        prefs.setdefault("disliked", [])
        prefs.setdefault("watched", [])
        prefs.setdefault("list", [])
        prefs.setdefault("new_ratings", [])

        if action == "like":
            if movie_title not in prefs["liked"]:
                prefs["liked"].append(movie_title)
            if movie_title in prefs["disliked"]:
                prefs["disliked"].remove(movie_title)
            self._add_rating(prefs, movie_title, 5.0)

        elif action == "dislike":
            if movie_title not in prefs["disliked"]:
                prefs["disliked"].append(movie_title)
            if movie_title in prefs["liked"]:
                prefs["liked"].remove(movie_title)
            self._add_rating(prefs, movie_title, 1.0)

        elif action == "watched":
            if movie_title not in prefs["watched"]:
                prefs["watched"].append(movie_title)
            else:
                prefs["watched"].remove(movie_title)

        elif action == "add_list":
            if movie_title not in prefs["list"]:
                prefs["list"].append(movie_title)

        elif action == "remove_list":
            if movie_title in prefs["list"]:
                prefs["list"].remove(movie_title)

        all_prefs[user_id] = prefs
        self._save_all_prefs(all_prefs)
        return {"status": "ok", "action": action, "movie": movie_title, "prefs": prefs}

    def _add_rating(self, prefs, movie_title, rating):
        key = movie_title.lower()
        if key in self.title_to_idx:
            idx = int(self.title_to_idx[key])
            prefs["new_ratings"].append({
                "movie_idx": idx,
                "liked":     int(rating >= 3.5),
                "rating":    rating
            })

    def retrain(self, user_id="default"):
        prefs       = self.get_user_prefs(user_id)
        new_ratings = prefs.get("new_ratings", [])
        if not new_ratings:
            return False
        new_X = self.X.iloc[[r["movie_idx"] for r in new_ratings]]
        new_y = pd.Series([r["liked"] for r in new_ratings])
        y     = self.df["liked"]
        X_combined = pd.concat([self.X, new_X], ignore_index=True)
        y_combined = pd.concat([y, new_y], ignore_index=True)
        self.classifier.fit(X_combined, y_combined)
        with open(MODEL_FILE, "wb") as f:
            pickle.dump(self.classifier, f)
        return True
