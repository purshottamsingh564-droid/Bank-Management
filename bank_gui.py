import json
import os
import random
import string
import tkinter as tk
from tkinter import ttk, messagebox


# ---------------------------------------------------------------------------
# Backend (same logic and same data.json format as your original code)
# ---------------------------------------------------------------------------
class Bank:
    database = "data.json"

    def __init__(self):
        self.data = []
        if os.path.exists(self.database):
            try:
                with open(self.database, "r") as fs:
                    self.data = json.loads(fs.read())
            except Exception as err:
                messagebox.showerror("Error", f"Could not read {self.database}: {err}")

    def _update(self):
        with open(self.database, "w") as fs:
            fs.write(json.dumps(self.data, indent=4))

    @staticmethod
    def _generate_accountno():
        digits = random.choices(string.digits, k=3)
        alpha = random.choices(string.ascii_letters, k=2)
        special = random.choices("!@#$%^&*()", k=2)
        id_ = digits + alpha + special
        random.shuffle(id_)
        return "".join(id_)

    def find_user(self, account_no, pin):
        try:
            pin = int(pin)
        except ValueError:
            return None
        for u in self.data:
            if u["accountNo."] == account_no and u["pin"] == pin:
                return u
        return None

    def create_account(self, name, age, contact, email, pin):
        info = {
            "name": name,
            "age": age,
            "contact": contact,
            "email": email,
            "pin": pin,
            "accountNo.": self._generate_accountno(),
            "balance": 0,
        }
        while any(u["accountNo."] == info["accountNo."] for u in self.data):
            info["accountNo."] = self._generate_accountno()
        self.data.append(info)
        self._update()
        return info

    def deposit(self, user, amount):
        user["balance"] += amount
        self._update()

    def withdraw(self, user, amount):
        user["balance"] -= amount
        self._update()

    def delete(self, user):
        self.data.remove(user)
        self._update()


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
class BankApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bank Management System")
        self.geometry("520x520")
        self.resizable(False, False)
        self.bank = Bank()

        style = ttk.Style(self)
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("TButton", padding=6)

        ttk.Label(self, text="Bank Management System", style="Title.TLabel").pack(pady=(12, 6))

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=10)

        self._build_create()
        self._build_deposit()
        self._build_withdraw()
        self._build_details()
        self._build_update()
        self._build_delete()

    # ---------- helpers ----------
    def _form(self, tab_title, fields):
        """Create a tab with labelled entries. Returns (frame, {key: Entry})."""
        frame = ttk.Frame(self.nb, padding=20)
        self.nb.add(frame, text=tab_title)
        entries = {}
        for i, (key, label, secret) in enumerate(fields):
            ttk.Label(frame, text=label).grid(row=i, column=0, sticky="w", pady=6)
            e = ttk.Entry(frame, width=30, show="*" if secret else "")
            e.grid(row=i, column=1, pady=6, padx=(12, 0))
            entries[key] = e
        return frame, entries

    @staticmethod
    def _clear(entries):
        for e in entries.values():
            e.delete(0, tk.END)

    def _auth(self, entries):
        acc = entries["acc"].get().strip()
        pin = entries["pin"].get().strip()
        if not acc or not pin:
            messagebox.showwarning("Missing info", "Enter account number and PIN.")
            return None
        user = self.bank.find_user(acc, pin)
        if user is None:
            messagebox.showerror("Error", "No such user exists.")
        return user

    @staticmethod
    def _positive_int(text, what):
        try:
            value = int(text)
        except ValueError:
            messagebox.showerror("Invalid input", f"{what} must be a whole number.")
            return None
        return value

    AUTH = [("acc", "Account Number:", False), ("pin", "4-digit PIN:", True)]

    # ---------- Create ----------
    def _build_create(self):
        frame, self.c = self._form("Create", [
            ("name", "Name:", False),
            ("age", "Age:", False),
            ("contact", "Contact:", False),
            ("email", "Email ID:", False),
            ("pin", "4-digit PIN:", True),
        ])
        ttk.Button(frame, text="Create Account", command=self.create_account).grid(
            row=6, column=0, columnspan=2, pady=20)

    def create_account(self):
        name = self.c["name"].get().strip()
        email = self.c["email"].get().strip()
        age = self._positive_int(self.c["age"].get().strip(), "Age")
        contact = self._positive_int(self.c["contact"].get().strip(), "Contact")
        pin_txt = self.c["pin"].get().strip()
        pin = self._positive_int(pin_txt, "PIN")
        if None in (age, contact, pin):
            return
        if not name or not email:
            messagebox.showwarning("Missing info", "Name and email are required.")
            return
        if age < 18 or len(pin_txt) != 4:
            messagebox.showerror("Failed", "Bank account cannot be created.\n"
                                 "(Age must be 18+ and PIN must be 4 digits.)")
            return
        info = self.bank.create_account(name, age, contact, email, pin)
        details = "\n".join(f"{k} : {v}" for k, v in info.items())
        messagebox.showinfo("Success", f"Bank Account Created Successfully...\n\n{details}")
        self._clear(self.c)

    # ---------- Deposit ----------
    def _build_deposit(self):
        frame, self.d = self._form("Deposit", self.AUTH + [("amt", "Amount:", False)])
        ttk.Button(frame, text="Deposit", command=self.deposit).grid(
            row=3, column=0, columnspan=2, pady=20)

    def deposit(self):
        user = self._auth(self.d)
        if not user:
            return
        amount = self._positive_int(self.d["amt"].get().strip(), "Amount")
        if amount is None:
            return
        if amount > 10000 or amount <= 0:
            messagebox.showerror("Error", "Amount must be between 1 and 10000.")
            return
        self.bank.deposit(user, amount)
        messagebox.showinfo("Success", f"Money deposited successfully.\nNew balance: {user['balance']}")
        self._clear(self.d)

    # ---------- Withdraw ----------
    def _build_withdraw(self):
        frame, self.w = self._form("Withdraw", self.AUTH + [("amt", "Amount:", False)])
        ttk.Button(frame, text="Withdraw", command=self.withdraw).grid(
            row=3, column=0, columnspan=2, pady=20)

    def withdraw(self):
        user = self._auth(self.w)
        if not user:
            return
        amount = self._positive_int(self.w["amt"].get().strip(), "Amount")
        if amount is None:
            return
        if amount <= 0:
            messagebox.showerror("Error", "Amount must be greater than 0.")
            return
        if user["balance"] < amount:
            messagebox.showerror("Error", "Insufficient funds...")
            return
        self.bank.withdraw(user, amount)
        messagebox.showinfo("Success", f"Money withdrawn successfully.\nNew balance: {user['balance']}")
        self._clear(self.w)

    # ---------- Show details ----------
    def _build_details(self):
        frame, self.s = self._form("Details", self.AUTH)
        ttk.Button(frame, text="Show Details", command=self.show_details).grid(
            row=2, column=0, columnspan=2, pady=10)
        self.details_box = tk.Text(frame, height=9, width=42, state="disabled", bg="#f5f5f5")
        self.details_box.grid(row=3, column=0, columnspan=2, pady=10)

    def show_details(self):
        user = self._auth(self.s)
        if not user:
            return
        self.details_box.config(state="normal")
        self.details_box.delete("1.0", tk.END)
        for k, v in user.items():
            self.details_box.insert(tk.END, f"{k} -> {v}\n")
        self.details_box.config(state="disabled")

    # ---------- Update ----------
    def _build_update(self):
        frame, self.u = self._form("Update", self.AUTH + [
            ("name", "New Name:", False),
            ("pin_new", "New PIN:", True),
            ("age", "New Age:", False),
            ("email", "New Email:", False),
            ("contact", "New Contact:", False),
        ])
        ttk.Label(frame, text="Leave a field empty to keep it unchanged.\n"
                              "Account number and balance cannot be changed.",
                  foreground="gray").grid(row=7, column=0, columnspan=2, pady=4)
        ttk.Button(frame, text="Update Details", command=self.update_details).grid(
            row=8, column=0, columnspan=2, pady=10)

    def update_details(self):
        user = self._auth(self.u)
        if not user:
            return
        changes = {}
        for key in ("name", "email"):
            val = self.u[key].get().strip()
            if val:
                changes[key] = val
        for key, entry_key in (("age", "age"), ("contact", "contact"), ("pin", "pin_new")):
            val = self.u[entry_key].get().strip()
            if val:
                num = self._positive_int(val, key.capitalize())
                if num is None:
                    return
                if key == "pin" and len(val) != 4:
                    messagebox.showerror("Error", "PIN must be 4 digits.")
                    return
                if key == "age" and num < 18:
                    messagebox.showerror("Error", "Age must be 18 or above.")
                    return
                changes[key] = num
        if not changes:
            messagebox.showinfo("No changes", "Nothing to update.")
            return
        user.update(changes)
        self.bank._update()
        messagebox.showinfo("Success", "Details updated successfully...")
        self._clear(self.u)

    # ---------- Delete ----------
    def _build_delete(self):
        frame, self.x = self._form("Delete", self.AUTH)
        ttk.Button(frame, text="Delete Account", command=self.delete_user).grid(
            row=2, column=0, columnspan=2, pady=20)

    def delete_user(self):
        user = self._auth(self.x)
        if not user:
            return
        if messagebox.askyesno("Confirm", "Do you really want to delete your account?"):
            self.bank.delete(user)
            messagebox.showinfo("Success", "User deleted successfully...")
            self._clear(self.x)


if __name__ == "__main__":
    BankApp().mainloop()