import io
import csv
import re
from collections import Counter

import matplotlib.pyplot as plt
import numpy as np
import requests
import streamlit as st
from wordcloud import STOPWORDS, WordCloud


st.set_page_config(page_title="Gutenberg Word Clouds", layout="wide")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Instrument+Sans:wdth,wght@75..100,400..700&display=swap');
    :root { --navy: #1c39bb; --navy-2: #1c39bb; --cream: #ffffff; --cream-2: #f6f8ff; --line: #cbd5f5; --ink: #1c39bb; --muted: #1c39bb; --accent: #1c39bb; --font-ui: "Instrument Sans", ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
    html, body { background: #ffffff !important; margin: 0 !important; padding: 0 !important; }
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"], .main { background: #ffffff !important; color: var(--ink) !important; }
    [data-testid="stAppViewContainer"] > .main { padding-top: 0 !important; }
    .main .block-container { background: #ffffff; border-radius: 1.25rem; box-sizing: border-box; min-height: calc(100vh - 0.6rem); }
    section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none !important; }
    [data-testid="stAppViewContainer"] .main .block-container, [data-testid="stMainBlockContainer"], .stMainBlockContainer { margin: 0 !important; max-width: none !important; padding: 0.75rem 1.5rem 1.25rem !important; width: 100% !important; }
    header[data-testid="stHeader"] { display: none !important; height: 0 !important; }
    .control-panel { background: var(--cream-2); border: 1px solid var(--line); border-radius: 1rem; box-sizing: border-box; padding: 0.85rem 1rem 0.7rem; margin: 0.1rem 0 0.35rem; }
    .control-panel label, .control-panel p, .control-panel div { color: var(--ink) !important; }
    h1, h2, h3, p, label, [data-testid="stMarkdownContainer"] { color: var(--ink) !important; }
    html, body, .stApp, .stApp *, button, input, select, textarea { font-family: var(--font-ui) !important; }
    div[data-testid="stRadio"] > label, div[data-testid="stSelectbox"] > label, div[data-testid="stTextInput"] > label, div[data-testid="stSlider"] > label { color: var(--muted) !important; font-size: 0.66rem !important; font-weight: 600 !important; letter-spacing: 0.08em; text-transform: uppercase; }
    div[data-testid="stRadio"] [role="radiogroup"] label { font-size: 0.8rem !important; font-weight: 400 !important; letter-spacing: 0; text-transform: none; }
    .sidebar-eyebrow, .hero-eyebrow, .cloud-eyebrow {
        color: var(--navy-2);
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
    }
    .sidebar-copy { color: var(--muted); font-size: 0.8rem; line-height: 1.4; margin: 0 0 1rem; }
    .hero { padding: 0.2rem 0 0.85rem; margin: 0 0 0.55rem; }
    .hero h1 { color: var(--navy) !important; font-family: var(--font-ui) !important; font-size: clamp(2rem, 3vw, 2.8rem); font-weight: 500; letter-spacing: -0.055em; line-height: 1; margin: 0; max-width: none; }
    .book-header { align-items: end; display: flex; justify-content: space-between; gap: 1rem; margin: 0 0 0.35rem; padding: 0.2rem 0 0.35rem; }
    .book-title { color: var(--navy) !important; font-family: var(--font-ui) !important; font-size: clamp(1.05rem, 1.45vw, 1.3rem); font-weight: 600; letter-spacing: -0.03em; margin: 0; }
    .book-id { background: transparent; border: 0; border-radius: 0; color: var(--muted) !important; font-size: 0.68rem; font-weight: 500; padding: 0 0 0.15rem; white-space: nowrap; }
    div[data-testid="stImage"] { background: transparent !important; border: 0 !important; border-radius: 0; box-shadow: none; margin: 0.3rem 0 0; padding: 0 !important; }
    div[data-testid="stImage"] img { border-radius: 0.35rem; display: block; height: auto !important; max-height: none !important; object-fit: contain; width: 100% !important; }
    .rank-row { align-items: center; border-bottom: 1px solid var(--line); display: grid; gap: 0.55rem; grid-template-columns: 1fr auto; padding: 0.22rem 0; position: relative; }
    .rank-row::after { background: var(--navy-2); bottom: -1px; content: ""; height: 2px; left: 0; opacity: 0.3; position: absolute; width: var(--rank-width); }
    .rank-word { color: var(--ink); font-size: 0.84rem; }
    .rank-number { color: var(--muted); display: inline-block; font-size: 0.64rem; margin-right: 0.55rem; min-width: 1.2rem; }
    .rank-count { color: var(--muted); font-size: 0.78rem; font-variant-numeric: tabular-nums; }
    .insight-callout { align-items: flex-start; background: var(--cream-2); border: 1px solid var(--line); border-top: 1px solid var(--navy); border-radius: 0.6rem; box-sizing: border-box; display: flex; flex-direction: column; height: 6.15rem; justify-content: flex-start; margin: 0; min-height: 0; padding: 0.75rem 0.85rem 0.65rem; }
    .insight-callout-label { color: var(--muted); font-size: 0.62rem; font-weight: 600; letter-spacing: 0.06em; margin: 0 0 0.35rem; text-transform: uppercase; }
    .insight-callout-value { color: var(--navy); font-size: 1.2rem; font-weight: 600; line-height: 1.15; margin: 0; overflow-wrap: anywhere; }
    .insight-callout-meta { color: var(--muted); font-size: 0.72rem; margin: 0.22rem 0 0; }
    .word-chip { background: var(--cream-2); border: 1px solid var(--line); border-radius: 999px; display: inline-block; font-size: 0.84rem; margin: 0 0.35rem 0.45rem 0; padding: 0.45rem 0.7rem; }
    div[data-testid="stMetric"] { background: var(--cream-2); border: 1px solid var(--line); border-radius: 0.6rem; min-height: 5.15rem; padding: 0.8rem 0.9rem 0.85rem; }
    div[data-testid="stMetricLabel"] { font-size: 0.62rem; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; }
    div[data-testid="stMetricLabel"] p, div[data-testid="stMetricValue"] div { color: var(--navy) !important; }
    div[data-testid="stMetricValue"] { font-size: 1.45rem; font-weight: 500; line-height: 1.05; }
    .st-key-download-stack { gap: 0.45rem !important; justify-content: flex-start !important; min-height: 0 !important; width: 100% !important; }
    .st-key-download-stack [data-testid="stElementContainer"] { margin: 0 !important; padding: 0 !important; }
    .st-key-action-row { margin: 0 !important; padding: 0 !important; }
    .st-key-action-row > [data-testid="stHorizontalBlock"] { column-gap: 0 !important; gap: 0 !important; }
    .st-key-action-row > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { padding-left: 0 !important; padding-right: 0 !important; } .st-key-action-row > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { align-items: stretch !important; width: 100% !important; }
    div[data-testid="stDownloadButton"] { height: 2.85rem; margin: 0 !important; width: 100% !important; }
    div[data-testid="stDownloadButton"] button { align-items: center; background: var(--navy) !important; border: 1px solid var(--navy) !important; border-radius: 0.75rem; color: #ffffff !important; display: flex; font-size: 0.8rem !important; font-weight: 600; height: 2.85rem !important; justify-content: center; min-height: 0 !important; overflow: visible !important; padding: 0.35rem !important; text-overflow: clip !important; white-space: nowrap !important; width: 100% !important; }
    div[data-testid="stDownloadButton"] button p, div[data-testid="stDownloadButton"] button span, div[data-testid="stDownloadButton"] button div { background: transparent !important; border: 0 !important; color: #ffffff !important; height: auto !important; max-width: none !important; min-height: 0 !important; overflow: visible !important; text-overflow: clip !important; white-space: nowrap !important; }
    div[data-testid="stSelectbox"] > div { background: transparent !important; border: 0 !important; box-shadow: none !important; }
    div[data-testid="stSelectbox"] [data-baseweb="select"], div[data-testid="stSelectbox"] [data-baseweb="select"] > div, div[data-testid="stSelectbox"] [data-baseweb="select"] > div:first-child, .stSelectbox [data-baseweb="select"] > div:first-child { background: var(--navy) !important; border: 1px solid var(--navy) !important; border-radius: 0.75rem !important; box-shadow: none !important; color: #ffffff !important; outline: none !important; }
    div[data-testid="stSelectbox"] [data-baseweb="select"] *, .stSelectbox [data-baseweb="select"] *, div[data-role="listbox"] *, [role="listbox"] li { background: transparent !important; box-shadow: none !important; color: #ffffff !important; outline: none !important; }
    [role="listbox"] { background: var(--navy) !important; border-color: var(--navy) !important; }
    div[data-testid="stTextInput"] > div { background: transparent !important; border: 0 !important; box-shadow: none !important; }
    div[data-testid="stTextInput"] [data-baseweb="input"] { background: #ffffff !important; border: 1px solid var(--navy) !important; border-radius: 0.75rem !important; box-shadow: none !important; outline: none !important; }
    div[data-testid="stTextInput"] [data-baseweb="input"]:focus-within { border-color: var(--navy) !important; box-shadow: none !important; outline: none !important; }
    div[data-testid="stTextInput"] input { background: transparent !important; border: 0 !important; box-shadow: none !important; color: var(--navy) !important; outline: none !important; }
    div[data-testid="stTextInput"] input::placeholder { color: var(--navy) !important; }
    input[type="radio"], input[type="range"] { accent-color: var(--navy) !important; }
    div[data-testid="stRadio"] [data-baseweb="radio"] > div:first-child, div[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child, div[data-testid="stRadio"] label > div:first-child { background: #ffffff !important; border: 2px solid var(--navy) !important; }
    div[data-testid="stRadio"] [data-baseweb="radio"][aria-checked="true"] > div:first-child, div[data-testid="stRadio"] [data-baseweb="radio"][data-checked="true"] > div:first-child, div[data-testid="stRadio"] label[data-baseweb="radio"][aria-checked="true"] > div:first-child, div[data-testid="stRadio"] label[aria-checked="true"] > div:first-child, div[data-testid="stRadio"] label:has(input:checked) > div:first-child, div[data-testid="stRadio"] label input:checked + div { background: var(--navy) !important; background-color: var(--navy) !important; border-color: var(--navy) !important; }
    div[data-testid="stRadio"] [role="radiogroup"] { display: flex !important; flex-direction: row !important; flex-wrap: nowrap !important; gap: 0.9rem !important; white-space: nowrap; }
    div[data-testid="stRadio"] [role="radiogroup"] > label { flex: 0 0 auto !important; width: auto !important; }
    div[data-testid="stSlider"] [data-baseweb="slider"], div[data-testid="stSlider"] [data-baseweb="slider"] * { accent-color: var(--navy) !important; }
    div[data-testid="stSlider"] [data-baseweb="slider"] > div, div[data-testid="stSlider"] [data-baseweb="slider"] > div > div, div.stSlider > div[data-baseweb="slider"] > div[data-testid="stTickBar"] > div { background: var(--navy) !important; }
    div[data-testid="stSlider"] [data-baseweb="slider"] > div > div > div, div[data-testid="stSlider"] [data-baseweb="slider"] [style*="background"], div.stSlider > div[data-baseweb="slider"] > div > div > div[role="slider"] { background: var(--navy) !important; background-color: var(--navy) !important; background-image: none !important; }
    div[data-testid="stSlider"] div[role="slider"] { background: var(--navy) !important; border-color: var(--navy) !important; box-shadow: 0 0 0 1px var(--navy) !important; }
    /* Keep Streamlit's generated BaseWeb states on the same blue token. */
    div[data-testid="stRadio"] [data-baseweb="radio"], div[data-testid="stRadio"] [role="radio"], div[data-testid="stRadio"] button[role="radio"] { color: var(--navy) !important; accent-color: var(--navy) !important; }
    div[data-testid="stRadio"] [data-baseweb="radio"] > div:first-child, div[data-testid="stRadio"] [role="radio"] > div:first-child { background: #ffffff !important; border: 2px solid var(--navy) !important; }
    div[data-testid="stRadio"] [data-baseweb="radio"] > div:first-child > div, div[data-testid="stRadio"] [role="radio"] > div:first-child > div { background: transparent !important; }
    div[data-testid="stRadio"] [data-baseweb="radio"]:has(input:checked) > div:first-child, div[data-testid="stRadio"] [role="radio"][aria-checked="true"] > div:first-child, div[data-testid="stRadio"] button[role="radio"][aria-checked="true"], div[data-testid="stRadio"] label input:checked + div { background: var(--navy) !important; background-color: var(--navy) !important; border-color: var(--navy) !important; }
    div[data-testid="stRadio"] [data-baseweb="radio"]:has(input:checked) > div:first-child > div, div[data-testid="stRadio"] [role="radio"][aria-checked="true"] > div:first-child > div { background: #ffffff !important; }
    div[data-testid="stSelectbox"] [data-baseweb="select"], div[data-testid="stSelectbox"] [data-baseweb="select"] > div, div[data-testid="stSelectbox"] [data-baseweb="select"] [role="combobox"], div[data-testid="stSelectbox"] [role="combobox"] { background: var(--navy) !important; border-color: var(--navy) !important; box-shadow: none !important; color: #ffffff !important; outline: none !important; }
    div[data-testid="stSelectbox"] [data-baseweb="select"] svg { fill: #ffffff !important; color: #ffffff !important; }
    div[data-baseweb="popover"], div[data-baseweb="popover"] > div, div[data-baseweb="popover"] ul, div[data-baseweb="popover"] li, [role="listbox"], [role="option"] { background: var(--navy) !important; border-color: var(--navy) !important; color: #ffffff !important; }
    [role="option"][aria-selected="true"], [role="option"]:hover { background: var(--navy-2) !important; color: #ffffff !important; }
    div[data-testid="stSlider"] [data-baseweb="slider"] > div > div, div[data-testid="stSlider"] [data-baseweb="slider"] > div > div > div, div[data-testid="stSlider"] [data-baseweb="slider"] [style*="background"] { background: var(--navy) !important; background-color: var(--navy) !important; background-image: none !important; }
    div[data-testid="stSlider"] input[type="range"] { accent-color: var(--navy) !important; color: var(--navy) !important; }
    div[data-testid="stSlider"] [role="slider"] { background: var(--navy) !important; border: 2px solid var(--navy) !important; }
    .st-key-longest-word-card { height: auto !important; min-height: 0 !important; }
    .st-key-longest-word-card [data-testid="stElementContainer"] { margin: 0 !important; padding: 0 !important; }
    div[data-testid="stColumn"]:has(.st-key-download-stack) > [data-testid="stVerticalBlock"], div[data-testid="stColumn"]:has(.st-key-longest-word-card) > [data-testid="stVerticalBlock"] { align-items: stretch !important; height: auto !important; justify-content: flex-start !important; min-height: 0 !important; }
    div[data-testid="stRadio"] { margin-bottom: -0.15rem; }
    div[data-testid="stSelectbox"], div[data-testid="stTextInput"], div[data-testid="stSlider"] { margin-bottom: -0.1rem; }
    [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] { margin-bottom: 0.15rem; }
    @media (max-height: 800px) and (min-width: 901px) {
        [data-testid="stAppViewContainer"] .main .block-container, [data-testid="stMainBlockContainer"], .stMainBlockContainer { padding-top: 0.45rem !important; padding-bottom: 0.6rem !important; }
        .hero { margin-bottom: 0.35rem; padding-bottom: 0.45rem; }
        .hero h1 { font-size: clamp(1.9rem, 3vw, 2.5rem); }
        div[data-testid="stMetric"] { padding: 0.5rem 0.6rem 0.55rem; }
    }
    @media (max-width: 900px) { [data-testid="stAppViewContainer"] .main .block-container { padding-left: 0.7rem; padding-right: 0.7rem; } }
    </style>
    """,
    unsafe_allow_html=True,
)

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

STRUCTURAL_STOPWORDS = {
    "chapter",
    "chapters",
    "volume",
    "vol",
    "book",
    "books",
    "contents",
    "content",
    "illustration",
    "illustrations",
    "page",
    "pages",
    "part",
    "project",
    "gutenberg",
    "ebook",
    "ebooks",
    "copyright",
    "www",
    "http",
    "https",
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


@st.cache_data(ttl=3600, show_spinner=False)
def search_gutenberg(query):
    query = query.strip()
    params = {"ids": query} if query.isdigit() else {"search": query}
    response = requests.get("https://gutendex.com/books/", params=params, timeout=20)
    response.raise_for_status()
    books = []
    for book in response.json().get("results", [])[:20]:
        authors = ", ".join(author["name"] for author in book.get("authors", []))
        title = book.get("title", "Untitled")
        label = f"{title} — {authors or 'Unknown author'} (ID {book['id']})"
        books.append({"id": int(book["id"]), "title": title, "authors": authors, "label": label})
    return books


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
def shape_mask(shape, width=1200, height=700):
    if shape == "Rectangle":
        return None

    y, x = np.ogrid[:height, :width]
    center_x, center_y = width / 2, height / 2
    normalized_x = (x - center_x) / (width * 0.44)
    normalized_y = (y - center_y) / (height * 0.43)

    if shape == "Circle":
        inside = normalized_x**2 + normalized_y**2 <= 1
    elif shape == "Diamond":
        inside = np.abs(normalized_x) + np.abs(normalized_y) <= 1
    elif shape == "Heart":
        heart_x = (x - center_x) / (width * 0.34)
        heart_y = -(y - center_y) / (height * 0.38)
        inside = (heart_x**2 + heart_y**2 - 1) ** 3 - heart_x**2 * heart_y**3 <= 0
    else:
        inside = np.ones((height, width), dtype=bool)

    return np.where(inside, 0, 255).astype(np.uint8)


def build_cloud(book_id, extra, max_words, colormap, background, shape):
    text = strip_boilerplate(fetch_gutenberg(book_id))
    stopwords = set(STOPWORDS) | STRUCTURAL_STOPWORDS | {word.lower() for word in extra}
    tokens = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text.lower())
    filtered_counts = Counter(token for token in tokens if token not in stopwords)
    if not filtered_counts:
        raise ValueError("No usable words remain after exclusions.")
    word_cloud = WordCloud(
        width=1200,
        height=700,
        background_color=background,
        stopwords=stopwords,
        max_words=max_words,
        colormap=colormap,
        mask=shape_mask(shape),
        collocations=False,
        min_font_size=10,
        prefer_horizontal=0.9,
        random_state=42,
    ).generate_from_frequencies(filtered_counts)
    buffer = io.BytesIO()
    word_cloud.to_image().save(buffer, format="PNG")
    stats = {
        "total_words": len(tokens),
        "unique_words": len(set(tokens)),
        "top_counts": filtered_counts.most_common(10),
        "longest_word": max(filtered_counts, key=lambda word: (len(word), filtered_counts[word], word), default="—"),
    }
    return buffer.getvalue(), word_cloud.words_, stats


st.markdown(
    '<div class="hero"><h1>Project Gutenberg Word Clouds</h1></div>',
    unsafe_allow_html=True,
)

control_column, cloud_column, insights_column = st.columns([0.72, 1.55, 0.9], gap="large")

with control_column:
    book_source = st.radio("Book source", ["Featured books", "Search Gutenberg"], horizontal=True)
    if book_source == "Featured books":
        title = st.selectbox("Choose a book", list(BOOKS.keys()))
        book_id = BOOKS[title]
    else:
        search_query = st.text_input("Search by title or Gutenberg ID", placeholder="e.g. Frankenstein or 84")
        search_results = []
        if search_query.strip():
            try:
                with st.spinner("Searching Gutenberg..."):
                    search_results = search_gutenberg(search_query)
            except (requests.RequestException, ValueError):
                st.error("Gutenberg search is unavailable right now.")
        if search_results:
            selected_label = st.selectbox("Search results", [book["label"] for book in search_results])
            selected_book = next(book for book in search_results if book["label"] == selected_label)
            title = f"{selected_book['title']} - {selected_book['authors'] or 'Unknown author'}"
            book_id = selected_book["id"]
        else:
            st.caption("Enter a title or ID to see matching books.")
            title = "Pride and Prejudice - Jane Austen"
            book_id = 1342
    shape = st.selectbox("Word cloud shape", ["Rectangle", "Circle", "Diamond", "Heart"])
    max_words = st.slider("Maximum words", 50, 400, 200, step=25)
    colormap = st.selectbox("Colour scheme", ["viridis", "plasma", "inferno", "magma", "cividis", "Dark2", "tab10", "copper"])
    background = st.selectbox("Background", ["white", "black", "lightyellow", "lightgrey"])
    extra_raw = st.text_input("Words to exclude (comma-separated)", "said, mr, mrs")
    extra = [word.strip() for word in extra_raw.split(",") if word.strip()]

with cloud_column:
    try:
        with st.spinner("Fetching book and building word cloud..."):
            png, frequencies, stats = build_cloud(
                book_id, tuple(extra), max_words, colormap, background, shape
            )
    except ValueError:
        st.error("Project Gutenberg could not be reached. Please try again in a few minutes.")
        st.stop()

    st.markdown(
        f'<div class="book-header"><p class="book-title">{title}</p><span class="book-id">Gutenberg {book_id}</span></div>',
        unsafe_allow_html=True,
    )
    st.image(png)

    metric_a, metric_b, metric_c = st.columns(3, gap="small")
    with metric_a:
        st.metric("Total words", f"{stats['total_words']:,}")
    with metric_b:
        st.metric("Unique words", f"{stats['unique_words']:,}")
    with metric_c:
        st.metric("Words shown", f"{max_words:,}")
with insights_column:
    with st.container(key="action-row"):
        download_column, longest_column = st.columns([1, 1], gap=None)
        with download_column:
            with st.container(key="download-stack"):
                st.download_button(
                    "Download PNG",
                    png,
                    file_name=f"cloud_{book_id}.png",
                    mime="image/png",
                )
                csv_buffer = io.StringIO(newline="")
                csv_writer = csv.writer(csv_buffer)
                csv_writer.writerow(["rank", "word", "occurrences"])
                for rank, (word, count) in enumerate(stats["top_counts"], start=1):
                    csv_writer.writerow([rank, word, count])
                st.download_button(
                    "Download CSV",
                    csv_buffer.getvalue(),
                    file_name=f"word_frequencies_{book_id}.csv",
                    mime="text/csv",
                )
        with longest_column:
            with st.container(key="longest-word-card"):
                longest_word = stats["longest_word"]
                st.markdown(
                    f'<div class="insight-callout"><p class="insight-callout-label">Longest word</p><p class="insight-callout-value">{longest_word}</p><p class="insight-callout-meta">{len(longest_word)} letters</p></div>',
                    unsafe_allow_html=True,
                )

    max_count = max((count for _, count in stats["top_counts"]), default=1)
    for rank, (word, count) in enumerate(stats["top_counts"][:10], start=1):
        rank_width = round((count / max_count) * 100, 1)
        st.markdown(
            f'<div class="rank-row" style="--rank-width:{rank_width}%"><span class="rank-word"><span class="rank-number">{rank:02d}</span>{word}</span><span class="rank-count">{count:,} occurrences</span></div>',
            unsafe_allow_html=True,
        )

    chart_words = [word for word, _ in stats["top_counts"]][::-1]
    chart_counts = [count for _, count in stats["top_counts"]][::-1]
    figure, axis = plt.subplots(figsize=(5.1, 2.35))
    figure.patch.set_facecolor("#f6f8ff")
    axis.set_facecolor("#f6f8ff")
    axis.barh(chart_words, chart_counts, color="#1c39bb", height=0.62)
    axis.tick_params(axis="both", colors="#5a69a2", labelsize=7)
    axis.set_xlabel("Occurrences", color="#5a69a2", fontsize=7)
    axis.grid(axis="x", color="#d5dcf8", linewidth=0.8)
    axis.set_axisbelow(True)
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    axis.spines["left"].set_color("#d5dcf8")
    axis.spines["bottom"].set_color("#d5dcf8")
    figure.tight_layout(pad=0.6)
    st.pyplot(figure)
