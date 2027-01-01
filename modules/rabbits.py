
# ==========================================
# LIFE & FARM MANAGEMENT TRACKER
# RABBIT INVENTORY MANAGEMENT
# ==========================================

import streamlit as st
import pandas as pd

from datetime import date
from database import get_connection


# ------------------------------------------
# INPUT: Register a new rabbit
# ------------------------------------------

def register_rabbit(
    rabbit_name,
    breed,
    sex,
    birth_date,
    acquired_date,
    weight_kg,
    purchase_price,
    currency,
    notes
):

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            INSERT INTO rabbits (
                rabbit_name,
                breed,
                sex,
                birth_date,
                acquired_date,
                weight_kg,
                purchase_price,
                currency,
                status,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rabbit_name,
                breed,
                sex,
                birth_date,
                acquired_date,
                weight_kg,
                purchase_price,
                currency,
                "Active",
                notes
            )
        )

        rabbit_id = cursor.lastrowid

        conn.commit()

        return rabbit_id

    finally:
        conn.close()

# ------------------------------------------
# ------------------------------------------
# PROCESSING: Retrieve rabbit inventory
# ------------------------------------------

def get_rabbits():

    conn = get_connection()

    try:
        query = """
            SELECT *
            FROM rabbits
            ORDER BY id DESC
        """

        rabbits = pd.read_sql_query(query, conn)

        return rabbits

    finally:
        conn.close()


# ------------------------------------------
# PROCESSING: Update rabbit weight
# ------------------------------------------

def update_rabbit_weight(rabbit_id, new_weight):

    conn = get_connection()

    try:
        conn.execute(
            """
            UPDATE rabbits
            SET weight_kg = ?
            WHERE id = ?
            """,
            (new_weight, rabbit_id)
        )

        conn.commit()

    finally:
        conn.close()
# ------------------------------------------
# PROCESSING: Update rabbit sex
# ------------------------------------------

def update_rabbit_sex(rabbit_id, new_sex):

    conn = get_connection()

    try:

        conn.execute(
            """
            UPDATE rabbits
            SET sex = ?
            WHERE id = ?
            """,
            (new_sex, rabbit_id)
        )

        conn.commit()

    finally:
        conn.close()

# ------------------------------------------
# PROCESSING: Record rabbit mortality
# ------------------------------------------

