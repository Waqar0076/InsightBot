import streamlit as st
import json
import pandas as pd
from datetime import datetime
import torch
import re
from io import StringIO
import subprocess
import sys

# --- 1. Core AI Summarization Logic & Helpers ---
# Add a try-except block to gracefully handle installation and import issues
try:
    from transformers import pipeline
except ImportError as e:
    st.error(f"""
        **ERROR: The 'transformers' library is not installed correctly.**
        
        This is required for the AI summarization feature. Please fix your environment by running the following command in your terminal:
        
        `pip install transformers torch sentencepiece`
        
        After running the command, please restart the Streamlit app.
        
        *Detailed Error: {e}*
    """)
    st.stop()

# --- Page Configuration and Custom CSS ---
st.set_page_config(page_title="InsightBot", page_icon="🤖", layout="wide")

st.markdown("""
<style>
    .main-header {
        text-align: center;
        color: #2E86AB;
        font-size: 2.8rem;
        margin-bottom: 1rem;
        font-weight: 600;
    }
    .subtitle {
        text-align: center;
        color: #666;
        font-size: 1.2rem;
        margin-bottom: 3rem;
        font-style: italic;
    }
    .summary-box {
        background: #f0f2f6;
        padding: 1rem;
        border-radius: 10px;
        border-left: 5px solid #2E86AB;
        margin: 1rem 0;
    }
    .metric-card {
        background: white;
        padding: 15px;
        border-radius: 8px;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }
</style>
""", unsafe_allow_html=True)


# --- Mock Database & Session State ---
def initialize_session_state():
    """Initializes session state variables if they don't exist."""
    if 'users' not in st.session_state:
        st.session_state.users = {
            "admin": {"password": "admin", "role": "admin"},
            "user": {"password": "user", "role": "user"}
        }
    if 'pending_users' not in st.session_state:
        st.session_state.pending_users = {}
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    if 'username' not in st.session_state:
        st.session_state.username = ""
    if 'role' not in st.session_state:
        st.session_state.role = ""
    if 'user_processed_data' not in st.session_state:
        st.session_state.user_processed_data = None


# --- AI Model Loading and Helper Functions ---
@st.cache_resource
def load_summarizer():
    """Loads the T5-small summarization model."""
    device = 0 if torch.cuda.is_available() else -1
    model_name = "t5-small"
    try:
        with st.spinner(f"Loading AI model '{model_name}'..."):
            summarizer = pipeline("summarization", model=model_name, device=device)
        return summarizer
    except Exception as e:
        st.error(f"Could not load the AI model. Check internet connection. Error: {e}")
        st.stop()

def summarize_with_ai(text, summarizer):
    """Generates a summary using the T5 model."""
    if not text or len(text.split()) < 30:
        return "Article content is too short to summarize."
    try:
        text_to_summarize = "summarize: " + text
        summary_list = summarizer(text_to_summarize, max_length=150, min_length=40, do_sample=False)
        return summary_list[0]['summary_text']
    except Exception as e:
        return f"Could not generate an AI summary. Error: {e}"

def categorize_article(summary, title=""):
    """Categorizes articles using keyword matching."""
    text_to_analyze = (summary + " " + title).lower()
    categories = {
        "Technology": ["tech", "ai", "software", "apple", "google"], "Business": ["business", "economy", "market", "stock"],
        "Politics": ["politics", "government", "election", "trump"], "World News": ["world", "war", "conflict", "ukraine", "gaza"],
        "Health": ["health", "medical", "disease", "vaccine", "cdc"], "Sports": ["sports", "football", "fifa"],
        "Science": ["science", "research", "space", "nasa"], "Entertainment": ["entertainment", "movie", "music", "celebrity"]
    }
    scores = {cat: sum(1 for kw in kws if kw in text_to_analyze) for cat, kws in categories.items()}
    if any(s > 0 for s in scores.values()):
        return max(scores, key=scores.get)
    return "General"

