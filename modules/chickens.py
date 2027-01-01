# ==========================================
# CHICKEN INVENTORY MANAGEMENT
# Life & Farm Management Tracker
# ==========================================

import sqlite3
from datetime import date
import pandas as pd
import streamlit as st

from database import get_connection


# ------------------------------------------
# DATABASE: Create chicken-specific tables
# ------------------------------------------

def init_chicken_tables():
    """Create chicken tables without changing existing rabbit or other data."""
    conn = get_connection()

    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS chickens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chicken_code TEXT UNIQUE,
                chicken_name TEXT,
                breed TEXT NOT NULL,
                sex TEXT NOT NULL,
                hatch_date TEXT,
                acquired_date TEXT NOT NULL,
                source TEXT,
                weight_kg REAL,
                purchase_price REAL DEFAULT 0,
                currency TEXT DEFAULT 'USD',
                status TEXT DEFAULT 'Active',
                notes TEXT
            );

            CREATE TABLE IF NOT EXISTS chicken_weight_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chicken_id INTEGER NOT NULL,
                weighing_date TEXT NOT NULL,
                weight_kg REAL NOT NULL CHECK(weight_kg > 0),
                notes TEXT,
                FOREIGN KEY (chicken_id) REFERENCES chickens(id)
            );

            CREATE TABLE IF NOT EXISTS chicken_mortality (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chicken_id INTEGER NOT NULL,
                death_date TEXT NOT NULL,
                cause_of_death TEXT NOT NULL,
                notes TEXT,
                FOREIGN KEY (chicken_id) REFERENCES chickens(id)
            );

            CREATE TABLE IF NOT EXISTS chicken_sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chicken_id INTEGER NOT NULL,
                sale_date TEXT NOT NULL,
                sale_price REAL NOT NULL CHECK(sale_price >= 0),
                currency TEXT NOT NULL CHECK(currency IN ('USD', 'ZWG')),
                buyer TEXT,
                notes TEXT,
                FOREIGN KEY (chicken_id) REFERENCES chickens(id)
            );

            CREATE TABLE IF NOT EXISTS chicken_expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                expense_date TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                amount REAL NOT NULL CHECK(amount > 0),
                currency TEXT NOT NULL CHECK(currency IN ('USD', 'ZWG'))
            );

            CREATE TABLE IF NOT EXISTS egg_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                record_date TEXT NOT NULL,
                eggs_collected INTEGER NOT NULL DEFAULT 0,
                eggs_broken INTEGER NOT NULL DEFAULT 0,
                eggs_sold INTEGER NOT NULL DEFAULT 0,
                notes TEXT
            );
        """)
        conn.commit()

    finally:
        conn.close()


# ------------------------------------------
# DATABASE: Helper functions
# ------------------------------------------

def format_chicken_id(chicken_id):
    return f"CHK-{int(chicken_id):04d}"


def register_chicken(
    chicken_name, breed, sex, hatch_date, acquired_date,
    source, weight_kg, purchase_price, currency, notes
):
    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            INSERT INTO chickens (
                chicken_name, breed, sex, hatch_date, acquired_date,
                source, weight_kg, purchase_price, currency, status, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?)
            """,
            (
                chicken_name.strip() or None,
                breed,
                sex,
                hatch_date.isoformat() if hatch_date else None,
                acquired_date.isoformat(),
                source,
                weight_kg if weight_kg and weight_kg > 0 else None,
                purchase_price,
                currency,
                notes
            )
        )

        chicken_id = cursor.lastrowid
        chicken_code = format_chicken_id(chicken_id)

        conn.execute(
            "UPDATE chickens SET chicken_code = ? WHERE id = ?",
            (chicken_code, chicken_id)
        )
        conn.commit()
        return chicken_code

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_chickens():
    conn = get_connection()
    try:
        return pd.read_sql_query(
            "SELECT * FROM chickens ORDER BY id DESC",
            conn
        )
    finally:
        conn.close()


