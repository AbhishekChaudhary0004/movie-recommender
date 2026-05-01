import streamlit as st
import pandas as pd
import requests
import urllib3
import os
import pickle
import gdown
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ── Session with retry ──────────────────────────────────────
def make_session():
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session

SESSION = make_session()
PLACEHOLDER = "https://placehold.co/300x450/1a1a2e/white?text=No+Poster"

# ── Try multiple image CDN sources ──────────────────────────
def fetch_poster(movie_id):
    urls_to_try = [
        f"https://api.themoviedb.org/3/movie/{movie_id}?api_key=82f2e0d51bb95851d0766440e59c5781&language=en-US",
    ]

    for url in urls_to_try:
        try:
            response = SESSION.get(url, verify=False, timeout=15)
            response.raise_for_status()
            data = response.json()
            poster_path = data.get('poster_path')

            if poster_path:
                # Try w500 first, fallback to original size
                image_urls = [
                    f"https://image.tmdb.org/t/p/w500{poster_path}",
                    f"https://image.tmdb.org/t/p/original{poster_path}",
                ]
                for img_url in image_urls:
                    try:
                        img_response = SESSION.get(img_url, verify=False, timeout=15)
                        if img_response.status_code == 200:
                            return img_url
                    except:
                        continue

        except Exception:
            continue

    return PLACEHOLDER


def recommend(movie):
    movie_index = movies[movies['title'] == movie].index[0]
    distances = similarity[movie_index]
    movies_list = sorted(
        list(enumerate(distances)), reverse=True, key=lambda x: x[1]
    )[1:6]

    recommended_movies = []
    recommended_movies_posters = []

    for i in movies_list:
        movie_id = movies.iloc[i[0]].movie_id
        recommended_movies.append(movies.iloc[i[0]].title)
        recommended_movies_posters.append(fetch_poster(movie_id))

    return recommended_movies, recommended_movies_posters


# ── Load data ───────────────────────────────────────────────
movies_dict = pickle.load(open('movie_dict.pkl', 'rb'))
movies = pd.DataFrame(movies_dict)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

file_path = os.path.join(BASE_DIR, "similarity.pkl")

# Download file only if not present
if not os.path.exists(file_path):
    url = "https://drive.google.com/uc?id=19bn4E2kY1blly_sXTZm8aC0r7E879qNg"
    gdown.download(url, file_path, quiet=False)

# Load file
with open(file_path, "rb") as f:
    similarity = pickle.load(f)

# ── UI ──────────────────────────────────────────────────────
st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")
st.title("🎬 Movie Recommendation System")

selected_movie_name = st.selectbox(
    "Select a movie to get recommendations:",
    movies["title"].values
)

if st.button("Recommend"):
    with st.spinner("Fetching recommendations..."):
        names, posters = recommend(selected_movie_name)

    st.subheader("Recommended Movies:")
    cols = st.columns(5)
    for col, name, poster in zip(cols, names, posters):
        with col:
            st.image(poster, use_container_width=True)
            st.caption(name)
