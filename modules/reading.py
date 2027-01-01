# ==========================================
# READING SCHEDULE MODULE
# ==========================================

import streamlit as st
import pandas as pd
from datetime import date
from database import get_connection


def init_reading_tables():
    """Create reading tables if they do not already exist."""
    conn = get_connection()
    try:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS reading_books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT,
            total_pages INTEGER NOT NULL,
            start_date TEXT,
            target_date TEXT,
            status TEXT DEFAULT 'Not Started'
        );

        CREATE TABLE IF NOT EXISTS reading_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            session_date TEXT NOT NULL,
            pages_read INTEGER NOT NULL,
            minutes_read INTEGER DEFAULT 0,
            notes TEXT,
            FOREIGN KEY (book_id) REFERENCES reading_books(id)
        );
        """)
        conn.commit()
    finally:
        conn.close()


def get_books():
    conn = get_connection()
    try:
        return pd.read_sql_query("""
            SELECT b.*,
                   COALESCE(SUM(s.pages_read), 0) AS pages_completed,
                   COALESCE(SUM(s.minutes_read), 0) AS minutes_completed
            FROM reading_books b
            LEFT JOIN reading_sessions s ON s.book_id = b.id
            GROUP BY b.id
            ORDER BY b.id DESC
        """, conn)
    finally:
        conn.close()


def add_book(title, author, total_pages, start_date, target_date):
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO reading_books
            (title, author, total_pages, start_date, target_date, status)
            VALUES (?, ?, ?, ?, ?, 'Not Started')
        """, (
            title.strip(),
            author.strip() or None,
            int(total_pages),
            start_date.isoformat() if start_date else None,
            target_date.isoformat() if target_date else None
        ))
        conn.commit()
    finally:
        conn.close()


def add_reading_session(book_id, session_date, pages_read, minutes_read, notes):
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO reading_sessions
            (book_id, session_date, pages_read, minutes_read, notes)
            VALUES (?, ?, ?, ?, ?)
        """, (
            int(book_id),
            session_date.isoformat(),
            int(pages_read),
            int(minutes_read),
            notes.strip() or None
        ))

        book = conn.execute(
            "SELECT total_pages FROM reading_books WHERE id = ?",
            (int(book_id),)
        ).fetchone()

        total_read = conn.execute(
            "SELECT COALESCE(SUM(pages_read), 0) FROM reading_sessions WHERE book_id = ?",
            (int(book_id),)
        ).fetchone()[0]

        if total_read >= book["total_pages"]:
            status = "Completed"
        else:
            status = "In Progress"

        conn.execute(
            "UPDATE reading_books SET status = ? WHERE id = ?",
            (status, int(book_id))
        )
        conn.commit()
    finally:
        conn.close()


def show_reading():
    init_reading_tables()

    st.header("📚 Reading Schedule")
    st.write("Manage your books, daily reading targets and reading progress.")

    books = get_books()

    tab1, tab2, tab3, tab4 = st.tabs([
        "Add a Book", "Reading Session", "My Books", "Reports"
    ])

    with tab1:
        st.subheader("Register a Book")
        with st.form("add_reading_book", clear_on_submit=True):
            title = st.text_input("Book title")
            author = st.text_input("Author")
            total_pages = st.number_input("Total number of pages", min_value=1, step=1)
            start_date = st.date_input("Start date", value=date.today())
            target_date = st.date_input("Target completion date", value=date.today())
            submitted = st.form_submit_button("Save Book")

            if submitted:
                if not title.strip():
                    st.error("Please enter the book title.")
                elif target_date < start_date:
                    st.error("Target completion date cannot be before the start date.")
                else:
                    add_book(title, author, total_pages, start_date, target_date)
                    st.success("Book registered successfully!")
                    st.rerun()

    with tab2:
        st.subheader("Record a Reading Session")
        if books.empty:
            st.info("Register a book before recording a reading session.")
        else:
            choices = {
                f'{row["title"]} (ID: {row["id"]})': int(row["id"])
                for _, row in books.iterrows()
            }
            with st.form("reading_session", clear_on_submit=True):
                selected = st.selectbox("Select book", list(choices.keys()))
                session_date = st.date_input("Reading date", value=date.today())
                pages_read = st.number_input("Pages read", min_value=1, step=1)
                minutes_read = st.number_input("Minutes spent reading", min_value=0, step=5)
                notes = st.text_area("Notes / key takeaways")
                submitted = st.form_submit_button("Save Reading Session")

                if submitted:
                    book_id = choices[selected]
                    book_row = books.loc[books["id"] == book_id].iloc[0]
                    remaining = max(
                        0, int(book_row["total_pages"] - book_row["pages_completed"])
                    )
                    if pages_read > remaining:
                        st.error(f"You have only {remaining} pages remaining in this book.")
                    else:
                        add_reading_session(
                            book_id, session_date, pages_read, minutes_read, notes
                        )
                        st.success("Reading session saved!")
                        st.rerun()

    with tab3:
        st.subheader("My Reading List")
        if books.empty:
            st.info("No books registered yet.")
        else:
            display = books.copy()
            display["Progress (%)"] = (
                display["pages_completed"] / display["total_pages"] * 100
            ).clip(upper=100).round(1)
            display["Pages remaining"] = (
                display["total_pages"] - display["pages_completed"]
            ).clip(lower=0)
            display = display.rename(columns={
                "title": "Book",
                "author": "Author",
                "total_pages": "Total pages",
                "pages_completed": "Pages read",
                "start_date": "Start date",
                "target_date": "Target date",
                "status": "Status"
            })
            columns = [
                "Book", "Author", "Total pages", "Pages read",
                "Pages remaining", "Progress (%)", "Start date",
                "Target date", "Status"
            ]
            st.dataframe(display[columns], use_container_width=True, hide_index=True)

            st.markdown("### Individual book progress")
            for _, row in books.iterrows():
                total = int(row["total_pages"])
                completed = min(int(row["pages_completed"]), total)
                percentage = completed / total if total else 0
                st.write(f'**{row["title"]}** — {completed}/{total} pages')
                st.progress(percentage)

    with tab4:
        st.subheader("Reading Reports")
        if books.empty:
            st.info("Your reading reports will appear after you register books.")
        else:
            total_books = len(books)
            completed_books = int((books["status"] == "Completed").sum())
            total_pages_read = int(books["pages_completed"].sum())
            total_minutes = int(books["minutes_completed"].sum())

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Books registered", total_books)
            c2.metric("Books completed", completed_books)
            c3.metric("Pages read", total_pages_read)
            c4.metric("Hours reading", round(total_minutes / 60, 1))

            conn = get_connection()
            try:
                history = pd.read_sql_query("""
                    SELECT s.session_date AS Date,
                           b.title AS Book,
                           s.pages_read AS Pages,
                           s.minutes_read AS Minutes,
                           s.notes AS Notes
                    FROM reading_sessions s
                    JOIN reading_books b ON b.id = s.book_id
                    ORDER BY s.session_date DESC, s.id DESC
                """, conn)
            finally:
                conn.close()

            st.markdown("### Reading history")
            if history.empty:
                st.info("No reading sessions recorded yet.")
            else:
                st.dataframe(history, use_container_width=True, hide_index=True)

            st.markdown("### Daily reading target")
            daily_target = st.number_input(
                "Your target pages per day", min_value=1, value=10, step=1
            )
            st.caption(
                f"Your daily goal is {daily_target} pages. Record a reading session "
                "each day to monitor your progress toward this target."
            )
