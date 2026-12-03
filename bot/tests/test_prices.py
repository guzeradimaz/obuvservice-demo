import json
import re
from pathlib import Path

from app.prices import Prices, money, price_range

BOT = Path(__file__).resolve().parent.parent
PUBLIC = BOT.parent / "public" / "data" / "prices.json"


def test_bot_prices_equal_public_copy():
    # единый источник: public/data/prices.json, бот держит копию
    assert json.loads((BOT / "prices.json").read_text()) == json.loads(PUBLIC.read_text())


def test_about_25_positions_all_byn(cfg):
    p = cfg.prices
    assert 22 <= len(p.items) <= 30
    assert p.currency == "BYN"
    assert "примерн" in p.note.lower()


def test_estimate_heel_on_shoes(cfg):
    est = cfg.prices.estimate("shoes", "heel")
    assert (est.min, est.max) == (15, 80)
    assert [i.id for i in est.items] == ["heel_fix", "heel_wrap", "heel_new"]
    assert est.term == "1 день"


def test_estimate_single_item(cfg):
    est = cfg.prices.estimate("high_boots", "zipper")
    assert (est.min, est.max) == (10, 60)
    est = cfg.prices.estimate("sneakers", "guard")
    assert len(est.items) == 1 and (est.min, est.max) == (25, 35)


def test_no_estimate_for_other_and_unknown_combo(cfg):
    p = cfg.prices
    assert p.estimate("shoes", "other") is None
    assert p.estimate("shoes", "zipper") is None      # молнии на туфлях в прайсе нет -> по фото
    assert p.estimate("bag", "heel") is None


def test_every_type_has_estimates(cfg):
    p = cfg.prices
    for t in p.shoe_types:
        assert any(p.estimate(t, pr) for pr in p.problems), t


def test_validation_rejects_bad_category():
    data = json.loads(PUBLIC.read_text())
    data["items"][0]["cat"] = "nope"
    try:
        Prices(data)
    except ValueError as e:
        assert "nope" in str(e)
    else:
        raise AssertionError("expected ValueError")


def test_money_and_range(cfg):
    assert money(15) == "15" and money(15.5) == "15,50"
    custom = next(i for i in cfg.prices.items if i.id == "custom")
    assert price_range(custom) == "от 250"


def test_no_long_dashes_in_prices():
    assert not re.search("[–—]", PUBLIC.read_text())


def test_term_for_exact_price(cfg):
    est = cfg.prices.estimate("shoes", "heel")
    assert est.term_for(20) == "1 день"        # закрепить каблук
    assert est.term_for(35) == "1-2 дня"       # обтяжка
    assert est.term_for(70) == "2-3 дня"       # замена
    assert est.term_for(5) == "1 день" and est.term_for(500) == "2-3 дня"
