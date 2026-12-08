import tkinter as tk
from tkinter import ttk
from gui.request_gui import RequestFrame

root = tk.Tk()
root.title("Blood Bank Management - Blood Requests")
root.geometry("900x500")

style = ttk.Style()
style.theme_use("clam")
style.configure("TNotebook.Tab", padding=(14, 8), font=("Segoe UI", 10))
style.map("TNotebook.Tab", foreground=[("selected", "#c62828")])
style.configure("TButton", background="#c62828", foreground="white", font=("Segoe UI", 10, "bold"), padding=8)
style.map("TButton", background=[("active", "#e53935")])
style.configure("Treeview.Heading", background="#c62828", foreground="white", font=("Segoe UI", 10, "bold"))
style.configure("TLabel", font=("Segoe UI", 10))

RequestFrame(root).pack(fill="both", expand=True)
root.mainloop()