def process_uploaded_file(uploaded_file, summarizer):
    """Processes a user-uploaded JSON file."""
    try:
        stringio = StringIO(uploaded_file.getvalue().decode("utf-8"))
        data = json.load(stringio)
    except Exception as e:
        st.error(f"Error reading or parsing the JSON file: {e}")
        return None

    all_articles = [article for articles_list in data.get('scraped_data', {}).values() for article in articles_list]
    
    if not all_articles:
        st.error("No articles found in the 'scraped_data' section of the file.")
        return None

    progress_bar = st.progress(0, text="Processing articles...")
    for i, article in enumerate(all_articles):
        content = article.get('content', '')
        title = article.get('title', '')
        article['summary'] = summarize_with_ai(content, summarizer)
        article['category'] = categorize_article(article['summary'], title)
        source_site = next((k for k, v in data.get('scraped_data', {}).items() if article in v), "Unknown")
        article['source_site'] = source_site
        progress_bar.progress((i + 1) / len(all_articles), text=f"Processing: {title[:40]}...")
    
    progress_bar.empty()
    st.success(f"✅ Successfully processed {len(all_articles)} articles!")
    return all_articles


# --- UI Rendering Functions ---

def render_user_dashboard():
    """Renders the main news dashboard for regular users."""
    st.markdown("<h1 class='main-header'>🤖 InsightBot: Daily News Simplified</h1>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle'>Your intelligent dashboard to summarize and analyze news.</p>", unsafe_allow_html=True)

    with st.expander("📁 Summarize Your Own Data"):
        uploaded_file = st.file_uploader("Upload your JSON dataset", type="json")
        if uploaded_file:
            summarizer = load_summarizer()
            st.session_state.user_processed_data = process_uploaded_file(uploaded_file, summarizer)

    articles_to_display = st.session_state.user_processed_data
    if not articles_to_display:
        try:
            with open('enhanced_news_scraping_results.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                articles_to_display = [article for articles_list in data.get('scraped_data', {}).values() for article in articles_list]
                for article in articles_to_display:
                    article['source_site'] = next((k for k, v in data.get('scraped_data', {}).items() if article in v), "Unknown")
        except FileNotFoundError:
            st.info("Default data not found. Please upload a file or ask an admin to run a scrape.")
            return
        except json.JSONDecodeError:
            st.warning("Default data file is corrupted. Please upload a file or ask an admin to run a scrape.")
            return

    if articles_to_display:
        df = pd.DataFrame(articles_to_display)
        # Ensure 'summary' and 'category' exist
        if 'summary' not in df.columns:
            st.warning("Data needs to be processed. Please upload a file and click 'Process'.")
            return
        
        st.header("🔍 Filter & View Articles")
        # Filters and display logic from standalone app
        col1, col2 = st.columns(2)
        with col1:
            languages = ['All'] + sorted(df['language'].unique().tolist())
            lang_choice = st.selectbox("Filter by Language:", languages)
        with col2:
            categories = ['All'] + sorted(df['category'].unique().tolist())
            cat_choice = st.selectbox("Filter by Category:", categories)

        filtered_df = df.copy()
        if lang_choice != 'All': filtered_df = filtered_df[filtered_df['language'] == lang_choice]
        if cat_choice != 'All': filtered_df = filtered_df[filtered_df['category'] == cat_choice]

        if not filtered_df.empty:
            for _, row in filtered_df.iterrows():
                st.markdown(f"### {row.get('title', 'No Title')}")
                st.markdown(f"*Source:* `{row.get('source_site', 'N/A')}` | *Language:* `{row.get('language', 'N/A')}`")
                with st.expander(f"**{row.get('category', 'General')}** - Read AI-Generated Summary"):
                    st.markdown(f"<div class='summary-box'>{row.get('summary', 'No summary available.')}</div>", unsafe_allow_html=True)
                if row.get('url'): st.markdown(f"[📖 Read Full Article]({row.get('url')})")
                st.markdown("---")
        else:
            st.info("No articles match your filters.")

def render_admin_panel():
    """Renders the admin control panel."""
    st.markdown("<h1 class='main-header'>⚙️ InsightBot Admin Panel</h1>", unsafe_allow_html=True)

    st.subheader("📊 Scraper Status")
    try:
        with open('enhanced_news_scraping_results.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            summary = data.get('scraping_summary', {})
            col1, col2, col3 = st.columns(3)
            col1.metric("Successful Scrapes", summary.get('successful_sites', 'N/A'))
            col2.metric("Failed Scrapes", summary.get('failed_sites', 'N/A'))
            col3.metric("Total Articles", summary.get('total_articles_scraped', 'N/A'))
            with st.expander("View Failed Sites"):
                st.json(summary.get('failed_site_list', []))
    except FileNotFoundError:
        st.warning("Scraper has not been run yet. Click below to start.")
    except Exception as e:
        st.error(f"Could not read scrape data: {e}")

    st.subheader("🕹️ Scraper Control")
    if st.button("🚀 Run Web Scraper", help="This will run the index.py script."):
        with st.spinner("Scraping in progress... This may take several minutes."):
            try:
                process = subprocess.run([f"{sys.executable}", "index.py"], capture_output=True, text=True, check=True)
                st.success("Scraper finished successfully!")
                st.code(process.stdout)
            except subprocess.CalledProcessError as e:
                st.error("Scraper failed to run.")
                st.code(e.stderr)
            except FileNotFoundError:
                st.error("`index.py` not found in the same directory.")

    st.subheader("🗂️ Data Management")
    try:
        with open('enhanced_news_scraping_results.json', "rb") as fp:
            st.download_button(label="📥 Download JSON Data", data=fp, file_name="scraped_data.json", mime="application/json")
    except FileNotFoundError:
        st.info("No data file to download.")

    st.subheader("👥 User Management (Admin Approval)")
    if st.session_state.pending_users:
        st.write("The following users are awaiting approval:")
        for username, info in st.session_state.pending_users.items():
            col1, col2 = st.columns([3, 1])
            col1.text(f"Username: {username}")
            if col2.button("Approve", key=f"approve_{username}"):
                st.session_state.users[username] = {"password": info["password"], "role": "user"}
                del st.session_state.pending_users[username]
                st.success(f"User '{username}' approved!")
                st.rerun()
    else:
        st.info("No pending user registrations.")

def render_login_page():
    """Renders the login and registration forms."""
    st.markdown("<h1 class='main-header'>Welcome to InsightBot</h1>", unsafe_allow_html=True)
    
    choice = st.radio("Select Action", ["Login", "Register"], horizontal=True)

    if choice == "Login":
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")
            if submitted:
                role = st.session_state.users.get(username, {}).get("password") == password
                if role:
                    st.session_state.logged_in = True
                    st.session_state.username = username
                    st.session_state.role = st.session_state.users[username]["role"]
                    st.success("Logged in successfully!")
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
    
    elif choice == "Register":
        with st.form("register_form"):
            username = st.text_input("Choose a Username")
            password = st.text_input("Choose a Password", type="password")
            submitted = st.form_submit_button("Register")
            if submitted:
                if not username or not password:
                    st.warning("Please enter a username and password.")
                elif username in st.session_state.users or username in st.session_state.pending_users:
                    st.error("Username already exists or is pending approval.")
                else:
                    st.session_state.pending_users[username] = {"password": password}
                    st.success("Registration successful! Your account is pending admin approval.")


# --- Main Application Logic ---
def main():
    initialize_session_state()

    if not st.session_state.logged_in:
        render_login_page()
    else:
        st.sidebar.title(f"Welcome, {st.session_state.username}!")
        st.sidebar.markdown(f"**Role:** `{st.session_state.role}`")
        if st.sidebar.button("Logout"):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.role = ""
            st.session_state.user_processed_data = None
            st.rerun()
        
        if st.session_state.role == 'admin':
            render_admin_panel()
        else: # 'user' role
            render_user_dashboard()

if __name__ == "__main__":
    main()
