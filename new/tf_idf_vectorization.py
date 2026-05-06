"""
Complete TF-IDF Vectorization & Similarity Matrix Generation
=====================================================

This script demonstrates TF-IDF vectorization in detail
with explanations, comparisons, and visualizations.
"""

import pandas as pd
import pickle
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ==================== STEP 1: LOAD DATA ====================
print("="*60)
print("STEP 1: Loading Data")
print("="*60)

movies_df = pd.read_csv("movies.csv")
print(f"\n✓ Loaded {len(movies_df)} movies")
print(f"✓ Columns: {list(movies_df.columns)}")
print(f"\nFirst 3 movies tags preview:")
for idx in range(min(3, len(movies_df))):
    tags = movies_df.iloc[idx]['tags']
    title = movies_df.iloc[idx]['title']
    print(f"\n  [{idx}] {title}")
    print(f"      Tags: {tags[:100]}...")  # First 100 chars


# ==================== STEP 2: TF-IDF VECTORIZATION ====================
print("\n" + "="*60)
print("STEP 2: TF-IDF Vectorization")
print("="*60)

print("\nInitializing TfidfVectorizer with parameters:")
print("  • max_features=5000 → Keep top 5000 most important words")
print("  • stop_words='english' → Remove common words (the, is, and)")
print("  • min_df=2 → Word must appear in at least 2 movies")
print("  • max_df=0.8 → Word can't appear in more than 80% of movies")

tfidf = TfidfVectorizer(
    max_features=5000,
    stop_words='english',
    min_df=2,           # Ignore words appearing in < 2 documents
    max_df=0.8,         # Ignore words appearing in > 80% of documents
    ngram_range=(1, 2)  # Include single words AND 2-word phrases
)

print("\n🔄 Fitting and transforming text data...")
tfidf_matrix = tfidf.fit_transform(movies_df['tags'].fillna(''))

print(f"\n✓ TF-IDF Matrix Shape: {tfidf_matrix.shape}")
print(f"  - Rows: {tfidf_matrix.shape[0]} movies")
print(f"  - Columns: {tfidf_matrix.shape[1]} features (words)")

# Show some vocabulary
feature_names = tfidf.get_feature_names_out()
print(f"\n✓ Vocabulary (sample of 20 words from {len(feature_names)} total):")
print(f"  {feature_names[:20]}")


# ==================== STEP 3: EXAMINE MATRIX ====================
print("\n" + "="*60)
print("STEP 3: Analyzing TF-IDF Matrix")
print("="*60)

# Convert to dense to inspect (don't do this with very large datasets!)
dense_matrix = tfidf_matrix.toarray()

print(f"\n✓ Matrix Statistics:")
print(f"  - Min TF-IDF score: {dense_matrix.min():.6f}")
print(f"  - Max TF-IDF score: {dense_matrix.max():.6f}")
print(f"  - Mean TF-IDF score: {dense_matrix.mean():.6f}")
print(f"  - Sparsity: {(dense_matrix == 0).sum() / (dense_matrix.shape[0] * dense_matrix.shape[1]) * 100:.2f}%")

# Show top features for first movie
print(f"\n✓ Top 10 Features for '{movies_df.iloc[0]['title']}':")
top_indices = dense_matrix[0].argsort()[-10:][::-1]
for rank, idx in enumerate(top_indices, 1):
    score = dense_matrix[0, idx]
    word = feature_names[idx]
    print(f"  {rank:2}. {word:20} (TF-IDF: {score:.4f})")


# ==================== STEP 4: COMPUTE SIMILARITY ====================
print("\n" + "="*60)
print("STEP 4: Computing Cosine Similarity")
print("="*60)

print("\nCalculating cosine similarity between all movie pairs...")
print("This creates an (n × n) matrix where:")
print("  - (i, j) = similarity score between movie i and movie j")
print("  - Range: 0 to 1 (1 = identical, 0 = completely different)")

similarity = cosine_similarity(tfidf_matrix)

print(f"\n✓ Similarity Matrix Shape: {similarity.shape}")
print(f"  - Min similarity: {similarity.min():.4f}")
print(f"  - Max similarity: {similarity.max():.4f}")
print(f"  - Mean similarity: {similarity.mean():.4f}")


# ==================== STEP 5: DISPLAY SIMILARITY MATRIX ====================
print("\n" + "="*60)
print("STEP 5: Similarity Matrix Sample")
print("="*60)

# Show a small sample
sample_size = min(5, len(movies_df))
sample_titles = movies_df.iloc[:sample_size]['title'].values
sample_similarity = similarity[:sample_size, :sample_size]

