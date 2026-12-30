
# ==========================================
# LIFE & FARM MANAGEMENT TRACKER
# FUEL USAGE MANAGEMENT MODULE
# ==========================================

import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import date
from calendar import monthrange

from database import get_connection


# ------------------------------------------
# INPUT: Save a fuel purchase
# ------------------------------------------

def add_fuel_record(
    fill_date,
    vehicle,
    litres,
    price_per_litre,
    currency,
    odometer,
    notes
):
    total_cost = litres * price_per_litre

    conn = get_connection()

    try:
        conn.execute(
            """
            INSERT INTO fuel_records (
                fill_date,
                vehicle,
                litres,
                price_per_litre,
                total_cost,
                currency,
                odometer,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fill_date,
                vehicle,
                litres,
                price_per_litre,
                total_cost,
                currency,
                odometer,
                notes
            )
        )

        conn.commit()

    finally:
        conn.close()


# ------------------------------------------
# PROCESSING: Retrieve fuel records
# ------------------------------------------

def get_fuel_records(start_date=None, end_date=None):
    conn = get_connection()

    try:
        query = """
            SELECT
                id,
                fill_date,
                vehicle,
                litres,
                price_per_litre,
                total_cost,
                currency,
                odometer,
                notes
            FROM fuel_records
        """

        parameters = []

        if start_date and end_date:
            query += " WHERE fill_date BETWEEN ? AND ?"
            parameters = [start_date, end_date]

        query += " ORDER BY vehicle, fill_date, id"

        records = pd.read_sql_query(
            query,
            conn,
            params=parameters
        )

        return records

    finally:
        conn.close()


# ------------------------------------------
# PROCESSING: Calculate fuel consumption
# ------------------------------------------

def calculate_consumption(records):
    if records.empty:
        return records

    records = records.copy()

    records["km_since_previous"] = None
    records["km_per_litre"] = None

    for vehicle in records["vehicle"].unique():

        vehicle_records = records[
            records["vehicle"] == vehicle
        ].copy()

        vehicle_records = vehicle_records.sort_values(
            ["fill_date", "id"]
        )

        previous_odometer = None

        for index, row in vehicle_records.iterrows():

            current_odometer = row["odometer"]

            if pd.notna(current_odometer) and current_odometer > 0:

                if previous_odometer is not None:

                    distance = current_odometer - previous_odometer

                    if distance > 0 and row["litres"] > 0:

                        records.loc[
                            index, "km_since_previous"
                        ] = distance

                        records.loc[
                            index, "km_per_litre"
                        ] = distance / row["litres"]

                previous_odometer = current_odometer

    return records


# ------------------------------------------
# OUTPUT: Fuel management page
# ------------------------------------------

def show_fuel():

    st.title("⛽ Fuel Usage Management")

    st.write(
        "Record fuel purchases, monitor vehicle usage "
        "and track fuel expenditure in USD and ZWG."
    )

    st.divider()

    # SECTION 1: Record fuel purchase

    st.subheader("➕ Record Fuel Purchase")

    with st.form("fuel_record_form"):

        col1, col2 = st.columns(2)

        with col1:

            fill_date = st.date_input(
                "Date of fuel purchase",
                value=date.today()
            )

            vehicle = st.text_input(
                "Vehicle",
                placeholder="e.g. Toyota Hilux"
            )

            litres = st.number_input(
                "Litres purchased",
                min_value=0.0,
                value=0.0,
                step=1.0
            )

            odometer = st.number_input(
                "Odometer reading (km)",
                min_value=0.0,
                value=0.0,
                step=100.0,
                help="Enter 0 if you do not have the reading."
            )

        with col2:

            currency = st.selectbox(
                "Currency",
                ["USD", "ZWG"]
            )

            price_per_litre = st.number_input(
                "Price per litre",
                min_value=0.0,
                value=0.0,
                step=0.10
            )

            total_cost = litres * price_per_litre

            st.metric(
                "Calculated fuel cost",
                f"{currency} {total_cost:,.2f}"
            )

            notes = st.text_input(
                "Notes",
                placeholder="e.g. Fuel for farm transport"
            )

        submitted = st.form_submit_button(
            "Save Fuel Record"
        )

        if submitted:

            if not vehicle.strip():
                st.error("Please enter the vehicle name.")

            elif litres <= 0:
                st.error("Litres must be greater than zero.")

            elif price_per_litre <= 0:
                st.error("Price per litre must be greater than zero.")

            else:

                saved_odometer = (
                    odometer if odometer > 0 else None
                )

                add_fuel_record(
                    fill_date.isoformat(),
                    vehicle.strip(),
                    litres,
                    price_per_litre,
                    currency,
                    saved_odometer,
                    notes.strip()
                )

                st.success("Fuel record saved successfully!")

                st.rerun()

    st.divider()

    # SECTION 2: Monthly fuel summary

    st.subheader("📊 Monthly Fuel Summary")

    today = date.today()

    selected_month = st.date_input(
        "Select month",
        value=today.replace(day=1),
        key="fuel_selected_month"
    )

    first_day = selected_month.replace(day=1)

    last_day = selected_month.replace(
        day=monthrange(
            selected_month.year,
            selected_month.month
        )[1]
    )

    records = get_fuel_records(
        first_day.isoformat(),
        last_day.isoformat()
    )

    if records.empty:

        st.info("No fuel records found for this month.")

    else:

        for currency_code in ["USD", "ZWG"]:

            currency_records = records[
                records["currency"] == currency_code
            ]

            total_litres = currency_records["litres"].sum()

            total_spent = currency_records["total_cost"].sum()

            st.markdown(f"### {currency_code}")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total litres",
                f"{total_litres:,.2f} L"
            )

            col2.metric(
                "Total fuel spending",
                f"{currency_code} {total_spent:,.2f}"
            )

            col3.metric(
                "Number of purchases",
                len(currency_records)
            )

    st.divider()

    # SECTION 3: Fuel purchase history

    st.subheader("📖 Fuel Purchase History")

    all_records = get_fuel_records()

    if all_records.empty:

        st.info("No fuel purchase records have been entered yet.")

    else:

        display_records = all_records.copy()

        display_records["total_cost"] = display_records.apply(
            lambda row: (
                f"{row['currency']} {row['total_cost']:,.2f}"
            ),
            axis=1
        )

        display_records["price_per_litre"] = display_records.apply(
            lambda row: (
                f"{row['currency']} "
                f"{row['price_per_litre']:,.2f}"
            ),
            axis=1
        )

        display_records["odometer"] = display_records[
            "odometer"
        ].apply(
            lambda value: (
                f"{value:,.0f} km"
                if pd.notna(value)
                else "Not recorded"
            )
        )

        display_records = display_records.rename(
            columns={
                "fill_date": "Date",
                "vehicle": "Vehicle",
                "litres": "Litres",
                "price_per_litre": "Price per litre",
                "total_cost": "Total cost",
                "odometer": "Odometer",
                "notes": "Notes"
            }
        )

        st.dataframe(
            display_records[
                [
                    "Date",
                    "Vehicle",
                    "Litres",
                    "Price per litre",
                    "Total cost",
                    "Odometer",
                    "Notes"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    st.divider()

    # SECTION 4: Fuel consumption analysis

    st.subheader("🚗 Vehicle Fuel Consumption")

    if not all_records.empty:

        consumption_records = calculate_consumption(
            all_records
        )

        consumption_records = consumption_records[
            consumption_records["km_per_litre"].notna()
        ]

        if consumption_records.empty:

            st.info(
                "Enter odometer readings for a vehicle "
                "on at least two fuel records to calculate "
                "its fuel consumption."
            )

        else:

            consumption_display = consumption_records[
                [
                    "fill_date",
                    "vehicle",
                    "litres",
                    "km_since_previous",
                    "km_per_litre"
                ]
            ].rename(
                columns={
                    "fill_date": "Date",
                    "vehicle": "Vehicle",
                    "litres": "Litres purchased",
                    "km_since_previous": "Distance travelled (km)",
                    "km_per_litre": "Consumption (km/L)"
                }
            )

            st.dataframe(
                consumption_display.round(2),
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Consumption is estimated using the distance "
                "between recorded odometer readings divided "
                "by the litres purchased at the later fill-up. "
                "For the most reliable estimate, fill the tank "
                "fully at each recorded purchase."
            )

    st.divider()

    # SECTION 5: Monthly fuel spending chart

    st.subheader("📈 Fuel Spending Analysis")

    chart_currency = st.selectbox(
        "Choose currency",
        ["USD", "ZWG"],
        key="fuel_chart_currency"
    )

    chart_data = records[
        records["currency"] == chart_currency
    ].copy() if not records.empty else pd.DataFrame()

    if chart_data.empty:

        st.info(
            f"No {chart_currency} fuel purchases "
            "to display for this month."
        )

    else:

        chart_summary = (
            chart_data
            .groupby("vehicle", as_index=False)["total_cost"]
            .sum()
        )

        chart = px.bar(
            chart_summary,
            x="vehicle",
            y="total_cost",
            title=f"{chart_currency} Fuel Spending by Vehicle",
            labels={
                "vehicle": "Vehicle",
                "total_cost": f"Fuel spending ({chart_currency})"
            }
        )

        st.plotly_chart(
            chart,
            use_container_width=True
        )