def record_rabbit_death(
    rabbit_id,
    death_date,
    cause_of_death,
    notes
):

    conn = get_connection()

    try:

        # Check that the rabbit exists and is active
        rabbit = conn.execute(
            """
            SELECT id, status
            FROM rabbits
            WHERE id = ?
            """,
            (rabbit_id,)
        ).fetchone()

        if rabbit is None:
            raise ValueError("Rabbit not found.")

        if rabbit["status"] != "Active":
            raise ValueError("This rabbit is not active.")

        # Save mortality record
        conn.execute(
            """
            INSERT INTO rabbit_mortality (
                rabbit_id,
                death_date,
                cause_of_death,
                notes
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                rabbit_id,
                death_date.isoformat(),
                cause_of_death,
                notes
            )
        )

        # Update rabbit status
        conn.execute(
            """
            UPDATE rabbits
            SET status = 'Deceased'
            WHERE id = ?
            """,
            (rabbit_id,)
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

# ------------------------------------------
# PROCESSING: Retrieve mortality history
# ------------------------------------------

def get_mortality_records():

    conn = get_connection()

    try:

        query = """
            SELECT
                r.id AS rabbit_id,
                r.rabbit_name,
                r.sex,
                r.breed,
                m.death_date,
                m.cause_of_death,
                m.notes
            FROM rabbit_mortality m
            JOIN rabbits r
                ON m.rabbit_id = r.id
            ORDER BY m.death_date DESC
        """

        mortality = pd.read_sql_query(query, conn)

        return mortality

    finally:
        conn.close()
# ------------------------------------------
# PROCESSING: Generate unique rabbit ID
# ------------------------------------------

def format_rabbit_id(rabbit_id):

    return f"RAB-{rabbit_id:04d}"

# ------------------------------------------
# PROCESSING: Register rabbit mating
# ------------------------------------------

def register_mating(doe_id, buck_id, mating_date, notes):

    from datetime import timedelta

    expected_date = mating_date + timedelta(days=31)

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            INSERT INTO rabbit_breeding (
                doe_id,
                buck_id,
                mating_date,
                expected_kindling_date,
                status,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                doe_id,
                buck_id,
                mating_date.isoformat(),
                expected_date.isoformat(),
                "Mated",
                notes
            )
        )

        conn.commit()

        return cursor.lastrowid, expected_date

    finally:
        conn.close()


# ------------------------------------------
# PROCESSING: Retrieve breeding records
# ------------------------------------------

def get_breeding_records():

    conn = get_connection()

    try:
        records = pd.read_sql_query(
            """
            SELECT
                b.*,
                doe.id AS mother_database_id,
                buck.id AS father_database_id
            FROM rabbit_breeding b
            JOIN rabbits doe ON b.doe_id = doe.id
            JOIN rabbits buck ON b.buck_id = buck.id
            ORDER BY b.mating_date DESC
            """,
            conn
        )

        return records

    finally:
        conn.close()


# ------------------------------------------
# PROCESSING: Register litter and baby rabbits
# ------------------------------------------

def register_litter(
    breeding_id,
    mother_id,
    father_id,
    birth_date,
    total_born,
    live_kits,
    stillborn,
    notes
):

    conn = get_connection()

    try:

        # Save litter information
        cursor = conn.execute(
            """
            INSERT INTO rabbit_litters (
                breeding_id,
                mother_id,
                father_id,
                birth_date,
                total_born,
                live_kits,
                stillborn,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                breeding_id,
                mother_id,
                father_id,
                birth_date.isoformat(),
                total_born,
                live_kits,
                stillborn,
                notes
            )
        )

        litter_id = cursor.lastrowid

        # Update breeding record
        if breeding_id is not None:
            conn.execute(
                """
                UPDATE rabbit_breeding
                SET actual_kindling_date = ?,
                    status = 'Kindled'
                WHERE id = ?
                """,
                (birth_date.isoformat(), breeding_id)
            )

        # Automatically register every live baby
        baby_ids = []

        for _ in range(live_kits):

            baby_cursor = conn.execute(
                """
                INSERT INTO rabbits (
                    breed,
                    sex,
                    birth_date,
                    acquired_date,
                    weight_kg,
                    purchase_price,
                    currency,
                    status,
                    mother_id,
                    father_id,
                    notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Unknown",
                    "Unknown",
                    birth_date.isoformat(),
                    birth_date.isoformat(),
                    0,
                    0,
                    "USD",
                    "Active",
                    mother_id,
                    father_id,
                    f"Born in litter {litter_id}"
                )
            )

            baby_ids.append(baby_cursor.lastrowid)

        conn.commit()

        return litter_id, baby_ids

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ------------------------------------------
# OUTPUT: Rabbit inventory dashboard
# ------------------------------------------

def show_rabbits():
    
    st.divider()
    
    st.title("🐇 Rabbit Inventory Management")

    st.write(
        "Register individual rabbits, monitor "
        "livestock population and manage inventory."
    )

    rabbits = get_rabbits()

    # --------------------------------------
    # SECTION 1: Population dashboard
    # --------------------------------------

    st.subheader("📊 Rabbit Population Dashboard")

    if rabbits.empty:

        total = 0
        bucks = 0
        does = 0
        active = 0

    else:

        total = len(rabbits)

        active_rabbits = rabbits[
            rabbits["status"] == "Active"
        ]

        active = len(active_rabbits)

        bucks = len(
            active_rabbits[
                active_rabbits["sex"] == "Male"
            ]
        )

        does = len(
            active_rabbits[
                active_rabbits["sex"] == "Female"
            ]
        )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Registered", total)
    col2.metric("Active Rabbits", active)
    col3.metric("Males", bucks)
    col4.metric("Females", does)

    st.divider()

    # --------------------------------------
    # SECTION 2: Register a rabbit
    # --------------------------------------

    st.subheader("➕ Register New Rabbit")

    with st.form("rabbit_registration"):

        col1, col2 = st.columns(2)

        with col1:

            rabbit_name = st.text_input(
                "Rabbit name (optional)"
            )

            breed = st.text_input(
                "Breed",
                placeholder="e.g. New Zealand White"
            )

            sex = st.selectbox(
                "Sex",
                ["Male", "Female"]
            )

            birth_date = st.date_input(
                "Date of birth",
                value=date.today(),
                max_value=date.today()
            )

        with col2:

            acquired_date = st.date_input(
                "Date acquired",
                value=date.today()
            )

            weight = st.number_input(
                "Weight (kg)",
                min_value=0.0,
                value=0.0,
                step=0.1
            )

            purchase_price = st.number_input(
                "Purchase price",
                min_value=0.0,
                value=0.0,
                step=1.0
            )

            currency = st.selectbox(
                "Currency",
                ["USD", "ZWG"]
            )

        notes = st.text_area("Additional notes")

        submitted = st.form_submit_button(
            "Register Rabbit"
        )

        if submitted:

            if not breed.strip():

                st.error("Please enter the breed.")

            else:

                rabbit_id = register_rabbit(
                    rabbit_name.strip(),
                    breed.strip(),
                    sex,
                    birth_date.isoformat(),
                    acquired_date.isoformat(),
                    weight,
                    purchase_price,
                    currency,
                    notes.strip()
                )

                st.success(
                    "Rabbit registered successfully!"
                )

                st.info(
                    f"Rabbit ID: "
                    f"{format_rabbit_id(rabbit_id)}"
                )

                st.rerun()

    # --------------------------------------
    # SECTION 3: Update rabbit weight
    # --------------------------------------

    st.subheader("⚖️ Update Rabbit Weight")

    current_rabbits = get_rabbits()

    if current_rabbits.empty:

        st.info("Register rabbits before updating their weight.")

    else:

        rabbit_options = {
            f"{format_rabbit_id(row['id'])} - "
            f"{row['rabbit_name'] or 'Unnamed'}": row["id"]
            for _, row in current_rabbits.iterrows()
            if row["status"] == "Active"
        }

        if rabbit_options:

            selected_rabbit = st.selectbox(
                "Select rabbit",
                list(rabbit_options.keys()),
                key="weight_rabbit"
            )

            selected_id = rabbit_options[selected_rabbit]

            current_weight = float(
                current_rabbits.loc[
                    current_rabbits["id"] == selected_id,
                    "weight_kg"
                ].iloc[0] or 0
            )

            new_weight = st.number_input(
                "New weight (kg)",
                min_value=0.01,
                value=max(current_weight, 0.01),
                step=0.1,
                key="new_rabbit_weight"
            )

            if st.button("Save Weight Update"):

                update_rabbit_weight(
                    selected_id,
                    new_weight
                )

                st.success(
                    f"Weight updated for {selected_rabbit}."
                )

                st.rerun()

        else:

            st.info("There are no active rabbits to update.")

    st.divider()

    # --------------------------------------
    # SECTION 4: Rabbit inventory register
    # --------------------------------------

    st.subheader("📋 Rabbit Inventory Register")

    if rabbits.empty:

        st.info("No rabbits registered yet.")

    else:

        display = rabbits.copy()

        display["Rabbit ID"] = display["id"].apply(
            format_rabbit_id
        )

        display = display.rename(
            columns={
                "rabbit_name": "Name",
                "breed": "Breed",
                "sex": "Sex",
                "birth_date": "Date of Birth",
                "acquired_date": "Date Acquired",
                "weight_kg": "Weight (kg)",
                "purchase_price": "Price",
                "currency": "Currency",
                "status": "Status"
            }
        )

        st.dataframe(
            display[
                [
                    "Rabbit ID",
                    "Name",
                    "Breed",
                    "Sex",
                    "Date of Birth",
                    "Date Acquired",
                    "Weight (kg)",
                    "Price",
                    "Currency",
                    "Status"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    st.divider()

    # --------------------------------------
    # SECTION 5: Breeding Management
    # --------------------------------------

    st.subheader("🐇 Breeding Management")

    current_rabbits = get_rabbits()

    if current_rabbits.empty:

        st.info("Register rabbits before recording mating.")

    else:

        active_does = current_rabbits[
            (current_rabbits["sex"] == "Female") &
            (current_rabbits["status"] == "Active")
        ]

        active_bucks = current_rabbits[
            (current_rabbits["sex"] == "Male") &
            (current_rabbits["status"] == "Active")
        ]

        if active_does.empty or active_bucks.empty:

            st.warning(
                "You need at least one active female "
                "and one active male rabbit to record mating."
            )

        else:

            doe_options = {
                f"{format_rabbit_id(row['id'])} - "
                f"{row['rabbit_name'] or 'Unnamed'}": row["id"]
                for _, row in active_does.iterrows()
            }

            buck_options = {
                f"{format_rabbit_id(row['id'])} - "
                f"{row['rabbit_name'] or 'Unnamed'}": row["id"]
                for _, row in active_bucks.iterrows()
            }

            with st.form("rabbit_mating_form"):

                selected_doe = st.selectbox(
                    "Select female rabbit (Doe)",
                    list(doe_options.keys())
                )

                selected_buck = st.selectbox(
                    "Select male rabbit (Buck)",
                    list(buck_options.keys())
                )

                mating_date = st.date_input(
                    "Mating date",
                    value=date.today()
                )

                breeding_notes = st.text_area(
                    "Breeding notes"
                )

                mating_submitted = st.form_submit_button(
                    "Save Mating Record"
                )

                if mating_submitted:

                    if doe_options[selected_doe] == buck_options[selected_buck]:

                        st.error(
                            "The mother and father must be different rabbits."
                        )

                    else:

                        breeding_id, expected_date = register_mating(
                            doe_options[selected_doe],
                            buck_options[selected_buck],
                            mating_date,
                            breeding_notes
                        )

                        st.success("Mating record saved!")

                        st.info(
                            f"Expected kindling date: "
                            f"{expected_date.strftime('%d %B %Y')}"
                        )

                        st.rerun()

    # --------------------------------------
    # SECTION 6: Breeding history
    # --------------------------------------

    st.subheader("📋 Breeding History")

    breeding_records = get_breeding_records()

    if breeding_records.empty:

        st.info("No breeding records available.")

    else:

        breeding_display = breeding_records.copy()

        breeding_display["Mother ID"] = breeding_display[
            "doe_id"
        ].apply(format_rabbit_id)

        breeding_display["Father ID"] = breeding_display[
            "buck_id"
        ].apply(format_rabbit_id)

        breeding_display = breeding_display.rename(
            columns={
                "mating_date": "Mating Date",
                "expected_kindling_date": "Expected Kindling",
                "actual_kindling_date": "Actual Kindling",
                "status": "Status"
            }
        )

        st.dataframe(
            breeding_display[
                [
                    "Mother ID",
                    "Father ID",
                    "Mating Date",
                    "Expected Kindling",
                    "Actual Kindling",
                    "Status"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )
    st.divider()

    # --------------------------------------
    # SECTION 7: Rabbit Litter Management
    # --------------------------------------

    st.subheader("🐇 Rabbit Litter Management")

    breeding_records = get_breeding_records()

    pending = breeding_records[
        breeding_records["status"] == "Mated"
    ]

    if pending.empty:

        st.info("No pending breeding records.")

    else:

        litter_options = {
            f"Breeding #{row['id']} | "
            f"Mother: {format_rabbit_id(row['doe_id'])} | "
            f"Father: {format_rabbit_id(row['buck_id'])}": row
            for _, row in pending.iterrows()
        }

        with st.form("rabbit_litter_form"):

            selected_litter = st.selectbox(
                "Select breeding record",
                list(litter_options.keys())
            )

            birth_date = st.date_input(
                "Actual birth date",
                value=date.today()
            )

            live_kits = st.number_input(
                "Number of live kits",
                min_value=0,
                step=1
            )

            stillborn = st.number_input(
                "Number of stillborn kits",
                min_value=0,
                step=1
            )

            litter_notes = st.text_area(
                "Litter notes"
            )

            save_litter = st.form_submit_button(
                "Save Litter Record"
            )

            if save_litter:

                total_born = live_kits + stillborn

                if total_born == 0:

                    st.error("Enter at least one kit.")

                else:

                    selected = litter_options[selected_litter]

                    litter_id, baby_ids = register_litter(
                        breeding_id=int(selected["id"]),
                        mother_id=int(selected["doe_id"]),
                        father_id=int(selected["buck_id"]),
                        birth_date=birth_date,
                        total_born=int(total_born),
                        live_kits=int(live_kits),
                        stillborn=int(stillborn),
                        notes=litter_notes
                    )

                    st.success("Litter recorded successfully!")

                    if baby_ids:

                        st.write("New rabbit IDs:")

                        for baby_id in baby_ids:

                            st.write(format_rabbit_id(baby_id))
    st.divider()

    # --------------------------------------
    # SECTION: Update Rabbit Sex
    # --------------------------------------

    st.subheader("Update Rabbit Sex")

    rabbits = get_rabbits()

    active_rabbits = rabbits[
        rabbits["status"] == "Active"
    ]

    if active_rabbits.empty:

        st.info("No active rabbits available.")

    else:

        rabbit_options = {
            f"{format_rabbit_id(row['id'])} - "
            f"{row['rabbit_name'] or 'Unnamed'}": row["id"]
            for _, row in active_rabbits.iterrows()
        }

        with st.form("update_rabbit_sex_form"):

            selected_rabbit = st.selectbox(
                "Select Rabbit",
                list(rabbit_options.keys())
            )

            new_sex = st.selectbox(
                "Select Sex",
                ["Unknown", "Male", "Female"]
            )

            submitted = st.form_submit_button(
                "Update Sex"
            )

            if submitted:

                update_rabbit_sex(
                    rabbit_options[selected_rabbit],
                    new_sex
                )

                st.success(
                    f"{selected_rabbit} updated to {new_sex}."
                )

                st.rerun()
                
    st.divider()

    # --------------------------------------
    # SECTION 8: Rabbit Mortality Management
    # --------------------------------------

    st.subheader("☠️ Rabbit Mortality Management")

    rabbits = get_rabbits()

    active_rabbits = rabbits[
        rabbits["status"] == "Active"
    ]

    if active_rabbits.empty:

        st.info("There are no active rabbits to record as deceased.")

    else:

        rabbit_options = {
            f"{format_rabbit_id(row['id'])} - "
            f"{row['rabbit_name'] or 'Unnamed'}": row["id"]
            for _, row in active_rabbits.iterrows()
        }

        with st.form("rabbit_mortality_form"):

            selected_rabbit = st.selectbox(
                "Select deceased rabbit",
                list(rabbit_options.keys())
            )

            death_date = st.date_input(
                "Date of death",
                value=date.today()
            )

            cause_of_death = st.selectbox(
                "Cause of death",
                [
                    "Disease",
                    "Old Age",
                    "Injury",
                    "Predator Attack",
                    "Birthing Complications",
                    "Unknown",
                    "Other"
                ]
            )

            mortality_notes = st.text_area(
                "Additional notes"
            )

            mortality_submitted = st.form_submit_button(
                "Record Rabbit Death"
            )

            if mortality_submitted:

                try:

                    record_rabbit_death(
                        rabbit_options[selected_rabbit],
                        death_date,
                        cause_of_death,
                        mortality_notes
                    )

                    st.success(
                        f"{selected_rabbit} successfully marked as deceased."
                    )

                    st.rerun()

                except ValueError as error:

                    st.error(str(error))
                    
                    st.divider()

    st.subheader("Rabbit Mortality History")

    mortality = get_mortality_records()

    if mortality.empty:

        st.info("No mortality records available.")

    else:

        mortality["rabbit_id"] = mortality[
            "rabbit_id"
        ].apply(format_rabbit_id)

        st.dataframe(
            mortality,
            use_container_width=True,
            hide_index=True
        )