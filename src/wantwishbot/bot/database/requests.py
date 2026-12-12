import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .models import SCHEMA


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as con:
            con.execute("PRAGMA journal_mode=WAL")
            con.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        con = sqlite3.connect(self.path, timeout=3)
        con.row_factory = sqlite3.Row
        try:
            con.execute("PRAGMA foreign_keys=ON")
            with con:
                yield con
        finally:
            con.close()

    def rows(self, sql, *params):
        with self.connect() as con:
            return con.execute(sql, params).fetchall()

    def one(self, sql, *params):
        with self.connect() as con:
            return con.execute(sql, params).fetchone()

    def write(self, sql, *params):
        with self.connect() as con:
            cur = con.execute(sql, params)
            return cur.lastrowid, cur.rowcount

    def user(self, u):
        self.write("""INSERT INTO users(id,first,last,username) VALUES(?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET first=excluded.first,last=excluded.last,
            username=excluded.username WHERE first IS NOT excluded.first OR
            last IS NOT excluded.last OR username IS NOT excluded.username""",
            u.id, u.first_name, u.last_name, u.username)

    def wishlist(self, viewer, lid):
        return self.one("""SELECT l.*, u.first, u.last FROM lists l JOIN users u ON u.id=l.owner
            WHERE l.id=? AND (l.owner=? OR EXISTS(SELECT 1 FROM access a
                WHERE a.list_id=l.id AND a.viewer=?))""", lid, viewer, viewer)

    def open_token(self, viewer, token):
        with self.connect() as con:
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT id,owner FROM lists WHERE token=?", (token,)).fetchone()
            if row and row['owner'] != viewer:
                con.execute("INSERT OR IGNORE INTO access VALUES(?,?)", (viewer, row['id']))
            return row

    def attach(self, owner, lid, wid):
        return self.write("""INSERT OR IGNORE INTO items SELECT l.id,w.id FROM lists l,wishes w
            WHERE l.id=? AND w.id=? AND l.owner=? AND w.owner=?""", lid, wid, owner, owner)[1]

    def create_wish(self, owner, lid, data):
        with self.connect() as con:
            con.execute("BEGIN IMMEDIATE")
            if lid and not con.execute("SELECT 1 FROM lists WHERE id=? AND owner=?", (lid, owner)).fetchone():
                return None
            wid = con.execute("""INSERT INTO wishes(owner,title,photo,description,price,source)
                VALUES(?,?,?,?,?,?)""", (owner, *(data[k] for k in ('title','photo','description','price','source')))).lastrowid
            if lid:
                con.execute("INSERT INTO items VALUES(?,?)", (lid, wid))
            return wid

    def reserve(self, guest, lid, wid, release=False):
        with self.connect() as con:
            con.execute("BEGIN IMMEDIATE")
            ok = con.execute("""SELECT 1 FROM items i JOIN wishes w ON w.id=i.wish_id
                JOIN access a ON a.list_id=i.list_id WHERE i.list_id=? AND i.wish_id=?
                AND a.viewer=? AND w.owner<>? AND (? OR w.done=0)""",
                (lid, wid, guest, guest, release)).fetchone()
            if not ok:
                return False
            if release:
                return bool(con.execute("DELETE FROM bookings WHERE wish_id=? AND guest=?", (wid,guest)).rowcount)
            return bool(con.execute("INSERT OR IGNORE INTO bookings VALUES(?,?)", (wid,guest)).rowcount)

    def revoke(self, owner, lid):
        with self.connect() as con:
            if not con.execute("UPDATE lists SET token=NULL WHERE id=? AND owner=?", (lid,owner)).rowcount:
                return
            con.execute("DELETE FROM access WHERE list_id=?", (lid,))
            con.execute("""DELETE FROM bookings WHERE wish_id IN (SELECT wish_id FROM items WHERE list_id=?)
                AND NOT EXISTS (SELECT 1 FROM items i JOIN access a ON a.list_id=i.list_id
                    WHERE i.wish_id=bookings.wish_id AND a.viewer=bookings.guest)""", (lid,))
