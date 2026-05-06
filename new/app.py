"""
🎬 CineMatch - Movie Recommender System
Modern ML-powered recommendations
"""

import streamlit as st
import pandas as pd
import pickle
import numpy as np
import requests
from pathlib import Path

# ==================== PAGE SETUP ====================
st.set_page_config(
    page_title="🎬 CineMatch",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==================== CONSTANTS ====================
TMDB_API_KEY = "6cd63b7a1f47c78de35b51140fcbb883"
TMDB_IMAGE_URL = "https://image.tmdb.org/t/p/w500"
TMDB_SEARCH_URL = "https://api.themoviedb.org/3/search/movie"
POSTER_PLACEHOLDER = "https://images.unsplash.com/photo-1485846234645-a62644f84728?w=300&h=450&fit=crop"

# ==================== CSS STYLING ====================
st.markdown("""
<style>
    .main {
        background: #0a0e27;
        color: #eaeaea;
    }
    body {
        background: #0a0e27;
    }
    h1, h2, h3 {
        color: #4ecdc4;
    }
    .movie-card {
        background: #1a1f3a;
        border: 2px solid #ff6b6b;
        border-radius: 12px;
        padding: 15px;
        transition: all 0.3s ease;
    }
    .movie-card:hover {
        transform: translateY(-8px);
        box-shadow: 0 8px 25px rgba(255, 107, 107, 0.5);
    }
    .stButton > button {
        background: linear-gradient(90deg, #ff6b6b 0%, #ff8e72 100%);
        color: white;
        font-weight: bold;
        border-radius: 8px;
    }
    .poster-img {
        border-radius: 10px;
        max-height: 300px;
        object-fit: cover;
    }
</style>
""", unsafe_allow_html=True)

# ==================== LOAD DATA & MODELS ====================
@st.cache_resource
def load_all_data():
    """Load movies, TF-IDF, and CF models"""
    try:
        movies_df = pd.read_csv("movies.csv")
        
        with open('similarity.pkl', 'rb') as f:
            tfidf_sim = pickle.load(f)
        
        cf_data = None
        if Path('collaborative_filtering_model.pkl').exists():
            try:
                with open('collaborative_filtering_model.pkl', 'rb') as f:
                    cf_data = pickle.load(f)
            except Exception as e:
                cf_data = None
        
        return movies_df, tfidf_sim, cf_data
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None, None, None

movies_df, tfidf_similarity, cf_model = load_all_data()

# ==================== HELPER FUNCTIONS ====================
@st.cache_data
def get_poster_url(movie_title):
    """Get poster URL from TMDB"""
    try:
        params = {
            'api_key': TMDB_API_KEY,
            'query': movie_title,
            'page': 1
        }
        response = requests.get(TMDB_SEARCH_URL, params=params, timeout=5)
        data = response.json()
        if data.get('results') and len(data['results']) > 0:
            poster = data['results'][0].get('poster_path')
            if poster:
                return TMDB_IMAGE_URL + poster
        return POSTER_PLACEHOLDER
    except:
        return POSTER_PLACEHOLDER

def show_movie_card(movie_title, similarity_score, poster_url):
    """Display a movie card"""
    st.image(poster_url, width=180)
    st.markdown(f"**{movie_title}**")
    sim_pct = similarity_score * 100
    st.metric("Similarity", f"{sim_pct:.1f}%")
    st.progress(similarity_score)

def get_tfidf_recs(movie_title, n=5):
    """Get TF-IDF recommendations"""
    try:
        idx = movies_df[movies_df['title'] == movie_title].index[0]
    except:
        return None
    
    scores = tfidf_similarity[idx]
    top_indices = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[1:n+1]
    
    recs = []
    for movie_idx, score in top_indices:
        title = movies_df.iloc[movie_idx]['title']
        poster = get_poster_url(title)
        recs.append({'title': title, 'score': score, 'poster': poster})
    
    return recs

def get_cf_recs(movie_title, n=5):
    """Get CF recommendations"""
    if cf_model is None:
        return None
    
    try:
        merged_df = cf_model['merged_data']
        idx = merged_df[merged_df['title'] == movie_title].index[0]
    except:
        return None
    
    scores = cf_model['movie_similarity'][idx]
    top_indices = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[1:n+1]
    
    recs = []
    for movie_idx, score in top_indices:
        title = merged_df.iloc[movie_idx]['title']
        poster = get_poster_url(title)
        recs.append({'title': title, 'score': score, 'poster': poster})
    
    return recs

# ==================== HEADER ====================
col1, col2 = st.columns([3, 1])
with col1:
    st.markdown("""
    # 🎬 CineMatch
    ### Movie Recommendations
    """)

with col2:
    page = st.selectbox(
        "Navigation",
        ["🏠 Home", "🎭 Recommendations", "ℹ️ About"],
        label_visibility="collapsed"
    )

st.divider()

# ==================== PAGE 1: HOME ====================
if page == "🏠 Home":
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        ## Welcome!
        
        Find movies you'll love using AI.
        
        **Features:**
        - 🎯 Content-based filtering (TF-IDF)
        - 👥 Collaborative filtering (Real ratings)
        - 🖼️ Movie posters
        - 📊 Similarity scores
        """)
    
    with col2:
        st.metric("📚 Movies", f"{len(movies_df):,}")
        st.metric("🤖 Methods", "2 (TF-IDF + CF)")
        if cf_model:
            st.success("✅ All models ready")
        else:
            st.warning("⚠️ CF not trained")

# ==================== PAGE 2: RECOMMENDATIONS ====================
elif page == "🎭 Recommendations":
    st.markdown("## Find Similar Movies")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        movie = st.selectbox("Pick a movie:", sorted(movies_df['title'].values))
    with col2:
        n_recs = st.slider("Top N:", 3, 10, 5, label_visibility="collapsed")
    
    st.divider()
    
    col1, col2 = st.columns(2)
    with col1:
        use_tfidf = st.checkbox("📄 Content-Based (TF-IDF)", value=True)
    with col2:
        use_cf = st.checkbox("👥 Collaborative Filtering", value=(cf_model is not None))
    
    if st.button("🔍 Get Recommendations", use_container_width=True):
        st.divider()
        
        # TF-IDF
        if use_tfidf:
            st.markdown("### 📄 Content-Based Recommendations")
            tfidf_recs = get_tfidf_recs(movie, n_recs)
            
            if tfidf_recs:
                for i in range(0, len(tfidf_recs), 3):
                    cols = st.columns(3)
                    for j, col in enumerate(cols):
                        if i + j < len(tfidf_recs):
                            rec = tfidf_recs[i + j]
                            with col:
                                show_movie_card(rec['title'], rec['score'], rec['poster'])
            
            if use_cf:
                st.divider()
        
        # CF
        if use_cf:
            if cf_model:
                st.markdown("### 👥 Collaborative Filtering Recommendations")
                cf_recs = get_cf_recs(movie, n_recs)
                
                if cf_recs:
                    for i in range(0, len(cf_recs), 3):
                        cols = st.columns(3)
                        for j, col in enumerate(cols):
                            if i + j < len(cf_recs):
                                rec = cf_recs[i + j]
                                with col:
                                    show_movie_card(rec['title'], rec['score'], rec['poster'])
                else:
                    st.info("Movie not in CF dataset")
            else:
                st.warning("⚠️ CF model not trained.\n\nRun: `python collaborative_filtering.py`")

# ==================== PAGE 3: ABOUT ====================
elif page == "ℹ️ About":
    st.markdown("## How It Works")
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        ### 📄 Content-Based (TF-IDF)
        
        Analyzes movie metadata:
        - Genres
        - Plot
        - Keywords
        
        ✓ Works instantly
        ✓ Interpretable
        """)
    
    with col2:
        st.markdown("""
        ### 👥 Collaborative Filtering
        
        Learns from real ratings:
        - vote_average (0-10)
        - vote_count
        - popularity
        
        ✓ Real data-based
        ✓ More accurate
        """)

st.divider()
st.markdown("""
<div style='text-align: center; color: #999; font-size: 0.85em;'>
Built with Streamlit • TMDB API • Machine Learning
</div>
""", unsafe_allow_html=True)
