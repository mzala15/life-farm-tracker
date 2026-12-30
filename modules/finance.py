
# ==========================================
# LIFE & FARM MANAGEMENT TRACKER
# FINANCE MANAGEMENT MODULE
# ==========================================

# INPUT: Import required libraries
import streamlit as st
import pandas as pd
import plotly.express as px
import sqlite3

from datetime import date
from calendar import monthrange

from database import get_connection


# ==========================================
# PROCESSING: DATABASE FUNCTIONS
# ==========================================

# Save a new financial transaction
def add_transaction(
    transaction_date,
    transaction_type,
    category,
    description,
    amount,
    currency
):

    conn = get_connection()

    try:
        conn.execute(
            """
            INSERT INTO transactions (
                transaction_date,
                transaction_type,
                category,
                description,
                amount,
                currency
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                transaction_date,
                transaction_type,
                category,
                description,
                amount,
                currency
            )
        )

        conn.commit()

    finally:
        conn.close()


# Retrieve all transactions
def get_transactions(start_date=None, end_date=None):

    conn = get_connection()

    try:

        query = """
            SELECT
                id,
                transaction_date,
                transaction_type,
                category,
                description,
                amount,
                currency
            FROM transactions
        """

        parameters = []

        if start_date and end_date:

            query += """
                WHERE transaction_date BETWEEN ? AND ?
            """

            parameters = [start_date, end_date]

        query += " ORDER BY transaction_date DESC, id DESC"

        records = pd.read_sql_query(
            query,
            conn,
            params=parameters
        )

        return records

    finally:
        conn.close()


# Calculate financial totals separately for each currency
def get_financial_summary(start_date, end_date):

    conn = get_connection()

    try:

        query = """
            SELECT
                currency,

                SUM(
                    CASE
                        WHEN transaction_type = 'Income'
                        THEN amount
                        ELSE 0
                    END
                ) AS total_income,

                SUM(
                    CASE
                        WHEN transaction_type = 'Expense'
                        THEN amount
                        ELSE 0
                    END
                ) AS total_expenses

            FROM transactions

            WHERE transaction_date BETWEEN ? AND ?

            GROUP BY currency
        """

        summary = pd.read_sql_query(
            query,
            conn,
            params=[start_date, end_date]
        )

        return summary

    finally:
        conn.close()


# ==========================================
# OUTPUT: FINANCE MANAGEMENT PAGE
# ==========================================

def show_finance():

    st.title("💰 Finance Management")

    st.write(
        "Record income and expenses, monitor your "
        "cash flow and manage your USD and ZWG finances."
    )

    st.divider()

    # --------------------------------------
    # SECTION 1: ADD TRANSACTION
    # --------------------------------------

    st.subheader("➕ Record a Transaction")

    with st.form("finance_transaction_form"):

        col1, col2 = st.columns(2)

        with col1:

            transaction_date = st.date_input(
                "Transaction date",
                value=date.today()
            )

            transaction_type = st.selectbox(
                "Transaction type",
                ["Income", "Expense"]
            )

            amount = st.number_input(
                "Amount",
                min_value=0.01,
                value=1.00,
                step=1.00
            )

        with col2:

            currency = st.selectbox(
                "Currency",
                ["USD", "ZWG"]
            )

            if transaction_type == "Income":

                categories = [
                    "Salary",
                    "Business income",
                    "Farm sales",
                    "Rabbit sales",
                    "Chicken sales",
                    "Egg sales",
                    "Other income"
                ]

            else:

                categories = [
                    "Food and groceries",
                    "Transport",
                    "Fuel",
                    "Utilities",
                    "Rent",
                    "Education",
                    "Farm feed",
                    "Veterinary",
                    "Farm equipment",
                    "Other expense"
                ]

            category = st.selectbox(
                "Category",
                categories
            )

            description = st.text_input(
                "Description",
                placeholder="Enter transaction details"
            )

        submitted = st.form_submit_button(
            "Save Transaction"
        )

        if submitted:

            if amount <= 0:

                st.error("Amount must be greater than zero.")

            else:

                add_transaction(
                    transaction_date.isoformat(),
                    transaction_type,
                    category,
                    description.strip(),
                    amount,
                    currency
                )

                st.success("Transaction saved successfully!")

                st.rerun()

    st.divider()

    # --------------------------------------
    # SECTION 2: MONTHLY FINANCIAL SUMMARY
    # --------------------------------------

    st.subheader("📊 Monthly Financial Summary")

    today = date.today()

    selected_month = st.date_input(
        "Select a month",
        value=today.replace(day=1),
        help="Choose any date in the month you want to review."
    )

    first_day = selected_month.replace(day=1)

    last_day_number = monthrange(
        selected_month.year,
        selected_month.month
    )[1]

    last_day = selected_month.replace(
        day=last_day_number
    )

    start_date = first_day.isoformat()
    end_date = last_day.isoformat()

    summary = get_financial_summary(
        start_date,
        end_date
    )

    # Prepare summary for both currencies
    for currency_code in ["USD", "ZWG"]:

        currency_summary = summary[
            summary["currency"] == currency_code
        ]

        if currency_summary.empty:

            income = 0.0
            expenses = 0.0

        else:

            income = float(
                currency_summary.iloc[0]["total_income"] or 0
            )

            expenses = float(
                currency_summary.iloc[0]["total_expenses"] or 0
            )

        balance = income - expenses

        st.markdown(f"### {currency_code}")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Income",
            f"{currency_code} {income:,.2f}"
        )

        col2.metric(
            "Expenses",
            f"{currency_code} {expenses:,.2f}"
        )

        col3.metric(
            "Net Balance",
            f"{currency_code} {balance:,.2f}"
        )

    st.divider()

    # --------------------------------------
    # SECTION 3: TRANSACTION HISTORY
    # --------------------------------------

    st.subheader("📖 Transaction History")

    date_filter = st.date_input(
        "Filter transaction dates",
        value=(
        first_day,
        max(first_day, min(today, last_day))
    ),
    key="finance_date_filter"
    )

    if len(date_filter) == 2:

        filter_start = date_filter[0].isoformat()
        filter_end = date_filter[1].isoformat()

        transactions = get_transactions(
            filter_start,
            filter_end
        )

    else:

        transactions = pd.DataFrame()

    if transactions.empty:

        st.info("No transactions found for the selected dates.")

    else:

        display_records = transactions.copy()

        display_records["amount"] = display_records.apply(
            lambda row: f"{row['currency']} {row['amount']:,.2f}",
            axis=1
        )

        display_records = display_records.rename(
            columns={
                "transaction_date": "Date",
                "transaction_type": "Type",
                "category": "Category",
                "description": "Description",
                "amount": "Amount",
                "currency": "Currency"
            }
        )

        st.dataframe(
            display_records[
                [
                    "Date",
                    "Type",
                    "Category",
                    "Description",
                    "Amount"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    st.divider()

    # --------------------------------------
    # SECTION 4: FINANCIAL CHART
    # --------------------------------------

    st.subheader("📈 Income and Expense Analysis")

    chart_currency = st.selectbox(
        "Choose currency for chart",
        ["USD", "ZWG"],
        key="finance_chart_currency"
    )

    chart_data = get_transactions(
        start_date,
        end_date
    )

    chart_data = chart_data[
        chart_data["currency"] == chart_currency
    ]

    if chart_data.empty:

        st.info(
            f"No {chart_currency} transactions available "
            "for this month to display a chart."
        )

    else:

        chart_summary = (
            chart_data
            .groupby(
                ["transaction_date", "transaction_type"],
                as_index=False
            )["amount"]
            .sum()
        )

        chart = px.bar(
            chart_summary,
            x="transaction_date",
            y="amount",
            color="transaction_type",
            barmode="group",
            title=f"{chart_currency} Daily Cash Flow",
            labels={
                "transaction_date": "Date",
                "amount": f"Amount ({chart_currency})",
                "transaction_type": "Transaction"
            }
        )

        st.plotly_chart(
            chart,
            use_container_width=True
        )
