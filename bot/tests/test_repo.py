from app import texts
from tests.conftest import ADMIN


def test_request_lifecycle(cfg, repo):
    r = repo.add_request(5, "shoes", "heel", ["a", "b", "c", "d"], "шатается", client_name="Анна", client_phone="+375")
    assert r.photos == ["a", "b", "c"]            # лимит 3 фото
    assert (r.est_min, r.est_max) == (15, 80)
    assert r.status == "new"
    r = repo.set_request_status(r.id, "priced", price=35)
    assert r.status == "priced" and r.price == 35
    card = texts.master_card(cfg, r)
    assert "35 BYN" in card and "Анна" in card


def test_request_other_has_no_estimate(cfg, repo):
    r = repo.add_request(5, "shoes", "other", [])
    assert r.est_min is None
    assert "мастер" in texts.request_sent(cfg.prices, r).lower()


def test_orders_and_statuses(cfg, repo):
    r = repo.add_request(7, "boots", "zipper", ["x"])
    o = repo.add_order("Молния, ботинки", 40, "завтра", user_id=7, request_id=r.id)
    assert o.status == "accepted" and len(o.token) >= 6
    assert repo.get_request(r.id).status == "accepted"
    assert repo.recent_requests() == []                   # заявка с заказом не предлагается в /new
    for st in ("work", "ready", "issued"):
        o = repo.set_order_status(o.id, st)
    assert o.status == "issued"
    assert repo.orders_of(7) == [] and len(repo.orders_of(7, include_issued=True)) == 1


def test_bind_by_token(repo):
    o = repo.add_order("Набойки", 12, "сегодня")
    assert o.user_id is None
    found = repo.order_by_token(o.token)
    assert repo.bind_order(found.id, 42).user_id == 42


def test_admins_and_demo_admin(cfg, repo):
    assert repo.is_admin(ADMIN)
    repo.ensure_user(9)
    assert not repo.is_admin(9)
    repo.update_user(9, demo_admin=1)
    assert repo.is_admin(9)
    assert repo.admin_recipients() == [9, ADMIN]
    cfg.demo_mode = False
    assert not repo.is_admin(9)


def test_reset_user(repo):
    repo.ensure_user(3)
    repo.update_user(3, demo_admin=1)
    repo.add_request(3, "shoes", "tips", [])
    repo.add_order("x", 1, "сегодня", user_id=3)
    repo.reset_user(3)
    assert repo.last_request_of(3) is None and repo.orders_of(3, True) == []
    assert repo.get_user(3)["demo_admin"] == 0


def test_status_texts(cfg, repo):
    o = repo.add_order("Каблук", 30, "завтра", user_id=1)
    assert "принят" in texts.client_order_status(cfg, o)
    o = repo.set_order_status(o.id, "ready")
    t = texts.client_order_status(cfg, o)
    assert "можно забирать" in t and cfg.shop["hours"] in t and "Берестянская 4" in t
