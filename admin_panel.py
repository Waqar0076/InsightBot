import streamlit as st
import json
import pandas as pd
import time
from datetime import datetime
import subprocess

# --- Page Configuration ---
st.set_page_config(
    page_title="InsightBot Admin Panel",
    page_icon="⚙️",
    layout="wide"
)

# --- Mock Database for Users ---
# In a real application, this would be a proper database (e.g., SQLite, PostgreSQL).
if 'users' not in st.session_state:
    st.session_state.users = {
        "admin": {"password": "admin", "role": "admin"},
        "user1": {"password": "password1", "role": "user"}
    }
if 'pending_users' not in st.session_state:
    st.session_state.pending_users = {
        "new_user_1": {"password": "new_password_1"},
        "new_user_2": {"password": "new_password_2"}
    }

# --- Helper Functions ---
def load_data(filepath='enhanced_news_scraping_results.json'):
    """Loads the scraped data from the JSON file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        st.error(f"Error: The data file '{filepath}' was not found. Please run the scraper first.")
        return None
    except json.JSONDecodeError:
        st.error(f"Error: Could not decode JSON from '{filepath}'. The file might be corrupted.")
        return None

def check_login(username, password):
    """Validates user credentials."""
    user = st.session_state.users.get(username)
    if user and user["password"] == password and user["role"] == "admin":
        return True
    return False

# --- UI Sections ---
def show_dashboard(data):
    """Displays the main dashboard with summary statistics."""
    st.subheader("📊 Scraper Performance Dashboard")
    
    if not data or 'scraping_summary' not in data:
        st.warning("No summary data available. Please run a scrape.")
        return

    summary = data['scraping_summary']
    scraped_data = data.get('scraped_data', {})
    
    # Key Metrics
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Sites Attempted", summary.get('total_sites_attempted', 0))
    col2.metric("Sites Successful", summary.get('successful_sites', 0), delta=f"{summary.get('successful_sites', 0) - summary.get('failed_sites', 0)} vs Failed")
    col3.metric("Articles Scraped", summary.get('total_articles_scraped', 0))
    
    try:
        last_run_time = datetime.fromisoformat(summary.get('scraping_timestamp')).strftime('%Y-%m-%d %H:%M:%S')
        col4.metric("Last Scrape Run", last_run_time)
    except (ValueError, TypeError):
        col4.metric("Last Scrape Run", "N/A")


    st.markdown("---")

    # Detailed Views
    col1, col2 = st.columns(2)

    with col1:
        st.write("📈 **Articles per Source**")
        if scraped_data:
            source_counts = {source: len(articles) for source, articles in scraped_data.items()}
            df_source = pd.DataFrame(list(source_counts.items()), columns=['Source', 'Article Count'])
            st.bar_chart(df_source.set_index('Source'))
        else:
            st.info("No articles were scraped in the last run.")

    with col2:
        st.write("❌ **Failed Sites**")
        failed_sites = summary.get('failed_site_list', [])
        if failed_sites:
            df_failed = pd.DataFrame(failed_sites, columns=["Failed Site Domain"])
            st.dataframe(df_failed, use_container_width=True, hide_index=True)
        else:
            st.success("No sites failed during the last scrape!")


def manage_scraper():
    """Provides controls to manage and monitor the web scraper."""
    st.subheader("⚙️ Scraper Control Center")

    st.info("This section allows you to initiate scraping tasks and manage target websites.")

    if st.button("🚀 Run New Scrape Manually", type="primary"):
        st.warning("Scraping is a long process. This is a simulation.")
        with st.spinner('Simulating scraper run... This will take about 15 seconds.'):
            # In a real application, this would trigger a background job.
            # For example: subprocess.Popen(['python', 'index.py'])
            time.sleep(15)
        st.success("✅ Simulated scraper run complete! Refresh the Dashboard to see updated stats.")
        st.balloons()
    
    st.markdown("---")
    
    st.write("🔧 **Manage Target Websites**")
    
    # This would read from a config file in a real app. We'll simulate it.
    # We can infer the list from the JSON file for viewing purposes.
    data = load_data()
    if data:
        successful_sites = list(data.get('scraped_data', {}).keys())
        failed_sites = data.get('scraping_summary', {}).get('failed_site_list', [])
        all_sites = sorted(list(set(successful_sites + failed_sites)))
        
        with st.expander("View current list of target websites"):
            st.dataframe(pd.DataFrame(all_sites, columns=["Website Domain"]), use_container_width=True, hide_index=True)

    with st.form("add_website_form"):
        st.write("Add a new website to the scraper configuration (Simulation):")
        new_url = st.text_input("Website Base URL (e.g., https://www.example.com)")
        submitted = st.form_submit_button("Add Website")
        if submitted and new_url:
            # In a real app, this would update a configuration file.
            st.success(f"'{new_url}' has been added to the configuration for the next scrape run.")


def manage_data():
    """Allows viewing and downloading of the scraped data."""
    st.subheader("🗂️ Data Management")
    data = load_data()
    if not data:
        return
        
    scraped_articles = []
    for source, articles_list in data.get('scraped_data', {}).items():
        for article in articles_list:
            article['source_site'] = source
            scraped_articles.append(article)

    if not scraped_articles:
        st.info("No articles available to display.")
        return

    df_articles = pd.DataFrame(scraped_articles)
    
    st.write(f"Displaying **{len(df_articles)}** scraped articles.")
    
    # Data viewer
    st.dataframe(df_articles, use_container_width=True)

    # Download buttons
    st.markdown("---")
    st.write("**Download Full Dataset**")
    
    # JSON Download
    json_data = json.dumps(data, indent=2, ensure_ascii=False)
    st.download_button(
        label="📥 Download as JSON",
        data=json_data,
        file_name="scraped_news_data.json",
        mime="application/json"
    )

    # CSV Download
    csv_data = df_articles.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📄 Download as CSV",
        data=csv_data,
        file_name="scraped_news_data.csv",
        mime="text/csv",
    )

def manage_users():
    """Handles user registration approvals and management."""
    st.subheader("👥 User Management")

    st.write("**Pending Registrations**")
    if not st.session_state.pending_users:
        st.info("No new users are awaiting approval.")
    else:
        for username, info in list(st.session_state.pending_users.items()):
            col1, col2, col3 = st.columns([2, 1, 1])
            col1.text(f"Username: {username}")
            if col2.button("✅ Approve", key=f"approve_{username}"):
                st.session_state.users[username] = {"password": info["password"], "role": "user"}
                del st.session_state.pending_users[username]
                st.success(f"User '{username}' approved.")
                st.rerun()
            if col3.button("❌ Deny", key=f"deny_{username}"):
                del st.session_state.pending_users[username]
                st.warning(f"User '{username}' denied.")
                st.rerun()

    st.markdown("---")
    st.write("**Registered Users**")
    
    users_list = []
    for username, info in st.session_state.users.items():
        users_list.append({"Username": username, "Role": info['role']})

    df_users = pd.DataFrame(users_list)
    st.dataframe(df_users, use_container_width=True, hide_index=True)

# --- Main App Logic ---
st.title("⚙️ InsightBot Admin Panel")

# Login Screen
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.header("Admin Login")
    username = st.text_input("Username", value="admin")
    password = st.text_input("Password", type="password", value="admin")
    if st.button("Login"):
        if check_login(username, password):
            st.session_state.logged_in = True
            st.success("Logged in successfully!")
            time.sleep(1)
            st.rerun()
        else:
            st.error("Invalid username or password.")
else:
    # --- Main Admin Interface ---
    
    # Sidebar Navigation
    st.sidebar.header("Navigation")
    page = st.sidebar.radio(
        "Go to",
        ("Dashboard", "Scraper Control", "Data Management", "User Management")
    )
    
    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.rerun()

    # Load data once
    data = load_data()

    # Page routing
    if page == "Dashboard":
        show_dashboard(data)
    elif page == "Scraper Control":
        manage_scraper()
    elif page == "Data Management":
        manage_data()
    elif page == "User Management":
        manage_users()