def update_chicken_weight(chicken_id, weighing_date, weight_kg, notes):
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO chicken_weight_history
                (chicken_id, weighing_date, weight_kg, notes)
            VALUES (?, ?, ?, ?)
            """,
            (chicken_id, weighing_date.isoformat(), weight_kg, notes)
        )
        conn.execute(
            "UPDATE chickens SET weight_kg = ? WHERE id = ?",
            (weight_kg, chicken_id)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def record_chicken_death(chicken_id, death_date, cause, notes):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT status FROM chickens WHERE id = ?",
            (chicken_id,)
        ).fetchone()

        if row is None:
            raise ValueError("Chicken not found.")
        if row["status"] != "Active":
            raise ValueError("Only active chickens can be marked deceased.")

        conn.execute(
            """
            INSERT INTO chicken_mortality
                (chicken_id, death_date, cause_of_death, notes)
            VALUES (?, ?, ?, ?)
            """,
            (chicken_id, death_date.isoformat(), cause, notes)
        )
        conn.execute(
            "UPDATE chickens SET status = 'Deceased' WHERE id = ?",
            (chicken_id,)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def record_chicken_sale(chicken_id, sale_date, sale_price, currency, buyer, notes):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT status FROM chickens WHERE id = ?",
            (chicken_id,)
        ).fetchone()

        if row is None:
            raise ValueError("Chicken not found.")
        if row["status"] != "Active":
            raise ValueError("Only active chickens can be sold.")

        conn.execute(
            """
            INSERT INTO chicken_sales
                (chicken_id, sale_date, sale_price, currency, buyer, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                chicken_id, sale_date.isoformat(), sale_price,
                currency, buyer, notes
            )
        )
        conn.execute(
            "UPDATE chickens SET status = 'Sold' WHERE id = ?",
            (chicken_id,)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def record_egg_production(record_date, collected, broken, sold, notes):
    if broken + sold > collected:
        raise ValueError(
            "Broken eggs plus eggs sold cannot exceed eggs collected."
        )

    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO egg_records (
                record_date, eggs_collected, eggs_broken, eggs_sold, notes
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                record_date.isoformat(), collected, broken, sold, notes
            )
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def record_chicken_expense(expense_date, category, description, amount, currency):
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO chicken_expenses (
                expense_date, category, description, amount, currency
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                expense_date.isoformat(), category,
                description, amount, currency
            )
        )
        conn.commit()
    finally:
        conn.close()


def get_table(query):
    conn = get_connection()
    try:
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


# ------------------------------------------
# USER INTERFACE
# ------------------------------------------