print(f"\nSimilarity between first {sample_size} movies:\n")

# Create DataFrame for pretty display
sim_df = pd.DataFrame(
    sample_similarity,
    index=sample_titles,
    columns=sample_titles
)

print(sim_df.round(3))


# ==================== STEP 6: TEST RECOMMENDATIONS ====================
print("\n" + "="*60)
print("STEP 6: Testing Recommendations")
print("="*60)

def get_recommendations(movie_title, top_n=5):
    """Get top N similar movies"""
    try:
        movie_index = movies_df[movies_df['title'] == movie_title].index[0]
    except IndexError:
        return [f"Movie '{movie_title}' not found"]
    
    scores = similarity[movie_index]
    top_similar = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[1:top_n+1]
    
    recommendations = []
    for idx, score in top_similar:
        recommendations.append((movies_df.iloc[idx]['title'], score))
    
    return recommendations

# Test with first movie
test_movie = movies_df.iloc[0]['title']
print(f"\nTest Movie: '{test_movie}'")
print(f"Top 5 Similar Movies:\n")

recommendations = get_recommendations(test_movie, top_n=5)
for rank, (movie, score) in enumerate(recommendations, 1):
    print(f"  {rank}. {movie:40} (Similarity: {score:.4f})")


# ==================== STEP 7: SAVE RESULTS ====================
print("\n" + "="*60)
print("STEP 7: Saving Results")
print("="*60)

# Save similarity matrix
print("\nSaving similarity.pkl...")
pickle.dump(similarity, open("similarity.pkl", "wb"))
print("✓ similarity.pkl saved successfully")

# Also save the vectorizer for future use (optional)
print("Saving tfidf_vectorizer.pkl...")
pickle.dump(tfidf, open("tfidf_vectorizer.pkl", "wb"))
print("✓ tfidf_vectorizer.pkl saved (for transforming new movies)")


# ==================== STEP 8: COMPARISON ====================
print("\n" + "="*60)
print("STEP 8: TF-IDF vs CountVectorizer Comparison")
print("="*60)

print("\nGenerating CountVectorizer for comparison...")
cv = CountVectorizer(max_features=5000, stop_words='english')
cv_matrix = cv.fit_transform(movies_df['tags'].fillna(''))
cv_similarity = cosine_similarity(cv_matrix)

print(f"\n{'Metric':<30} {'CountVectorizer':<20} {'TF-IDF':<20}")
print("-" * 70)
print(f"{'Matrix Density':<30} {(cv_matrix.toarray() > 0).sum() / (cv_matrix.shape[0] * cv_matrix.shape[1]) * 100:>18.2f}% {(tfidf_matrix.toarray() > 0).sum() / (tfidf_matrix.shape[0] * tfidf_matrix.shape[1]) * 100:>18.2f}%")
print(f"{'Mean Similarity':<30} {cv_similarity.mean():>18.4f} {similarity.mean():>18.4f}")
print(f"{'Max Similarity':<30} {cv_similarity.max():>18.4f} {similarity.max():>18.4f}")

# Compare recommendations for the same movie
print(f"\n\nRecommendations Comparison for '{test_movie}':\n")

cv_sim = cosine_similarity(cv_matrix)
def get_cv_recommendations(movie_title, top_n=5):
    try:
        movie_index = movies_df[movies_df['title'] == movie_title].index[0]
    except IndexError:
        return []
    scores = cv_sim[movie_index]
    return sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[1:top_n+1]

cv_recs = get_cv_recommendations(test_movie, top_n=5)
tfidf_recs = get_recommendations(test_movie, top_n=5)

print(f"{'CountVectorizer':<40} {'TF-IDF':<40}")
print("-" * 80)
for i in range(5):
    cv_title = movies_df.iloc[cv_recs[i][0]]['title'][:38] if i < len(cv_recs) else ""
    tfidf_title = tfidf_recs[i][0][:38] if i < len(tfidf_recs) else ""
    print(f"{cv_title:<40} {tfidf_title:<40}")


# ==================== SUMMARY ====================
print("\n" + "="*60)
print("✅ TF-IDF Vectorization Complete!")
print("="*60)
print("""
Summary:
• TF-IDF considers word importance across all documents
• Common words get lower weights (less important)
• Rare words get higher weights (more important for differentiation)
• Results in more accurate similarity scores
• The similarity.pkl file is ready for use in app.py

Files Generated:
  ✓ similarity.pkl → Use in app.py for recommendations
  ✓ tfidf_vectorizer.pkl → For transforming new movies

Next Step: Run the Streamlit app!
  streamlit run app.py
""")
