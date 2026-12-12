from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

from wantwishbot.bot.database.requests import Database


def setup_db(tmp_path):
    db = Database(tmp_path / "test.db")
    for i in range(1, 5):
        db.user(SimpleNamespace(id=i, first_name="Test", last_name=None, username=None))
    a = db.write("INSERT INTO lists(owner,title,token) VALUES(1,'A','a')")[0]
    b = db.write("INSERT INTO lists(owner,title,token) VALUES(1,'B','b')")[0]
    wish = db.create_wish(1, a, dict(title="Gift", photo=None, description=None, price=None, source=None))
    assert db.attach(1, b, wish)
    return db, a, b, wish


def test_concurrent_booking_across_lists(tmp_path):
    db, a, b, wish = setup_db(tmp_path)
    db.open_token(2, "a")
    db.open_token(3, "b")
    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(db.reserve, 2, a, wish)
        f2 = pool.submit(db.reserve, 3, b, wish)
        assert sorted([f1.result(), f2.result()]) == [False, True]
    winner, loser = (2, 3) if f1.result() else (3, 2)
    assert not db.reserve(loser, b if loser == 3 else a, wish, True)
    assert db.reserve(winner, a if winner == 2 else b, wish, True)
    assert db.reserve(loser, b if loser == 3 else a, wish)


def test_permissions_and_revocation(tmp_path):
    db, a, b, wish = setup_db(tmp_path)
    assert not db.wishlist(2, a)
    assert not db.reserve(2, a, wish)
    assert not db.attach(2, b, wish)
    assert not db.reserve(1, a, wish)
    db.open_token(2, "a")
    db.open_token(2, "b")
    assert db.reserve(2, a, wish)
    db.revoke(3, a)
    assert db.wishlist(2, a)
    db.revoke(1, a)
    assert not db.open_token(3, "a")
    assert not db.wishlist(2, a)
    assert db.one("SELECT guest FROM bookings WHERE wish_id=?", wish)[0] == 2
    db.revoke(1, b)
    assert not db.one("SELECT 1 FROM bookings WHERE wish_id=?", wish)


def test_done_and_user_update(tmp_path):
    db, a, _, wish = setup_db(tmp_path)
    db.open_token(2, "a")
    db.write("UPDATE wishes SET done=1 WHERE id=?", wish)
    assert not db.reserve(2, a, wish)
    db.user(SimpleNamespace(id=1, first_name="New", last_name="Name", username="handle"))
    row = db.one("SELECT * FROM users WHERE id=1")
    assert (row['first'], row['last'], row['username']) == ('New','Name','handle')
