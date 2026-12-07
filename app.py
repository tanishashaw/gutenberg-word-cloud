import io
import re

import matplotlib.pyplot as plt
import requests
import streamlit as st
from wordcloud import STOPWORDS, WordCloud


st.set_page_config(page_title="Gutenberg Word Clouds", layout="wide")

BOOKS = {
    "Pride and Prejudice - Jane Austen": 1342,
    "Frankenstein - Mary Shelley": 84,
    "Alice's Adventures in Wonderland - Lewis Carroll": 11,
    "Dracula - Bram Stoker": 345,
    "Moby Dick - Herman Melville": 2701,
    "The Adventures of Sherlock Holmes - Arthur Conan Doyle": 1661,
    "Great Expectations - Charles Dickens": 1400,
    "The Picture of Dorian Gray - Oscar Wilde": 174,
    "Jane Eyre - Charlotte Bronte": 1260,
    "Heart of Darkness - Joseph Conrad": 219,
}


@st.cache_data(show_spinner=False)
def fetch_gutenberg(book_id):
    urls = [
        f"https://www.gutenberg.org/cache/epub/{book_id}/pg{book_id}.txt",
        f"https://gutenberg.pglaf.org/cache/epub/{book_id}/pg{book_id}.txt",
        f"https://www.gutenberg.org/files/{book_id}/{book_id}-0.txt",
    ]
    for url in urls:
        try:
            response = requests.get(url, timeout=30)
        except requests.RequestException:
            continue
        if response.status_code == 200:
            response.encoding = "utf-8"
            return response.text
    raise ValueError(f"Could not download book {book_id}")


def strip_boilerplate(text):
    start = re.search(
        r"\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*",
        text,
        re.S,
    )
    if start:
        text = text[start.end() :]
    end = re.search(r"\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG EBOOK", text)
    if end:
        text = text[: end.start()]
    return text


@st.cache_data(show_spinner=False)
def build_cloud(book_id, extra, max_words, colormap, background):
    text = strip_boilerplate(fetch_gutenberg(book_id))
    stopwords = set(STOPWORDS) | {word.lower() for word in extra}
    word_cloud = WordCloud(
        width=1200,
        height=700,
        background_color=background,
        stopwords=stopwords,
        max_words=max_words,
        colormap=colormap,
        collocations=False,
    ).generate(text)
    buffer = io.BytesIO()
    word_cloud.to_image().save(buffer, format="PNG")
    return buffer.getvalue(), word_cloud.words_


st.sidebar.title("Word Cloud Settings")
title = st.sidebar.selectbox("Choose a book", list(BOOKS.keys()))
max_words = st.sidebar.slider("Maximum words", 50, 400, 200, step=25)
colormap = st.sidebar.selectbox(
    "Colour scheme",
    ["viridis", "plasma", "inferno", "magma", "cividis", "Dark2", "tab10", "copper"],
)
background = st.sidebar.selectbox(
    "Background", ["white", "black", "lightyellow", "lightgrey"]
)
extra_raw = st.sidebar.text_input("Words to exclude (comma-separated)", "said, mr, mrs")
extra = [word.strip() for word in extra_raw.split(",") if word.strip()]

st.title("Project Gutenberg Word Clouds")
st.caption("Pick a book in the sidebar to generate its word cloud.")

book_id = BOOKS[title]
try:
    with st.spinner("Fetching book and building word cloud..."):
        png, frequencies = build_cloud(
            book_id, tuple(extra), max_words, colormap, background
        )
except ValueError:
    st.error("Project Gutenberg could not be reached. Please try again in a few minutes.")
    st.stop()

st.subheader(title)
st.image(png, use_container_width=True)
st.download_button(
    "Download PNG",
    png,
    file_name=f"cloud_{book_id}.png",
    mime="image/png",
)

with st.expander("Top 20 words"):
    top_words = list(frequencies.items())[:20]
    st.table(
        {
            "Word": [word for word, _ in top_words],
            "Relative frequency": [round(frequency, 3) for _, frequency in top_words],
        }
    )
