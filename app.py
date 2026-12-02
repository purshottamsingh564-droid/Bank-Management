import json
import os
import random
import string

import streamlit as st

DATABASE = "data.json"

st.set_page_config(page_title="Bank Management System", page_icon="🏦", layout="centered")


# ---------------------------------------------------------------------------
# Backend (same logic and same data.json format as your original code)
# ---------------------------------------------------------------------------
def load_data():
    if os.path.exists(DATABASE):
        try:
            with open(DATABASE, "r") as fs:
                return json.loads(fs.read())
        except Exception as err:
            st.error(f"Could not read {DATABASE}: {err}")
    return []


def save_data(data):
    with open(DATABASE, "w") as fs:
        fs.write(json.dumps(data, indent=4))


def generate_account_no(existing):
    while True:
        digits = random.choices(string.digits, k=3)
        alpha = random.choices(string.ascii_letters, k=2)
        special = random.choices("!@#$%^&*()", k=2)
        id_ = digits + alpha + special
        random.shuffle(id_)
        acc = "".join(id_)
        if all(u["accountNo."] != acc for u in existing):
            return acc


def find_user(data, account_no, pin):
    try:
        pin = int(pin)
    except (ValueError, TypeError):
        return None
    for u in data:
        if u["accountNo."] == account_no.strip() and u["pin"] == pin:
            return u
    return None


def to_int(text, what):
    """Convert text to int, showing an error in the UI if it fails."""
    try:
        return int(str(text).strip())
    except ValueError:
        st.error(f"{what} must be a whole number.")
        return None


def auth_fields(prefix):
    acc = st.text_input("Account Number", key=f"{prefix}_acc")
    pin = st.text_input("4-digit PIN", type="password", key=f"{prefix}_pin", max_chars=4)
    return acc, pin


def authenticate(data, acc, pin):
    if not acc or not pin:
        st.warning("Enter your account number and PIN.")
        return None
    user = find_user(data, acc, pin)
    if user is None:
        st.error("No such user exists.")
    return user


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_create(data):
    st.subheader("Create Account")
    with st.form("create_form", clear_on_submit=False):
        name = st.text_input("Name")
        age = st.number_input("Age", min_value=0, max_value=120, step=1, value=18)
        contact = st.text_input("Contact (digits only)")
        email = st.text_input("Email ID")
        pin = st.text_input("4-digit PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Create Account", use_container_width=True)

    if submitted:
        if not name.strip() or not email.strip():
            st.warning("Name and email are required.")
            return
        contact_val = to_int(contact, "Contact")
        pin_val = to_int(pin, "PIN")
        if contact_val is None or pin_val is None:
            return
        if age < 18 or len(pin.strip()) != 4:
            st.error("Bank account cannot be created. Age must be 18+ and PIN must be 4 digits.")
            return

        info = {
            "name": name.strip(),
            "age": int(age),
            "contact": contact_val,
            "email": email.strip(),
            "pin": pin_val,
            "accountNo.": generate_account_no(data),
            "balance": 0,
        }
        data.append(info)
        save_data(data)
        st.success("Bank Account Created Successfully...")
        st.info(f"Please note your account number: **{info['accountNo.']}**")
        st.json(info)


def page_deposit(data):
    st.subheader("Deposit Money")
    with st.form("deposit_form"):
        acc, pin = auth_fields("dep")
        amount = st.number_input("Amount to deposit", min_value=0, step=100, value=0)
        submitted = st.form_submit_button("Deposit", use_container_width=True)

    if submitted:
        user = authenticate(data, acc, pin)
        if not user:
            return
        if amount <= 0 or amount > 10000:
            st.error("Amount must be between 1 and 10000.")
            return
        user["balance"] += int(amount)
        save_data(data)
        st.success("Money deposited successfully...")
        st.metric("New balance", user["balance"])


def page_withdraw(data):
    st.subheader("Withdraw Money")
    with st.form("withdraw_form"):
        acc, pin = auth_fields("wd")
        amount = st.number_input("Amount to withdraw", min_value=0, step=100, value=0)
        submitted = st.form_submit_button("Withdraw", use_container_width=True)

    if submitted:
        user = authenticate(data, acc, pin)
        if not user:
            return
        if amount <= 0:
            st.error("Amount must be greater than 0.")
            return
        if user["balance"] < amount:
            st.error("Insufficient funds...")
            return
        user["balance"] -= int(amount)
        save_data(data)
        st.success("Money withdrawn successfully...")
        st.metric("New balance", user["balance"])


def page_details(data):
    st.subheader("Show Details")
    with st.form("details_form"):
        acc, pin = auth_fields("det")
        submitted = st.form_submit_button("Show Details", use_container_width=True)

    if submitted:
        user = authenticate(data, acc, pin)
        if not user:
            return
        c1, c2 = st.columns(2)
        c1.metric("Account No.", user["accountNo."])
        c2.metric("Balance", user["balance"])
        st.table({"Field": list(user.keys()), "Value": [str(v) for v in user.values()]})


def page_update(data):
    st.subheader("Update Details")
    st.caption("Leave a field empty to keep it unchanged. Account number and balance cannot be changed.")
    with st.form("update_form"):
        acc, pin = auth_fields("upd")
        st.markdown("**New details**")
        name = st.text_input("New Name")
        new_pin = st.text_input("New PIN", type="password", max_chars=4)
        age = st.text_input("New Age")
        email = st.text_input("New Email")
        contact = st.text_input("New Contact")
        submitted = st.form_submit_button("Update Details", use_container_width=True)

    if submitted:
        user = authenticate(data, acc, pin)
        if not user:
            return

        changes = {}
        if name.strip():
            changes["name"] = name.strip()
        if email.strip():
            changes["email"] = email.strip()
        if new_pin.strip():
            val = to_int(new_pin, "PIN")
            if val is None:
                return
            if len(new_pin.strip()) != 4:
                st.error("PIN must be 4 digits.")
                return
            changes["pin"] = val
        if age.strip():
            val = to_int(age, "Age")
            if val is None:
                return
            if val < 18:
                st.error("Age must be 18 or above.")
                return
            changes["age"] = val
        if contact.strip():
            val = to_int(contact, "Contact")
            if val is None:
                return
            changes["contact"] = val

        if not changes:
            st.info("Nothing to update.")
            return
        user.update(changes)
        save_data(data)
        st.success("Details updated successfully...")


def page_delete(data):
    st.subheader("Delete Account")
    st.warning("This action cannot be undone.")
    with st.form("delete_form"):
        acc, pin = auth_fields("del")
        confirm = st.checkbox("I really want to delete my account")
        submitted = st.form_submit_button("Delete Account", use_container_width=True)

    if submitted:
        user = authenticate(data, acc, pin)
        if not user:
            return
        if not confirm:
            st.info("Bypassed... tick the confirmation box to delete.")
            return
        data.remove(user)
        save_data(data)
        st.success("User deleted successfully...")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
PAGES = {
    "🆕 Create Account": page_create,
    "💰 Deposit Money": page_deposit,
    "💸 Withdraw Money": page_withdraw,
    "📄 Show Details": page_details,
    "✏️ Update Details": page_update,
    "🗑️ Delete Account": page_delete,
}

st.title("🏦 Bank Management System")

with st.sidebar:
    st.header("Menu")
    choice = st.radio("Go to", list(PAGES.keys()), label_visibility="collapsed")

bank_data = load_data()
PAGES[choice](bank_data)