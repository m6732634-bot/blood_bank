import sqlite3
from datetime import datetime


def run(sql, args=(), fetch=False):
    with sqlite3.connect("blood_bank.db") as c:
        cur = c.execute(sql, args)              
        return cur.fetchall() if fetch else None


run("CREATE TABLE IF NOT EXISTS requests (id INTEGER PRIMARY KEY AUTOINCREMENT, patient TEXT, blood TEXT, "
    "units INTEGER, hospital TEXT, urgent INTEGER, status TEXT DEFAULT 'Pending', date TEXT)")


def add_request(*a):
    run("INSERT INTO requests (patient, blood, units, hospital, urgent, date) VALUES (?,?,?,?,?,?)",
        (*a, datetime.now().strftime("%Y-%m-%d %H:%M")))


def get_all(): return run("SELECT * FROM requests ORDER BY id DESC", fetch=True)
def search(w): return run("SELECT * FROM requests WHERE patient||blood||hospital||status LIKE ?", (f"%{w}%",), True)
def update_status(i, s): run("UPDATE requests SET status=? WHERE id=?", (s, i))
def delete_request(i):  run("DELETE FROM requests WHERE id=?", (i,))
def get_urgent(): return run("SELECT * FROM requests WHERE urgent=1 AND status IN ('Pending','Approved')", fetch=True)