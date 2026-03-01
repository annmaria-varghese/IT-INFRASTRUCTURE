import streamlit as st
import sqlite3
import pandas as pd
import hashlib
import shutil
from datetime import datetime
from reportlab.platypus import SimpleDocTemplate, Table
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="IT Infrastructure Admin Panel",
    page_icon="💻",
    layout="wide"
)

# ---------------- PROFESSIONAL THEME TOGGLE ----------------
theme_toggle = st.sidebar.toggle("🌗 Dark Mode")

if theme_toggle:
    st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(135deg, #1e1e1e, #2d2d2d);
        color: white;
    }
    section.main > div {
        background-color: rgba(45,45,45,0.95);
        padding: 25px;
        border-radius: 18px;
    }
    .card {
        background-color:#2d2d2d;
        padding:25px;
        border-radius:18px;
        box-shadow:0px 6px 20px rgba(0,0,0,0.4);
    }
    </style>
    """, unsafe_allow_html=True)

else:
    st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(135deg, #F5F3EE 0%, #E6E1D9 50%, #DAD7CD 100%);
    }
    section.main > div {
        background-color: rgba(255,255,255,0.95);
        padding: 25px;
        border-radius: 18px;
    }
    .card {
        background-color:#E9EDC9;
        padding:25px;
        border-radius:18px;
        box-shadow:0px 6px 20px rgba(0,0,0,0.1);
        border-left:6px solid #6B705C;
    }
    .stButton>button {
        background-color:#6B705C;
        color:white;
        border-radius:8px;
        padding:8px 16px;
        font-weight:500;
    }
    .stButton>button:hover {
        background-color:#3A5A40;
    }
    </style>
    """, unsafe_allow_html=True)

# ---------------- ANIMATION ----------------
st.markdown("""
<style>
.fade {animation: fadeIn 0.6s;}
@keyframes fadeIn {
0% {opacity:0;}
100% {opacity:1;}
}
</style>
""", unsafe_allow_html=True)

# ---------------- DATABASE ----------------
conn = sqlite3.connect("infrastructure.db", check_same_thread=False)
c = conn.cursor()

c.execute('''
CREATE TABLE IF NOT EXISTS users(
    username TEXT PRIMARY KEY,
    password TEXT,
    role TEXT
)
''')

c.execute('''
CREATE TABLE IF NOT EXISTS assets(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_name TEXT,
    category TEXT,
    location TEXT,
    status TEXT,
    capacity INTEGER,
    last_updated TEXT
)
''')
conn.commit()

# ---------------- SECURITY ----------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def create_user(username, password, role):
    c.execute("INSERT OR REPLACE INTO users VALUES (?, ?, ?)",
              (username, hash_password(password), role))
    conn.commit()

def login_user(username, password):
    c.execute("SELECT * FROM users WHERE username=? AND password=?",
              (username, hash_password(password)))
    return c.fetchone()

create_user("admin", "admin123", "Admin")

# ---------------- SESSION ----------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# ---------------- TITLE ----------------
st.markdown('<div class="fade"><h1>💻 Smart IT Infrastructure Management</h1></div>', unsafe_allow_html=True)
st.markdown("---")

# ---------------- LOGIN ----------------
if not st.session_state.logged_in:
    st.subheader("🔐 Admin Login")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        result = login_user(username, password)
        if result:
            st.session_state.logged_in = True
            st.success("Login Successful")
            st.rerun()
        else:
            st.error("Invalid Credentials")

# ---------------- DASHBOARD ----------------
if st.session_state.logged_in:

    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.rerun()

    menu = st.sidebar.selectbox("Dashboard",
                                 ["Catalog",
                                  "Availability",
                                  "Capacity",
                                  "Backup & Export"])

    # ---------------- CATALOG ----------------
    if menu == "Catalog":
        st.subheader("📚 Asset Catalog")

        with st.form("add_asset"):
            name = st.text_input("Asset Name")
            category = st.selectbox("Category", ["Server","Computer","Router","Software"])
            location = st.text_input("Location")
            status = st.selectbox("Status", ["Active","Maintenance","Down"])
            capacity = st.number_input("Capacity", min_value=1)
            submit = st.form_submit_button("➕ Add Asset")

            if submit:
                c.execute("""
                INSERT INTO assets(asset_name, category, location, status, capacity, last_updated)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (name, category, location, status, capacity, datetime.now()))
                conn.commit()
                st.success("Asset Added")
                st.rerun()

        df = pd.read_sql_query("SELECT * FROM assets", conn)
        st.dataframe(df, use_container_width=True, height=350)

        st.markdown("### ✏ Manage Assets")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("#### 🗑 Delete Asset")
            delete_id = st.number_input("Enter Asset ID", min_value=1)
            if st.button("Delete Asset"):
                c.execute("DELETE FROM assets WHERE id=?", (delete_id,))
                conn.commit()
                st.success("Deleted Successfully")
                st.rerun()

        with col2:
            st.markdown("#### 🔄 Update Status")
            edit_id = st.number_input("Enter Asset ID to Update", min_value=1, key="edit")
            new_status = st.selectbox("New Status", ["Active","Maintenance","Down"])
            if st.button("Update Status"):
                c.execute("UPDATE assets SET status=?, last_updated=? WHERE id=?",
                          (new_status, datetime.now(), edit_id))
                conn.commit()
                st.success("Updated Successfully")
                st.rerun()

    # ---------------- AVAILABILITY ----------------
    elif menu == "Availability":
        st.subheader("🟢 System Availability")

        df = pd.read_sql_query("SELECT status FROM assets", conn)

        active = df[df["status"]=="Active"].shape[0]
        down = df[df["status"]=="Down"].shape[0]
        maintenance = df[df["status"]=="Maintenance"].shape[0]

        col1,col2,col3 = st.columns(3)

        with col1:
            st.markdown(f'<div class="card"><h3>🟢 Active</h3><h2>{active}</h2></div>', unsafe_allow_html=True)

        with col2:
            st.markdown(f'<div class="card"><h3>🔴 Down</h3><h2>{down}</h2></div>', unsafe_allow_html=True)

        with col3:
            st.markdown(f'<div class="card"><h3>🟡 Maintenance</h3><h2>{maintenance}</h2></div>', unsafe_allow_html=True)

    # ---------------- CAPACITY ----------------
    elif menu == "Capacity":
        st.subheader("⚙ Capacity Management")

        df = pd.read_sql_query("SELECT asset_name, capacity FROM assets", conn)
        st.metric("Total Capacity", df["capacity"].sum())

        if not df.empty:
            st.bar_chart(df.set_index("asset_name"))

    # ---------------- BACKUP ----------------
    elif menu == "Backup & Export":
        st.subheader("🔄 Backup & Export")

        if st.button("💾 Create Backup"):
            backup_file = f"backup_{datetime.now().strftime('%Y%m%d%H%M%S')}.db"
            shutil.copy("infrastructure.db", backup_file)
            st.success("Backup Created")

            with open(backup_file, "rb") as f:
                st.download_button("⬇ Download Backup", f, file_name=backup_file)

        if st.button("📄 Export as PDF"):
            df = pd.read_sql_query("SELECT * FROM assets", conn)
            pdf_file = "assets_report.pdf"
            pdf = SimpleDocTemplate(pdf_file, pagesize=A4)
            data = [df.columns.tolist()] + df.values.tolist()
            table = Table(data)
            table.setStyle([("GRID",(0,0),(-1,-1),1,colors.black)])
            pdf.build([table])

            with open(pdf_file, "rb") as f:
                st.download_button("⬇ Download PDF", f, file_name=pdf_file)