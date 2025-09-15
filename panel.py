import streamlit as st

# Simulated user data (in real-world apps, this would be fetched from a database)
users = {
    "admin": {"password": "admin_pass", "role": "admin"},
    "superadmin": {"password": "superadmin_pass", "role": "superadmin"},
    "client": {"password": "client_pass", "role": "client"}
}

# Helper function to check credentials
def check_credentials(username, password):
    if username in users and users[username]["password"] == password:
        return users[username]["role"]
    return None

# Streamlit UI for login
st.title("Admin Panel")

# User input for login
username = st.text_input("Username")
password = st.text_input("Password", type="password")

if st.button("Login"):
    role = check_credentials(username, password)
    
    if role:
        st.session_state.logged_in = True
        st.session_state.role = role
        st.success(f"Welcome {role}!")
        
        # Displaying different content based on role
        if role == "superadmin":
            st.write("Superadmin Dashboard")
            # Add superadmin-specific controls here
        elif role == "admin":
            st.write("Admin Dashboard")
            # Add admin-specific controls here
        elif role == "client":
            st.write("Client Dashboard")
            # Add client-specific controls here
    else:
        st.error("Invalid credentials")

# Access restriction for non-logged-in users
if "logged_in" not in st.session_state or not st.session_state.logged_in:
    st.warning("Please log in to access the panel.")
