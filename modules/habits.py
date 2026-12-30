
# ==========================================
# LIFE & FARM MANAGEMENT TRACKER
# DAILY HABITS MODULE
# ==========================================

# INPUT: Import libraries and database connection
import streamlit as st
import pandas as pd
from datetime import date

from database import get_connection


# PROCESSING: Retrieve all active habits
def get_habits():

    conn = get_connection()

    try:
        query = """
            SELECT id, habit_name, target_frequency
            FROM habits
            WHERE active = 1
            ORDER BY habit_name
        """

        habits = pd.read_sql_query(query, conn)

        return habits

    finally:
        conn.close()


# Add a new habit
def add_habit(habit_name, frequency):

    conn = get_connection()

    try:
        conn.execute(
            """
            INSERT INTO habits (habit_name, target_frequency)
            VALUES (?, ?)
            """,
            (habit_name, frequency)
        )

        conn.commit()

    finally:
        conn.close()


# Retrieve completion status for a particular date
def get_habit_status(habit_id, selected_date):

    conn = get_connection()

    try:
        result = conn.execute(
            """
            SELECT completed
            FROM habit_logs
            WHERE habit_id = ? AND log_date = ?
            """,
            (habit_id, selected_date)
        ).fetchone()

        if result is None:
            return False

        return bool(result["completed"])

    finally:
        conn.close()


# Save or update a habit completion record
def save_habit_log(habit_id, selected_date, completed):

    conn = get_connection()

    try:
        conn.execute(
            """
            INSERT INTO habit_logs
                (habit_id, log_date, completed)
            VALUES (?, ?, ?)

            ON CONFLICT(habit_id, log_date)
            DO UPDATE SET completed = excluded.completed
            """,
            (habit_id, selected_date, int(completed))
        )

        conn.commit()

    finally:
        conn.close()


# Retrieve habit history
def get_habit_history():

    conn = get_connection()

    try:
        query = """
            SELECT
                habits.habit_name,
                habit_logs.log_date,
                habit_logs.completed,
                habit_logs.notes
            FROM habit_logs
            JOIN habits
                ON habits.id = habit_logs.habit_id
            ORDER BY habit_logs.log_date DESC
        """

        history = pd.read_sql_query(query, conn)

        return history

    finally:
        conn.close()


# OUTPUT: Display the Daily Habits page
def show_habits():

    st.title("📅 Daily Habits Tracker")

    st.write(
        "Create your daily routines and monitor "
        "your progress over time."
    )

    st.divider()

    # Select the date for habit tracking
    selected_date = st.date_input(
        "Select tracking date",
        value=date.today()
    )

    selected_date = selected_date.isoformat()

    # --------------------------------------
    # SECTION 1: ADD A NEW HABIT
    # --------------------------------------

    st.subheader("➕ Add a New Habit")

    with st.form("add_habit_form"):

        habit_name = st.text_input(
            "Habit name",
            placeholder="Example: Read for 30 minutes"
        )

        frequency = st.selectbox(
            "Frequency",
            ["Daily", "Weekdays", "Weekly"]
        )

        submitted = st.form_submit_button(
            "Add Habit"
        )

        if submitted:

            if habit_name.strip():

                add_habit(
                    habit_name.strip(),
                    frequency
                )

                st.success("Habit added successfully!")

                st.rerun()

            else:
                st.error("Please enter a habit name.")

    st.divider()

    # --------------------------------------
    # SECTION 2: DAILY HABIT CHECK-IN
    # --------------------------------------

    st.subheader("✅ Daily Check-in")

    habits = get_habits()

    if habits.empty:

        st.info(
            "You have not added any habits yet. "
            "Use the form above to create your first habit."
        )

    else:

        completed_count = 0

        for _, habit in habits.iterrows():

            habit_id = int(habit["id"])
            habit_name = habit["habit_name"]
            frequency = habit["target_frequency"]

            current_status = get_habit_status(
                habit_id,
                selected_date
            )

            if current_status:
                completed_count += 1

            # Give each habit its own form
            with st.form(f"habit_form_{habit_id}"):

                col1, col2 = st.columns([3, 1])

                with col1:

                    st.write(f"**{habit_name}**")

                    st.caption(f"Frequency: {frequency}")

                    completed = st.checkbox(
                        "Completed",
                        value=current_status,
                        key=f"habit_{habit_id}_{selected_date}"
                    )

                with col2:

                    save_button = st.form_submit_button(
                        "Save"
                    )

                if save_button:

                    save_habit_log(
                        habit_id,
                        selected_date,
                        completed
                    )

                    st.success(
                        f"Saved: {habit_name}"
                    )

                    st.rerun()

        # ----------------------------------
        # SECTION 3: DAILY PROGRESS
        # ----------------------------------

        # Refresh statuses from the database
        habits = get_habits()

        completed_count = 0

        for _, habit in habits.iterrows():

            if get_habit_status(
                int(habit["id"]),
                selected_date
            ):
                completed_count += 1

        total_habits = len(habits)

        percentage = (
            completed_count / total_habits * 100
            if total_habits > 0
            else 0
        )

        st.divider()

        st.subheader("📊 Daily Progress")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Habits",
            total_habits
        )

        col2.metric(
            "Completed",
            completed_count
        )

        col3.metric(
            "Completion",
            f"{percentage:.1f}%"
        )

        st.progress(percentage / 100)

    # --------------------------------------
    # SECTION 4: HABIT HISTORY
    # --------------------------------------

    st.divider()

    st.subheader("📖 Habit History")

    history = get_habit_history()

    if history.empty:

        st.info("No habit history has been recorded yet.")

    else:

        history["Status"] = history["completed"].map(
            {1: "Completed", 0: "Not completed"}
        )

        history = history.rename(
            columns={
                "habit_name": "Habit",
                "log_date": "Date"
            }
        )

        st.dataframe(
            history[["Habit", "Date", "Status"]],
            use_container_width=True,
            hide_index=True
        )
