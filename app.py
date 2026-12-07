import io
import re
from collections import Counter

import matplotlib.pyplot as plt
import requests
import streamlit as st
from wordcloud import STOPWORDS, WordCloud


st.set_page_config(page_title="Gutenberg Word Clouds", layout="wide")

st.markdown(
    """
    <style>
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"], .main, .block-container { background: #ffffff !important; color: #17202a !important; }
    section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none !important; }
    .main .block-container { max-width: 1480px; padding: 1.5rem 2.5rem 2rem; }
    .control-panel { background: #f7f8fa; border: 1px solid #e5e8ec; border-radius: 1rem; padding: 1rem 1.1rem 0.35rem; margin: 0.6rem 0 1.5rem; }
    .control-panel label, .control-panel p, .control-panel div { color: #17202a !important; }
    div[data-testid="stRadio"] label, div[data-testid="stSelectbox"] label, div[data-testid="stTextInput"] label, div[data-testid="stSlider"] label { color: #56616d !important; font-size: 0.78rem !important; }
    .sidebar-eyebrow, .hero-eyebrow, .cloud-eyebrow {
        color: var(--primary-color);
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
    }
    .sidebar-copy { color: #56616d; font-size: 0.8rem; line-height: 1.4; margin: 0 0 1rem; }
    .control-heading { color: #17202a; font-size: 0.7rem; font-weight: 700; letter-spacing: 0.1em; margin: 0.2rem 0 0.25rem; text-transform: uppercase; }
    .hero { padding: 0.2rem 0 1.2rem; }
    .hero-eyebrow { margin-bottom: 0.8rem; }
    .hero h1 { font-size: clamp(2rem, 3.5vw, 3.2rem); letter-spacing: -0.05em; line-height: 1; margin: 0; max-width: 850px; }
    .hero p { color: #56616d; font-size: 0.95rem; margin: 0.75rem 0 0; }
    .book-header { align-items: end; display: flex; justify-content: space-between; gap: 1rem; margin: 0 0 1rem; }
    .book-title { font-size: clamp(1.45rem, 2.4vw, 2rem); font-weight: 700; letter-spacing: -0.035em; margin: 0; }
    .book-id { border: 1px solid #d9dee5; border-radius: 999px; color: #56616d; font-size: 0.76rem; padding: 0.35rem 0.7rem; white-space: nowrap; }
    div[data-testid="stImage"] { background: #f7f8fa; border: 1px solid #e5e8ec; border-radius: 1.2rem; padding: 0.65rem; }
    div[data-testid="stImage"] img { border-radius: 0.8rem; display: block; max-height: 45vh; object-fit: contain; }
    .cloud-label { align-items: center; display: flex; justify-content: space-between; margin: 0.25rem 0 0.7rem; }
    .cloud-label span:last-child { color: #56616d; font-size: 0.78rem; }
    .word-chip { background: #f7f8fa; border: 1px solid #e5e8ec; border-radius: 999px; display: inline-block; font-size: 0.84rem; margin: 0 0.35rem 0.45rem 0; padding: 0.45rem 0.7rem; }
    div[data-testid="stMetric"] { background: #f7f8fa; border: 1px solid #e5e8ec; border-radius: 0.8rem; padding: 0.7rem 0.85rem; }
    div[data-testid="stMetricLabel"] { font-size: 0.72rem; }
    div[data-testid="stMetricValue"] { font-size: 1.25rem; }
    div[data-testid="stDownloadButton"] button { border-radius: 999px; font-weight: 700; min-height: 2.8rem; }
    @media (max-width: 900px) { .main .block-container { padding-left: 1rem; padding-right: 1rem; } }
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
def build_cloud(book_id, extra, max_words, colormap, background):
    text = strip_boilerplate(fetch_gutenberg(book_id))
    stopwords = set(STOPWORDS) | {word.lower() for word in extra}
    tokens = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text.lower())
    filtered_counts = Counter(token for token in tokens if token not in stopwords)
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
    stats = {
        "total_words": len(tokens),
        "unique_words": len(set(tokens)),
        "top_counts": filtered_counts.most_common(10),
    }
    return buffer.getvalue(), word_cloud.words_, stats


st.markdown(
    '<div class="hero"><div class="hero-eyebrow">A visual reading tool</div><h1>Project Gutenberg Word Clouds</h1><p>Turn a classic into a portrait of its language.</p></div>',
    unsafe_allow_html=True,
)

st.markdown('<div class="control-panel">', unsafe_allow_html=True)
control_library, control_shape, control_appearance, control_refine = st.columns([1.35, 0.9, 1.05, 1.2])
with control_library:
    st.markdown('<div class="control-heading">Library</div>', unsafe_allow_html=True)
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
with control_shape:
    st.markdown('<div class="control-heading">Shape</div>', unsafe_allow_html=True)
    max_words = st.slider("Maximum words", 50, 400, 200, step=25)
with control_appearance:
    st.markdown('<div class="control-heading">Appearance</div>', unsafe_allow_html=True)
    colormap = st.selectbox("Colour scheme", ["viridis", "plasma", "inferno", "magma", "cividis", "Dark2", "tab10", "copper"])
    background = st.selectbox("Background", ["white", "black", "lightyellow", "lightgrey"])
with control_refine:
    st.markdown('<div class="control-heading">Refine</div>', unsafe_allow_html=True)
    extra_raw = st.text_input("Words to exclude (comma-separated)", "said, mr, mrs")
extra = [word.strip() for word in extra_raw.split(",") if word.strip()]
st.markdown('</div>', unsafe_allow_html=True)

try:
    with st.spinner("Fetching book and building word cloud..."):
        png, frequencies, stats = build_cloud(
            book_id, tuple(extra), max_words, colormap, background
        )
except ValueError:
    st.error("Project Gutenberg could not be reached. Please try again in a few minutes.")
    st.stop()

st.markdown(
    f'<div class="book-header"><p class="book-title">{title}</p><span class="book-id">Gutenberg {book_id}</span></div>',
    unsafe_allow_html=True,
)
st.markdown(
    f'<div class="cloud-label"><span class="cloud-eyebrow">Word portrait</span><span>{max_words} words · {colormap}</span></div>',
    unsafe_allow_html=True,
)
st.image(png, use_container_width=True)

total_words_column, unique_words_column, shown_words_column = st.columns(3)
with total_words_column:
    st.metric("Total words", f"{stats['total_words']:,}")
with unique_words_column:
    st.metric("Unique words", f"{stats['unique_words']:,}")
with shown_words_column:
    st.metric("Cloud limit", f"{max_words:,}")

download_column, top_words_column = st.columns([1, 2])
with download_column:
    st.download_button(
        "Download PNG",
        png,
        file_name=f"cloud_{book_id}.png",
        mime="image/png",
        use_container_width=True,
    )
with top_words_column:
    top_words = stats["top_counts"][:8]
    chips = "".join(f'<span class="word-chip">{word}</span>' for word, _ in top_words)
    st.markdown(f'<div class="cloud-eyebrow">Most present</div><div>{chips}</div>', unsafe_allow_html=True)

with st.expander("Top 20 words"):
    top_words = list(frequencies.items())[:20]
    st.table(
        {
            "Word": [word for word, _ in top_words],
            "Relative frequency": [round(frequency, 3) for _, frequency in top_words],
        }
    )

with st.expander("Word frequency chart"):
    chart_words = [word for word, _ in stats["top_counts"]][::-1]
    chart_counts = [count for _, count in stats["top_counts"]][::-1]
    figure, axis = plt.subplots(figsize=(10, 4.5))
    axis.barh(chart_words, chart_counts, color="#35b779")
    axis.set_xlabel("Occurrences")
    axis.set_title("Most frequent words after exclusions")
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    figure.tight_layout()
    st.pyplot(figure, use_container_width=True)