def show_chickens():
    init_chicken_tables()

    st.header("🐔 Chicken Inventory Management")
    st.caption(
        "Manage individual birds, flock status, weights, eggs, sales and expenses."
    )

    chickens = get_chickens()

    total = len(chickens)
    active = int((chickens["status"] == "Active").sum()) if total else 0
    males = int(((chickens["sex"] == "Male") & (chickens["status"] == "Active")).sum()) if total else 0
    females = int(((chickens["sex"] == "Female") & (chickens["status"] == "Active")).sum()) if total else 0
    deceased = int((chickens["status"] == "Deceased").sum()) if total else 0
    sold = int((chickens["status"] == "Sold").sum()) if total else 0

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Registered", total)
    c2.metric("Active Birds", active)
    c3.metric("Active Males", males)
    c4.metric("Active Females", females)
    c5.metric("Deceased", deceased)

    tab_names = [
        "Register Bird", "Flock Inventory", "Weight Tracking",
        "Egg Production", "Mortality", "Chicken Sales",
        "Farm Expenses", "Reports"
    ]
    tabs = st.tabs(tab_names)

    # REGISTER BIRD
    with tabs[0]:
        st.subheader("Register an Individual Chicken")
        with st.form("register_chicken_form", clear_on_submit=True):
            a, b = st.columns(2)
            with a:
                chicken_name = st.text_input("Chicken name / nickname (optional)")
                breed = st.text_input("Breed", placeholder="e.g. Road Runner, Sasso, Boschveld")
                sex = st.selectbox("Sex", ["Unknown", "Female", "Male"])
                hatch_date = st.date_input(
                    "Hatch date (optional)", value=None, key="chicken_hatch_date"
                )
            with b:
                acquired_date = st.date_input("Date acquired", value=date.today())
                source = st.selectbox(
                    "Source",
                    ["Hatched on farm", "Purchased", "Gift", "Other"]
                )
                weight_kg = st.number_input(
                    "Current weight (kg)", min_value=0.0, value=0.0, step=0.05
                )
                purchase_price = st.number_input(
                    "Purchase price", min_value=0.0, value=0.0, step=0.5
                )
                currency = st.selectbox("Currency", ["USD", "ZWG"])
            notes = st.text_area("Notes")
            submitted = st.form_submit_button("Register Chicken")

            if submitted:
                if not breed.strip():
                    st.error("Please enter the chicken breed.")
                else:
                    code = register_chicken(
                        chicken_name, breed.strip(), sex, hatch_date,
                        acquired_date, source, weight_kg,
                        purchase_price, currency, notes
                    )
                    st.success(f"Chicken registered successfully: {code}")
                    st.rerun()

    # FLOCK INVENTORY
    with tabs[1]:
        st.subheader("Flock Inventory")
        if chickens.empty:
            st.info("No chickens registered yet.")
        else:
            display = chickens.copy()
            display["chicken_code"] = display["id"].apply(format_chicken_id)
            display = display.rename(columns={
                "chicken_code": "Chicken ID",
                "chicken_name": "Name",
                "breed": "Breed",
                "sex": "Sex",
                "hatch_date": "Hatch Date",
                "acquired_date": "Date Acquired",
                "source": "Source",
                "weight_kg": "Weight (kg)",
                "purchase_price": "Purchase Price",
                "currency": "Currency",
                "status": "Status",
                "notes": "Notes"
            })
            columns = [
                "Chicken ID", "Name", "Breed", "Sex", "Hatch Date",
                "Date Acquired", "Source", "Weight (kg)",
                "Purchase Price", "Currency", "Status", "Notes"
            ]
            st.dataframe(
                display[columns],
                use_container_width=True,
                hide_index=True
            )
            status_filter = st.selectbox(
                "Filter by status", ["All", "Active", "Sold", "Deceased"],
                key="chicken_status_filter"
            )
            filtered = display if status_filter == "All" else display[
                display["Status"] == status_filter
            ]
            st.caption(f"Showing {len(filtered)} record(s).")

    # WEIGHT TRACKING
    with tabs[2]:
        st.subheader("Record Chicken Weight")
        active_birds = chickens[chickens["status"] == "Active"] if total else chickens
        if active_birds.empty:
            st.info("Register an active chicken before recording weight.")
        else:
            options = {
                f"{format_chicken_id(row['id'])} - {row['chicken_name'] or 'Unnamed'}": int(row["id"])
                for _, row in active_birds.iterrows()
            }
            with st.form("chicken_weight_form"):
                selected = st.selectbox("Select chicken", list(options.keys()))
                weighing_date = st.date_input("Weighing date", value=date.today())
                weight = st.number_input("Weight (kg)", min_value=0.01, step=0.05)
                weight_notes = st.text_area("Notes", key="chicken_weight_notes")
                save_weight = st.form_submit_button("Save Weight")
                if save_weight:
                    update_chicken_weight(
                        options[selected], weighing_date, weight, weight_notes
                    )
                    st.success("Chicken weight saved.")
                    st.rerun()

        history = get_table("""
            SELECT w.weighing_date, c.id AS chicken_id, c.chicken_name,
                   w.weight_kg, w.notes
            FROM chicken_weight_history w
            JOIN chickens c ON c.id = w.chicken_id
            ORDER BY w.weighing_date DESC, w.id DESC
        """)
        st.subheader("Weight History")
        if history.empty:
            st.info("No weight records yet.")
        else:
            history["Chicken ID"] = history["chicken_id"].apply(format_chicken_id)
            st.dataframe(
                history[["Chicken ID", "chicken_name", "weighing_date", "weight_kg", "notes"]]
                .rename(columns={
                    "chicken_name": "Name", "weighing_date": "Date",
                    "weight_kg": "Weight (kg)", "notes": "Notes"
                }),
                use_container_width=True, hide_index=True
            )

    # EGG PRODUCTION
    with tabs[3]:
        st.subheader("Daily Egg Production")
        with st.form("egg_production_form", clear_on_submit=True):
            egg_date = st.date_input("Production date", value=date.today())
            a, b, c = st.columns(3)
            collected = a.number_input("Eggs collected", min_value=0, step=1)
            broken = b.number_input("Eggs broken", min_value=0, step=1)
            egg_sold = c.number_input("Eggs sold", min_value=0, step=1)
            egg_notes = st.text_area("Notes", key="egg_notes")
            save_eggs = st.form_submit_button("Save Egg Record")
            if save_eggs:
                try:
                    record_egg_production(
                        egg_date, int(collected), int(broken), int(egg_sold), egg_notes
                    )
                    st.success("Egg production record saved.")
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))

        eggs = get_table("""
            SELECT record_date, eggs_collected, eggs_broken, eggs_sold, notes
            FROM egg_records ORDER BY record_date DESC, id DESC
        """)
        if eggs.empty:
            st.info("No egg production records yet.")
        else:
            eggs["Eggs Remaining"] = (
                eggs["eggs_collected"] - eggs["eggs_broken"] - eggs["eggs_sold"]
            )
            st.dataframe(eggs, use_container_width=True, hide_index=True)

    # MORTALITY
    with tabs[4]:
        st.subheader("Record Chicken Mortality")
        active_birds = chickens[chickens["status"] == "Active"] if total else chickens
        if active_birds.empty:
            st.info("No active chickens available.")
        else:
            options = {
                f"{format_chicken_id(row['id'])} - {row['chicken_name'] or 'Unnamed'}": int(row["id"])
                for _, row in active_birds.iterrows()
            }
            with st.form("chicken_mortality_form"):
                selected = st.selectbox("Select deceased chicken", list(options.keys()))
                death_date = st.date_input("Date of death", value=date.today())
                cause = st.selectbox(
                    "Cause of death",
                    ["Disease", "Predator attack", "Injury", "Old age",
                     "Birthing / laying complication", "Unknown", "Other"]
                )
                death_notes = st.text_area("Additional notes", key="chicken_death_notes")
                save_death = st.form_submit_button("Record Death")
                if save_death:
                    record_chicken_death(
                        options[selected], death_date, cause, death_notes
                    )
                    st.success(f"{selected} marked as deceased.")
                    st.rerun()

        mortality = get_table("""
            SELECT c.id AS chicken_id, c.chicken_name, c.breed, c.sex,
                   m.death_date, m.cause_of_death, m.notes
            FROM chicken_mortality m
            JOIN chickens c ON c.id = m.chicken_id
            ORDER BY m.death_date DESC
        """)
        st.subheader("Mortality History")
        if mortality.empty:
            st.info("No mortality records yet.")
        else:
            mortality["Chicken ID"] = mortality["chicken_id"].apply(format_chicken_id)
            st.dataframe(
                mortality[["Chicken ID", "chicken_name", "breed", "sex",
                            "death_date", "cause_of_death", "notes"]]
                .rename(columns={
                    "chicken_name": "Name", "death_date": "Death Date",
                    "cause_of_death": "Cause", "notes": "Notes"
                }),
                use_container_width=True, hide_index=True
            )

    # CHICKEN SALES
    with tabs[5]:
        st.subheader("Record Sale of an Individual Chicken")
        active_birds = chickens[chickens["status"] == "Active"] if total else chickens
        if active_birds.empty:
            st.info("No active chickens available for sale.")
        else:
            options = {
                f"{format_chicken_id(row['id'])} - {row['chicken_name'] or 'Unnamed'}": int(row["id"])
                for _, row in active_birds.iterrows()
            }
            with st.form("chicken_sale_form"):
                selected = st.selectbox("Select chicken sold", list(options.keys()))
                sale_date = st.date_input("Sale date", value=date.today())
                sale_price = st.number_input("Sale price", min_value=0.0, step=0.5)
                sale_currency = st.selectbox("Sale currency", ["USD", "ZWG"])
                buyer = st.text_input("Buyer (optional)")
                sale_notes = st.text_area("Notes", key="chicken_sale_notes")
                save_sale = st.form_submit_button("Record Chicken Sale")
                if save_sale:
                    record_chicken_sale(
                        options[selected], sale_date, sale_price,
                        sale_currency, buyer, sale_notes
                    )
                    st.success(f"{selected} marked as sold.")
                    st.rerun()

        sales = get_table("""
            SELECT c.id AS chicken_id, c.chicken_name, s.sale_date,
                   s.sale_price, s.currency, s.buyer, s.notes
            FROM chicken_sales s
            JOIN chickens c ON c.id = s.chicken_id
            ORDER BY s.sale_date DESC
        """)
        if not sales.empty:
            sales["Chicken ID"] = sales["chicken_id"].apply(format_chicken_id)
            st.dataframe(
                sales[["Chicken ID", "chicken_name", "sale_date",
                       "sale_price", "currency", "buyer", "notes"]]
                .rename(columns={
                    "chicken_name": "Name", "sale_date": "Sale Date",
                    "sale_price": "Sale Price", "currency": "Currency",
                    "buyer": "Buyer", "notes": "Notes"
                }),
                use_container_width=True, hide_index=True
            )

    # FARM EXPENSES
    with tabs[6]:
        st.subheader("Record Chicken Farm Expenses")
        with st.form("chicken_expense_form", clear_on_submit=True):
            expense_date = st.date_input("Expense date", value=date.today())
            category = st.selectbox(
                "Expense category",
                ["Feed", "Medication / Vaccination", "Bedding",
                 "Equipment", "Transport", "Labour", "Other"]
            )
            description = st.text_input("Description")
            amount = st.number_input("Amount", min_value=0.01, step=0.5)
            expense_currency = st.selectbox("Currency", ["USD", "ZWG"])
            save_expense = st.form_submit_button("Save Expense")
            if save_expense:
                record_chicken_expense(
                    expense_date, category, description, amount, expense_currency
                )
                st.success("Chicken farm expense saved.")
                st.rerun()

        expenses = get_table("""
            SELECT expense_date, category, description, amount, currency
            FROM chicken_expenses ORDER BY expense_date DESC, id DESC
        """)
        if expenses.empty:
            st.info("No chicken expenses recorded yet.")
        else:
            st.dataframe(expenses, use_container_width=True, hide_index=True)

    # REPORTS
    with tabs[7]:
        st.subheader("Chicken Farm Summary")
        current = get_chickens()
        eggs = get_table("""
            SELECT
                COALESCE(SUM(eggs_collected), 0) AS collected,
                COALESCE(SUM(eggs_broken), 0) AS broken,
                COALESCE(SUM(eggs_sold), 0) AS sold
            FROM egg_records
        """)
        collected_total = int(eggs.iloc[0]["collected"])
        broken_total = int(eggs.iloc[0]["broken"])
        sold_total = int(eggs.iloc[0]["sold"])
        remaining = collected_total - broken_total - sold_total

        r1, r2, r3, r4 = st.columns(4)
        r1.metric("Eggs Collected", collected_total)
        r2.metric("Eggs Broken", broken_total)
        r3.metric("Eggs Sold", sold_total)
        r4.metric("Eggs Remaining", remaining)

        st.markdown("**Flock status**")
        if current.empty:
            st.info("Register chickens to see flock statistics.")
        else:
            status_counts = current["status"].value_counts().rename_axis("Status").reset_index(name="Birds")
            st.dataframe(status_counts, use_container_width=True, hide_index=True)

            sex_counts = (
                current[current["status"] == "Active"]["sex"]
                .value_counts().rename_axis("Sex").reset_index(name="Active Birds")
            )
            st.markdown("**Active flock by sex**")
            st.dataframe(sex_counts, use_container_width=True, hide_index=True)

        st.markdown("**Sales and expenses by currency**")
        sales_totals = get_table("""
            SELECT currency, SUM(sale_price) AS total
            FROM chicken_sales GROUP BY currency
        """)
        expense_totals = get_table("""
            SELECT currency, SUM(amount) AS total
            FROM chicken_expenses GROUP BY currency
        """)
        left, right = st.columns(2)
        with left:
            st.write("Chicken sales")
            if sales_totals.empty:
                st.info("No chicken sales recorded.")
            else:
                st.dataframe(sales_totals, hide_index=True, use_container_width=True)
        with right:
            st.write("Chicken expenses")
            if expense_totals.empty:
                st.info("No chicken expenses recorded.")
            else:
                st.dataframe(expense_totals, hide_index=True, use_container_width=True)
