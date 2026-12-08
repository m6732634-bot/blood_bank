import tkinter as tk
from tkinter import ttk, messagebox as mb
from database import db_operations as db

COLS = ("ID", "Patient", "Blood", "Units", "Hospital", "Urgent", "Status", "Date")


def table(p):
    t = ttk.Treeview(p, columns=COLS, show="headings", height=10)
    for c in COLS: t.heading(c, text=c); t.column(c, width=90, anchor="center")
    t.tag_configure("urgent", background="#ffd6d6")
    t.pack(fill="both", expand=True)
    return t


def fill(t, rows):
    t.delete(*t.get_children())
    for r in rows: t.insert("", "end", values=r, tags=("urgent",) if r[5] else ())


def sel(t):
    if t.selection(): return t.item(t.selection()[0])["values"][0]
    mb.showwarning("Error", "Select a request first")


class RequestFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        nb.bind("<<NotebookTabChanged>>", lambda e: self.refresh())
        names = ["Create Blood Request", "View Requests", "Search Requests", "Update Request Status", "Urgent Requests"]
        t0, t1, t2, t3, t4 = tabs = [ttk.Frame(nb, padding=10) for _ in names]
        for t, n in zip(tabs, names): nb.add(t, text=n)

        self.v = [tk.StringVar(), tk.StringVar(value="A+"), tk.StringVar(value="1"), tk.StringVar()]
        self.urg, self.q, self.st = tk.IntVar(), tk.StringVar(), tk.StringVar(value="Approved")
        w = [ttk.Entry(t0, textvariable=self.v[0]),
             ttk.Combobox(t0, textvariable=self.v[1], values="A+ A- B+ B- AB+ AB- O+ O-".split(), state="readonly"),
             ttk.Spinbox(t0, from_=1, to=20, textvariable=self.v[2]), ttk.Entry(t0, textvariable=self.v[3])]
        for i, (l, x) in enumerate(zip(["Patient Name", "Blood Type", "Units", "Hospital"], w)):
            ttk.Label(t0, text=l).grid(row=i, column=0, sticky="w", pady=5)
            x.grid(row=i, column=1)
        ttk.Checkbutton(t0, text="Urgent", variable=self.urg).grid(row=4, column=1, sticky="w")
        ttk.Button(t0, text="Add Request", command=self.add).grid(row=5, column=1, pady=10)

        self.t_all = table(t1)
        ttk.Button(t1, text="Delete Selected", command=self.delete).pack(pady=5)

        ttk.Entry(t2, textvariable=self.q).pack(pady=5)
        ttk.Button(t2, text="Search", command=self.refresh).pack()
        self.t_s = table(t2)

        self.t_u = table(t3)
        ttk.Combobox(t3, textvariable=self.st, state="readonly", values=["Pending", "Approved", "Fulfilled", "Rejected"]).pack()
        ttk.Button(t3, text="Update Status", command=self.update).pack(pady=5)

        self.t_g = table(t4)
        self.refresh()

    def add(self):
        p, b, u, h = [x.get().strip() for x in self.v]
        if not (p and h and u.isdigit() and int(u) > 0): return mb.showwarning("Error", "Please fill all fields correctly")
        db.add_request(p, b, int(u), h, self.urg.get())
        mb.showinfo("Done", "Request added")
        self.v[0].set(""), self.v[3].set(""), self.refresh()

    def update(self):
        i = sel(self.t_u)
        if i: db.update_status(i, self.st.get()); self.refresh()

    def delete(self):
        i = sel(self.t_all)
        if i and mb.askyesno("Confirm", f"Delete request #{i}?"): db.delete_request(i); self.refresh()

    def refresh(self):
        for t, r in [(self.t_all, db.get_all()), (self.t_u, db.get_all()), (self.t_g, db.get_urgent()), (self.t_s, db.search(self.q.get()))]: fill(t, r)