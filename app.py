
# ==========================================
# LIFE & FARM MANAGEMENT TRACKER
# Main Application
# ==========================================

# INPUT: Import the required libraries
import streamlit as st
from database import init_db
from modules.habits import show_habits
from modules.finance import show_finance
from modules.fuel import show_fuel

# Initialise the database when the application starts
init_db()

# PROCESSING: Configure the application page
st.set_page_config(
    page_title="Life & Farm Management Tracker",
    page_icon="🌱",
    layout="wide"
)

# Display application title
st.title("🌱 Life & Farm Management Tracker")

st.write(
    "Welcome! Manage your daily activities, finances "
    "and farm operations from one dashboard."
)

st.divider()

# Create navigation menu
st.sidebar.title("Navigation")

menu = st.sidebar.radio(
    "Choose a section:",
    [
        "Dashboard",
        "Daily Habits",
        "Finance",
        "Fuel Usage",
        "Rabbit Inventory",
        "Chicken Inventory",
        "Reading Schedule"
    ]
)

# OUTPUT: Display selected section

if menu == "Dashboard":

    st.header("📊 Main Dashboard")

    st.info("Welcome to your Life & Farm Management Tracker.")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Daily Habits", "0", "Activities completed")

    with col2:
        st.metric("Finance", "$0.00", "USD balance")

    with col3:
        st.metric("Farm Inventory", "0", "Animals recorded")

    st.subheader("Your Management Modules")

    st.write("Use the navigation menu on the left to access:")

    st.markdown("""
    - 📅 Daily Habits
    - 💰 Finance
    - ⛽ Fuel Usage
    - 🐇 Rabbit Inventory
    - 🐔 Chicken Inventory
    - 📚 Reading Schedule
    """)

elif menu == "Daily Habits":
    show_habits()

elif menu == "Finance":
    show_finance()

elif menu == "Fuel Usage":
    show_fuel()
    
elif menu == "Rabbit Inventory":
    st.header("🐇 Rabbit Inventory")
    st.info("We will build the rabbit management system here.")

elif menu == "Chicken Inventory":
    st.header("🐔 Chicken Inventory")
    st.info("We will build the chicken management system here.")

elif menu == "Reading Schedule":
    st.header("📚 Reading Schedule")
    st.info("We will build the reading tracker here.")

# Application footer
st.divider()
st.caption("Life & Farm Management Tracker | Version 1.0")
