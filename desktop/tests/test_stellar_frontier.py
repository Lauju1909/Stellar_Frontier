"""Comprehensive unit and integration tests for Stellar Frontier (Desktop)."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.galaxy_engine import COMMODITIES, GalaxyEngine
from core.i18n import TRANSLATIONS, t


def test_i18n_parity():
    de = set(TRANSLATIONS["de"].keys())
    en = set(TRANSLATIONS["en"].keys())
    assert de == en, f"Key mismatch: {de ^ en}"
    for lang in ("de", "en"):
        for k, v in TRANSLATIONS[lang].items():
            assert v.strip(), f"Empty string {lang}.{k}"
    assert "Warenmarkt" in t("dock_market", "de")
    assert "Commodity Market" in t("dock_market", "en")


def test_trading_and_route_advisor(tmp_path):
    eng = GalaxyEngine(seed=42, save_path=str(tmp_path / "save.json"))
    start_cr = eng.credits
    ok, key, data = eng.buy_commodity("water", 3)
    assert ok and key == "bought"
    assert eng.cargo["water"] == 3
    assert "first_trade" in eng.achievements
    assert eng.credits == start_cr - data["cost"] + 250  # +250 first_trade achievement bonus

    ok_s, key_s, _ = eng.sell_commodity("water", 3)
    assert ok_s and key_s == "sold"
    assert eng.cargo["water"] == 0

    route = eng.best_trade_route()
    assert route is not None
    assert route["profit"] > 0


def test_hyperspace_jump_and_gas_scoop(tmp_path):
    eng = GalaxyEngine(seed=10, save_path=str(tmp_path / "save.json"))
    start_fuel = eng.fuel
    ok, key, _ = eng.jump_to("alpha", allow_pirates=False, allow_encounters=False)
    assert ok and key == "jump_ok"
    assert eng.current_system_id == "alpha"
    assert eng.fuel < start_fuel

    # Alpha has no gas giant
    ok_g, key_g, _ = eng.scoop_fuel()
    assert not ok_g and key_g == "scoop_no_gas"

    # Jump back to Sol (has gas giant) and scoop free fuel
    eng.jump_to("sol", allow_pirates=False, allow_encounters=False)
    fuel_before = eng.fuel
    ok_s, key_s, _ = eng.scoop_fuel()
    assert ok_s and key_s == "scoop_ok"
    assert eng.fuel > fuel_before


def test_empire_stations_freighters_drones_and_income(tmp_path):
    eng = GalaxyEngine(seed=7, save_path=str(tmp_path / "save.json"))
    eng.credits = 20000
    ok, key, _ = eng.build_station("solar")
    assert ok and key == "station_built"
    assert len(eng.stations) == 1
    base_inc = eng.total_empire_income()
    assert base_inc == 380

    ok_f, _, _ = eng.buy_freighter(0)
    assert ok_f
    assert eng.total_empire_income() > base_inc

    ok_d, _, _ = eng.buy_drone(0)
    assert ok_d and eng.stations[0].drones == 1

    cr_before = eng.credits
    info = eng.advance_cycle()
    assert info["income"] == eng.total_empire_income()
    assert eng.credits >= cr_before + info["income"]


def test_shipyard_and_upgrades(tmp_path):
    eng = GalaxyEngine(seed=3, save_path=str(tmp_path / "save.json"))
    eng.credits = 25000
    old_range = eng.jump_range
    ok, _, _ = eng.buy_upgrade("drive")
    assert ok and eng.jump_range > old_range

    ok_sh, _, _ = eng.buy_ship("trader")
    assert ok_sh and eng.ship_id == "trader"
    assert eng.max_cargo > 20


def test_stereo_combat_lock_fire_win_and_escape(tmp_path):
    eng = GalaxyEngine(seed=5, save_path=str(tmp_path / "save.json"))
    eng.combat = eng._spawn_pirate("sol", bounty_mission_id=None)
    eng.combat.enemy_angle = 0.66
    # Steer into center lock
    locked, angle = eng.combat_steer(0.66)
    assert locked and abs(angle) < 0.05

    # Fire until destroyed
    eng.combat.enemy_hull = 20
    eng.upgrades["lasers"] = 3
    res, data = eng.combat_fire()
    assert res == "combat_win"
    assert data["reward"] > 0
    assert eng.combat is None


def test_save_and_load_roundtrip(tmp_path):
    save_file = str(tmp_path / "save.json")
    eng = GalaxyEngine(seed=1, save_path=save_file)
    eng.credits = 9876
    eng.build_station("solar")
    eng.save()

    eng2 = GalaxyEngine(seed=2, save_path=save_file)
    assert eng2.load() is True
    assert eng2.credits == eng.credits
    assert len(eng2.stations) == 1
    assert eng2.stations[0].station_id == "solar"


def test_v11_story_scan_crew_missiles_and_rivals(tmp_path):
    eng = GalaxyEngine(seed=42, save_path=str(tmp_path / "save_v11.json"))
    eng.credits = 15000

    # Hire Navigator + Gunner
    ok_n, _, _ = eng.hire_officer("nav_kira")
    ok_g, _, _ = eng.hire_officer("gun_marcus")
    assert ok_n and ok_g and len(eng.crew) == 2
    assert "crew_captain" in eng.achievements

    # Deep-Space Scanner lock-on at Lave -> unlocks Story Chapter 1!
    eng.jump_to("lave", allow_pirates=False, allow_encounters=False)
    ok_s, _, _ = eng.start_deep_scan()
    assert ok_s and eng.deep_scan is not None
    eng.deep_scan.cursor_angle = eng.deep_scan.target_angle
    ok_l, _, _ = eng.deep_scan_lock()
    assert ok_l and eng.current_system.scanned is True
    assert "first_scan" in eng.achievements

    ok_ch, key_ch, _ = eng.try_advance_story()
    assert ok_ch and key_ch == "story_chapter_done"
    assert eng.story_step == 1

    # Homing Torpedoes & Power Routing in Boss Combat
    eng.buy_missile()
    assert eng.missiles >= 3
    eng.combat = eng._spawn_pirate("lave", bounty_mission_id=None, force_boss=True)
    eng.combat_set_power("weapons")
    eng.combat.enemy_angle = 0.1
    hp_before = eng.combat.enemy_hull
    res_m, _ = eng.combat_fire_missile()
    assert res_m in ("combat_missile_hit", "combat_win")
    if eng.combat:
        assert eng.combat.enemy_hull < hp_before

    # Rivals grow over cycle
    w0 = eng.rivals[0].net_worth
    eng.advance_cycle()
    assert eng.rivals[0].net_worth > w0

    # Save & Load preserves crew, story, achievements, missiles
    eng.save()
    eng2 = GalaxyEngine(seed=99, save_path=str(tmp_path / "save_v11.json"))
    assert eng2.load() is True
    assert eng2.story_step == 1
    assert len(eng2.crew) == 2
    assert "first_scan" in eng2.achievements

