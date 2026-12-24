"""Stellar Frontier - Accessible Desktop Space Trading & Empire Audio Game (Windows & Linux)."""

from __future__ import annotations

import argparse
import json
import os
from typing import List, Tuple

import pygame

from core import __version__
from core.audio import SpaceAudioEngine
from core.galaxy_engine import (
    ACHIEVEMENTS,
    COMMODITIES,
    SHIPS,
    STATION_DEFS,
    UPGRADE_KEYS,
    GalaxyEngine,
)
from core.i18n import t
from core.lang_detect import resolve_language
from core.tts import DesktopTTS
from core.updater import check_for_updates, download_and_apply_update


WINDOW_W = 1000
WINDOW_H = 560


class StellarFrontierApp:
    def __init__(self, headless: bool = False) -> None:
        self.headless = headless
        self._settings_path = os.path.join(os.path.expanduser("~"), ".stellar_frontier", "settings.json")
        self.lang_pref = self._load_lang_pref()
        self.lang = resolve_language(self.lang_pref)
        self.engine = GalaxyEngine()
        self.tts = DesktopTTS(lang=self.lang, silent=headless)
        self.audio = SpaceAudioEngine(enabled=not headless)

        self.screen_name = "title"  # title, dock, market, nav, missions, shipyard, empire, combat, tutorial
        self.idx = 0
        self.last_msg = ""
        self.running = True
        self._radar_timer = 0.0
        self._was_locked = False
        self._pending_update: dict | None = None

        self.screen = None
        self.font_lg = None
        self.font_md = None
        self.font_sm = None

        if not self.headless:
            pygame.init()
            pygame.display.set_caption(t("app_title", self.lang))
            self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
            self.font_lg = pygame.font.SysFont("segoeui,arial,dejavusans", 26, bold=True)
            self.font_md = pygame.font.SysFont("segoeui,arial,dejavusans", 19)
            self.font_sm = pygame.font.SysFont("segoeui,arial,dejavusans", 15)

    def _say(self, text: str, interrupt: bool = True) -> None:
        self.last_msg = text
        self.tts.speak(text, interrupt=interrupt)

    def _load_lang_pref(self) -> str:
        try:
            if os.path.exists(self._settings_path):
                with open(self._settings_path, "r", encoding="utf-8") as f:
                    return str(json.load(f).get("language", "auto"))
        except Exception:
            pass
        return "auto"

    def _save_lang_pref(self) -> None:
        try:
            os.makedirs(os.path.dirname(self._settings_path), exist_ok=True)
            with open(self._settings_path, "w", encoding="utf-8") as f:
                json.dump({"language": self.lang_pref}, f)
        except Exception:
            pass

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "de" else "de"
        self.lang_pref = self.lang
        self._save_lang_pref()
        self.tts.set_language(self.lang)
        if not self.headless:
            pygame.display.set_caption(t("app_title", self.lang))
        self._say(t("lang_switched", self.lang))

    def _status_text(self) -> str:
        e = self.engine
        sys_obj = e.current_system
        return t(
            "status_full",
            self.lang,
            system=sys_obj.name,
            cycle=e.cycle,
            ship=e.ship.name,
            credits=e.credits,
            hull=e.hull,
            max_hull=e.max_hull,
            shields=e.shields,
            fuel=e.fuel,
            max_fuel=e.max_fuel,
            cargo=e.cargo_used,
            max_cargo=e.max_cargo,
            stations=len(e.stations),
            rep_fed=e.reputation["fed"],
            rank_fed=t(f"rank_{e.faction_rank_index('fed')}", self.lang),
            rep_emp=e.reputation["emp"],
            rank_emp=t(f"rank_{e.faction_rank_index('emp')}", self.lang),
            rep_guild=e.reputation["guild"],
        )

    def _get_items(self) -> List[Tuple[str, str]]:
        e = self.engine
        s = e.current_system
        if self.screen_name == "title":
            items = [("new", t("menu_new_game", self.lang))]
            if e.has_save():
                items.append(("continue", t("menu_continue", self.lang, cycle=e.cycle, credits=e.credits)))
            items.extend([
                ("tutorial", t("menu_tutorial", self.lang)),
                ("stereo", t("menu_stereo_test", self.lang)),
                ("lang", t("menu_language", self.lang)),
                ("update", t("menu_update", self.lang, version=__version__)),
                ("exit", t("menu_exit", self.lang)),
            ])
            return items

        if self.screen_name == "dock":
            missing_fuel, fcost = e.refuel_cost()
            rcost = e.repair_cost()
            active_m = sum(1 for m in e.missions if m.active)
            ch = e.current_story()
            story_lbl = (
                t("dock_story", self.lang, title=ch.title_de if self.lang == "de" else ch.title_en)
                if ch
                else t("dock_story_done", self.lang)
            )
            items = [
                ("story", story_lbl),
                ("scan", t("dock_scan_done", self.lang) if s.scanned else t("dock_scan", self.lang)),
                ("market", t("dock_market", self.lang)),
                ("nav", t("dock_nav", self.lang)),
                ("missions", t("dock_missions", self.lang, count=len(e.missions), active=active_m)),
                ("shipyard", t("dock_shipyard", self.lang, ship=e.ship.name)),
                ("crew", t("dock_crew", self.lang, count=len(e.crew))),
                ("empire", t("dock_empire", self.lang, stations=len(e.stations))),
                ("rivals", t("dock_rivals", self.lang, ach=len(e.achievements))),
            ]
            if s.has_gas_giant:
                items.append(("scoop", t("dock_scoop", self.lang)))
            items.extend([
                ("missile", t("dock_missile", self.lang, count=e.missiles, max=e.max_missiles)),
                ("refuel", t("dock_refuel", self.lang, cost=fcost, amount=missing_fuel)),
                ("repair", t("dock_repair", self.lang, cost=rcost, hull=e.hull, max_hull=e.max_hull)),
                ("cycle", t("dock_cycle", self.lang)),
                ("status", t("dock_status", self.lang)),
                ("save", t("dock_save", self.lang)),
                ("title", t("dock_title", self.lang)),
            ])
            return items

        if self.screen_name == "crew":
            items = []
            for i, o in enumerate(e.crew):
                items.append((
                    f"dismiss:{i}",
                    t("crew_owned_item", self.lang, name=o.name, role=t(f"role_{o.role}", self.lang), lvl=o.level, salary=o.salary),
                ))
            for o in e.available_officers():
                items.append((
                    f"hire:{o.id}",
                    t("crew_hire_item", self.lang, name=o.name, role=t(f"role_{o.role}", self.lang), cost=o.hire_cost, salary=o.salary),
                ))
            items.append(("back", t("back", self.lang)))
            return items

        if self.screen_name == "market":
            prices = e.market_prices[s.id]
            stock = e.market_stock[s.id]
            items = []
            for c in COMMODITIES:
                buy, sell = prices[c.id]
                items.append((
                    c.id,
                    t(
                        "market_item",
                        self.lang,
                        name=t(f"good_{c.id}", self.lang),
                        buy=buy,
                        sell=sell,
                        owned=e.cargo[c.id],
                        stock=stock[c.id],
                    ),
                ))
            items.append(("back", t("back", self.lang)))
            return items

        if self.screen_name == "nav":
            items = []
            for dest, dist, fcost in e.reachable_systems():
                items.append((
                    dest.id,
                    t(
                        "nav_item",
                        self.lang,
                        name=dest.name,
                        faction=t(f"fac_{dest.faction}", self.lang),
                        dist=dist,
                        fuel_cost=fcost,
                        sec=int(dest.security * 100),
                        econ=t(f"econ_{dest.economy}", self.lang),
                        gas=t("gas_tag", self.lang) if dest.has_gas_giant else "",
                    ),
                ))
            items.append(("back", t("back", self.lang)))
            return items

        if self.screen_name == "missions":
            items = []
            for i, m in enumerate(e.missions):
                title = m.title_de if self.lang == "de" else m.title_en
                dest_name = e.systems[m.dest_id].name
                items.append((
                    f"m:{i}",
                    t(
                        "mission_item",
                        self.lang,
                        tag=t("mission_active_tag", self.lang) if m.active else "",
                        title=title,
                        reward=m.reward,
                        dest=dest_name,
                    ),
                ))
            items.append(("back", t("back", self.lang)))
            return items

        if self.screen_name == "shipyard":
            items = []
            for sh in SHIPS:
                items.append((
                    f"ship:{sh.id}",
                    t(
                        "ship_item",
                        self.lang,
                        name=sh.name,
                        price=sh.price,
                        cargo=sh.cargo,
                        hull=sh.hull,
                        shields=sh.shields,
                        range=int(sh.jump_range),
                        owned=t("owned_tag", self.lang) if sh.id == e.ship_id else "",
                    ),
                ))
            for k in UPGRADE_KEYS:
                lvl = e.upgrades[k]
                cost = e.upgrade_cost(k) if lvl < 5 else 0
                label = t(
                    "upgrade_item",
                    self.lang,
                    name=t(f"up_{k}", self.lang),
                    lvl=lvl,
                    max_lvl=5,
                    cost=cost,
                )
                if lvl >= 5:
                    label += t("max_tag", self.lang)
                items.append((f"up:{k}", label))
            items.append(("back", t("back", self.lang)))
            return items

        if self.screen_name == "empire":
            items = []
            for i, st in enumerate(e.stations):
                sdef = next(d for d in STATION_DEFS if d.id == st.station_id)
                items.append((
                    f"owned:{i}",
                    t(
                        "empire_station_item",
                        self.lang,
                        name=t(f"st_{st.station_id}", self.lang),
                        system=e.systems[st.system_id].name,
                        freighters=st.freighters,
                        drones=st.drones,
                        income=e.station_income(st),
                        fcost=sdef.freighter_cost,
                        dcost=sdef.drone_cost,
                    ),
                ))
            for sdef in STATION_DEFS:
                items.append((
                    f"build:{sdef.id}",
                    t(
                        "empire_build",
                        self.lang,
                        name=t(f"st_{sdef.id}", self.lang),
                        system=s.name,
                        cost=sdef.cost,
                        base=sdef.base_income,
                    ),
                ))
            items.append(("back", t("back", self.lang)))
            return items

        return []

    def _enter_screen(self, name: str, intro_override: str = "") -> None:
        self.screen_name = name
        self.idx = 0
        e = self.engine
        s = e.current_system
        items = self._get_items()
        first = items[0][1] if items else ""

        if intro_override:
            self._say(f"{intro_override} {first}".strip())
            return

        if name == "title":
            self._say(f"{t('welcome', self.lang)} {t('title_menu_hint', self.lang)} {first}")
        elif name == "dock":
            hdr = t(
                "dock_header",
                self.lang,
                system=s.name,
                faction=t(f"fac_{s.faction}", self.lang),
                sec=int(s.security * 100),
                econ=t(f"econ_{s.economy}", self.lang),
                cycle=e.cycle,
                credits=e.credits,
                fuel=e.fuel,
                max_fuel=e.max_fuel,
                cargo=e.cargo_used,
                max_cargo=e.max_cargo,
            )
            self._say(f"{hdr} {first}")
        elif name == "market":
            hdr = t("market_header", self.lang, system=s.name, event=t(f"ev_{s.event}", self.lang))
            self._say(f"{hdr} {first}")
        elif name == "nav":
            hdr = t("nav_header", self.lang, system=s.name, fuel=e.fuel, max_fuel=e.max_fuel, range=int(e.jump_range))
            self._say(f"{hdr} {first}")
        elif name == "missions":
            hdr = t("missions_header", self.lang, system=s.name)
            self._say(f"{hdr} {first}")
        elif name == "shipyard":
            hdr = t("shipyard_header", self.lang, ship=e.ship.name, credits=e.credits)
            self._say(f"{hdr} {first}")
        elif name == "empire":
            hdr = t("empire_header", self.lang, stations=len(e.stations), income=e.total_empire_income())
            self._say(f"{hdr} {first}")
        elif name == "crew":
            hdr = t("crew_header", self.lang, count=len(e.crew), salary=e.total_crew_salary())
            self._say(f"{hdr} {first}")
        elif name == "scan" and e.deep_scan:
            self.audio.play("sonar_ping", pan=e.deep_scan.target_angle)
            self._say(t("scan_intro", self.lang, left=e.deep_scan.scans_left))
        elif name == "encounter" and e.encounter:
            enc = e.encounter
            self.audio.play("alert", volume=0.8)
            self._say(
                t(
                    "enc_prompt",
                    self.lang,
                    title=enc.title_de if self.lang == "de" else enc.title_en,
                    desc=enc.desc_de if self.lang == "de" else enc.desc_en,
                    opt_a=enc.opt_a_de if self.lang == "de" else enc.opt_a_en,
                    opt_b=enc.opt_b_de if self.lang == "de" else enc.opt_b_en,
                )
            )
        elif name == "combat" and e.combat:
            self.audio.play("alert", volume=0.95)
            self._say(t("combat_intro_v2", self.lang, enemy=e.combat.enemy_name, ehp=e.combat.enemy_hull, missiles=e.missiles))

    def _announce_cycle_report(self, info: dict) -> str:
        if info["raid_status"] == "blocked":
            raid = t("raid_blocked", self.lang, station=t(f"st_{info['raid_station']}", self.lang))
        elif info["raid_status"] == "loss":
            raid = t("raid_loss", self.lang, station=t(f"st_{info['raid_station']}", self.lang), loss=info["raid_loss"])
        else:
            raid = t("raid_none", self.lang)
        return t("cycle_report", self.lang, cycle=info["cycle"], income=info["income"], raid=raid)

    def _handle_key(self, key: int) -> None:
        if key == pygame.K_l:
            self._toggle_language()
            return
        if key == pygame.K_s and self.screen_name not in ("title", "tutorial"):
            self._say(self._status_text())
            return

        if self.screen_name == "update_confirm":
            if key in (pygame.K_RETURN, pygame.K_SPACE) and self._pending_update:
                ver = str(self._pending_update.get("version", ""))
                self._say(t("upd_downloading", self.lang, version=ver))
                ok, info = download_and_apply_update(
                    str(self._pending_update["download_url"]),
                    self._pending_update.get("sha256"),
                )
                self._pending_update = None
                self.screen_name = "tutorial"
                self._say(t("upd_done", self.lang, path=info) if ok else t("upd_error", self.lang, err=info))
            elif key == pygame.K_ESCAPE:
                self._pending_update = None
                self._enter_screen("title")
            return

        if self.screen_name == "tutorial":
            if key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_SPACE):
                self._enter_screen("dock" if self.engine.cycle > 0 and self.last_msg.startswith(("GalNet", "Story", "Kapitel", "Chapter")) else "title")
            return

        if self.screen_name == "story_view":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                ok, k, d = self.engine.try_advance_story()
                if k == "story_boss_launch":
                    self._enter_screen("combat")
                elif ok:
                    self.audio.play("fanfare")
                    self._enter_screen("dock", intro_override=t(k, self.lang, reward=d["reward"]))
                else:
                    self.audio.play("ui_boundary")
                    self._say(t(k, self.lang, **d))
            elif key == pygame.K_ESCAPE:
                self._enter_screen("dock")
            return

        if self.screen_name == "scan" and self.engine.deep_scan:
            if key == pygame.K_ESCAPE:
                self.engine.deep_scan = None
                self._enter_screen("dock")
            elif key == pygame.K_LEFT:
                diff, locked = self.engine.deep_scan_steer(-0.18)
                self.audio.play("sonar_lock" if locked else "sonar_ping", pan=max(-1.0, min(1.0, diff * 1.4)))
                if locked:
                    self._say(t("combat_lock", self.lang))
            elif key == pygame.K_RIGHT:
                diff, locked = self.engine.deep_scan_steer(0.18)
                self.audio.play("sonar_lock" if locked else "sonar_ping", pan=max(-1.0, min(1.0, diff * 1.4)))
                if locked:
                    self._say(t("combat_lock", self.lang))
            elif key in (pygame.K_SPACE, pygame.K_RETURN):
                ok, k, d = self.engine.deep_scan_lock()
                if ok:
                    self.audio.play("fanfare")
                    self._enter_screen("dock", intro_override=t(k, self.lang, **d))
                elif k == "scan_lost":
                    self.audio.play("ui_boundary")
                    self._enter_screen("dock", intro_override=t(k, self.lang))
                else:
                    self.audio.play("ui_boundary")
                    self._say(t(k, self.lang, left=d["left"], dir=t(f"scan_dir_{d['dir']}", self.lang)))
            return

        if self.screen_name == "encounter" and self.engine.encounter:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                _, k, d = self.engine.resolve_encounter(True)
                if k == "enc_distress_trap":
                    self._enter_screen("combat")
                else:
                    self.audio.play("fanfare" if "ok" in k else "hit_player")
                    self._enter_screen("dock", intro_override=t(k, self.lang, **d))
            elif key == pygame.K_ESCAPE:
                _, k, d = self.engine.resolve_encounter(False)
                self._enter_screen("dock", intro_override=t(k, self.lang, **d))
            return

        if self.screen_name == "combat":
            self._handle_combat_key(key)
            return

        items = self._get_items()
        if not items:
            return
        self.idx = max(0, min(self.idx, len(items) - 1))

        if key == pygame.K_UP:
            if self.idx > 0:
                self.idx -= 1
                self.audio.play("ui_move")
            else:
                self.audio.play("ui_boundary")
            self._say(items[self.idx][1])
            return
        if key == pygame.K_DOWN:
            if self.idx < len(items) - 1:
                self.idx += 1
                self.audio.play("ui_move")
            else:
                self.audio.play("ui_boundary")
            self._say(items[self.idx][1])
            return
        if key == pygame.K_ESCAPE:
            if self.screen_name == "title":
                self._say(t("goodbye", self.lang))
                self.running = False
            elif self.screen_name == "dock":
                self._enter_screen("title")
            else:
                self._enter_screen("dock")
            return

        # Context shortcuts
        action = items[self.idx][0]
        if self.screen_name == "market":
            if key == pygame.K_r:
                route = self.engine.best_trade_route()
                if route:
                    self._say(
                        t(
                            "route_best",
                            self.lang,
                            good=t(f"good_{route['good_id']}", self.lang),
                            buy=route["buy"],
                            dest=route["dest_name"],
                            dist=route["dist"],
                            sell=route["sell"],
                            profit=route["profit"],
                        )
                    )
                else:
                    self._say(t("route_none", self.lang))
                return
            if key in (pygame.K_x, pygame.K_DELETE, pygame.K_BACKSPACE) and action != "back":
                ok, msg_key, data = self.engine.sell_commodity(action, 1)
                self.audio.play("trade_sell" if ok else "ui_boundary")
                if ok:
                    self._say(t(msg_key, self.lang, qty=data["qty"], name=t(f"good_{data['good']}", self.lang), gain=data["gain"]))
                else:
                    self._say(t(msg_key, self.lang, **data))
                return

        if self.screen_name == "empire" and key == pygame.K_d and action.startswith("owned:"):
            st_idx = int(action.split(":")[1])
            ok, msg_key, data = self.engine.buy_drone(st_idx)
            self.audio.play("empire_coin" if ok else "ui_boundary")
            if ok:
                self._say(t(msg_key, self.lang, name=t(f"st_{data['station_id']}", self.lang)))
            else:
                self._say(t(msg_key, self.lang, **data))
            return

        if key in (pygame.K_RETURN, pygame.K_SPACE):
            self._activate_item(action)

    def _activate_item(self, action: str) -> None:
        e = self.engine
        if action == "back":
            self.audio.play("ui_select")
            self._enter_screen("dock")
            return

        if self.screen_name == "title":
            self.audio.play("ui_select")
            if action == "new":
                e.new_game()
                self.audio.play("dock")
                self._enter_screen("dock")
            elif action == "continue":
                e.load()
                self.audio.play("dock")
                self._enter_screen("dock")
            elif action == "tutorial":
                self.screen_name = "tutorial"
                self._say(t("tutorial", self.lang))
            elif action == "stereo":
                self._say(t("stereo_test", self.lang))
                self.audio.play("radar_ping", pan=-1.0)
                if not self.headless:
                    pygame.time.delay(500)
                self.audio.play("lock_on", pan=0.0)
                if not self.headless:
                    pygame.time.delay(500)
                self.audio.play("radar_ping", pan=1.0)
            elif action == "lang":
                self._toggle_language()
            elif action == "update":
                self._say(t("upd_checking", self.lang))
                res = check_for_updates(__version__)
                if res.get("error"):
                    self.screen_name = "tutorial"
                    self._say(t("upd_error", self.lang, err=res["error"]))
                elif res.get("update_available"):
                    self._pending_update = res
                    self.screen_name = "update_confirm"
                    self._say(t("upd_available", self.lang, version=res["version"]))
                else:
                    self.screen_name = "tutorial"
                    self._say(t("upd_uptodate", self.lang, version=__version__))
            elif action == "exit":
                self._say(t("goodbye", self.lang))
                self.running = False
            return

        if self.screen_name == "dock":
            if action in ("market", "nav", "missions", "shipyard", "empire", "crew"):
                self.audio.play("ui_select")
                self._enter_screen(action)
            elif action == "story":
                ch = e.current_story()
                if not ch:
                    self._say(t("story_all_done", self.lang))
                else:
                    self.screen_name = "story_view"
                    self.audio.play("ui_select")
                    self._say(
                        t(
                            "story_header",
                            self.lang,
                            title=ch.title_de if self.lang == "de" else ch.title_en,
                            brief=ch.brief_de if self.lang == "de" else ch.brief_en,
                        )
                    )
            elif action == "scan":
                ok, k, _ = e.start_deep_scan()
                if ok:
                    self._enter_screen("scan")
                else:
                    self.audio.play("ui_boundary")
                    self._say(t(k, self.lang))
            elif action == "rivals":
                all_w = sorted([e.net_worth] + [r.net_worth for r in e.rivals], reverse=True)
                rank = all_w.index(e.net_worth) + 1
                riv_str = ", ".join(f"{r.name} ({r.net_worth} Cr)" for r in e.rivals)
                ach_names = [
                    (nde if self.lang == "de" else nen)
                    for aid, nde, nen, _ in ACHIEVEMENTS
                    if aid in e.achievements
                ]
                news = e.galnet_news_de if self.lang == "de" else e.galnet_news_en
                self.screen_name = "tutorial"
                self._say(
                    t(
                        "rivals_summary",
                        self.lang,
                        news=news,
                        worth=e.net_worth,
                        rank=rank,
                        rivals=riv_str,
                        ach=len(e.achievements),
                        ach_list=", ".join(ach_names) if ach_names else "-",
                    )
                )
            elif action == "missile":
                ok, k, d = e.buy_missile()
                self.audio.play("trade_buy" if ok else "ui_boundary")
                self._say(t(k, self.lang, **d))
            elif action == "scoop":
                ok, k, d = e.scoop_fuel()
                self.audio.play("scoop" if ok else "ui_boundary")
                self._say(t(k, self.lang, **d))
            elif action == "refuel":
                ok, k, d = e.refuel()
                self.audio.play("trade_buy" if ok else "ui_boundary")
                self._say(t(k, self.lang, **d))
            elif action == "repair":
                ok, k, d = e.repair_hull()
                self.audio.play("trade_buy" if ok else "ui_boundary")
                self._say(t(k, self.lang, **d))
            elif action == "cycle":
                info = e.advance_cycle()
                self.audio.play("empire_coin")
                self._say(self._announce_cycle_report(info))
            elif action == "status":
                self._say(self._status_text())
            elif action == "save":
                e.save()
                self.audio.play("ui_select")
                self._say(t("saved_ok", self.lang))
            elif action == "title":
                self._enter_screen("title")
            return

        if self.screen_name == "market":
            ok, k, d = e.buy_commodity(action, 1)
            self.audio.play("trade_buy" if ok else "ui_boundary")
            if ok:
                self._say(t(k, self.lang, qty=d["qty"], name=t(f"good_{d['good']}", self.lang), cost=d["cost"]))
            else:
                self._say(t(k, self.lang, **d))
            return

        if self.screen_name == "nav":
            ok, k, d = e.jump_to(action)
            if not ok:
                self.audio.play("ui_boundary")
                self._say(t(k, self.lang, **d))
            elif k == "jump_pirate":
                self.audio.play("warp")
                self._enter_screen("combat")
            elif k == "jump_encounter":
                self.audio.play("warp")
                self._enter_screen("encounter")
            else:
                self.audio.play("warp")
                msg = t(k, self.lang, system=d["system"], cycle=d["cycle"])
                rep = self._announce_cycle_report(d["cycle_info"])
                self._enter_screen("dock", intro_override=f"{msg} {rep}")
            return

        if self.screen_name == "crew":
            if action.startswith("hire:"):
                ok, k, d = e.hire_officer(action.split(":")[1])
                self.audio.play("fanfare" if ok else "ui_boundary")
                if ok:
                    self._say(t(k, self.lang, name=d["name"], role=t(f"role_{d['role']}", self.lang)))
                else:
                    self._say(t(k, self.lang, **d))
            elif action.startswith("dismiss:"):
                ok, k, d = e.dismiss_officer(int(action.split(":")[1]))
                self.audio.play("ui_select" if ok else "ui_boundary")
                self._say(t(k, self.lang, **d))
            return

        if self.screen_name == "missions" and action.startswith("m:"):
            midx = int(action.split(":")[1])
            ok, k, d = e.interact_mission(midx)
            if k == "mission_bounty_launch":
                self._enter_screen("combat")
            elif k == "mission_completed":
                m = d["mission"]
                self.audio.play("empire_coin")
                self._say(t(k, self.lang, reward=m.reward, rep=m.rep_reward, faction=t(f"fac_{m.faction}", self.lang)))
            elif ok:
                m = d["mission"]
                self.audio.play("ui_select")
                title = m.title_de if self.lang == "de" else m.title_en
                self._say(t(k, self.lang, title=title))
            else:
                self.audio.play("ui_boundary")
                self._say(t(k, self.lang))
            return

        if self.screen_name == "shipyard":
            if action.startswith("ship:"):
                ok, k, d = e.buy_ship(action.split(":")[1])
                self.audio.play("empire_coin" if ok else "ui_boundary")
                self._say(t(k, self.lang, **d))
            elif action.startswith("up:"):
                ok, k, d = e.buy_upgrade(action.split(":")[1])
                self.audio.play("empire_coin" if ok else "ui_boundary")
                if ok:
                    self._say(t(k, self.lang, name=t(f"up_{d['key']}", self.lang), lvl=d["lvl"]))
                else:
                    self._say(t(k, self.lang, **d))
            return

        if self.screen_name == "empire":
            if action.startswith("build:"):
                ok, k, d = e.build_station(action.split(":")[1])
                self.audio.play("empire_coin" if ok else "ui_boundary")
                if ok:
                    self._say(t(k, self.lang, name=t(f"st_{d['station_id']}", self.lang), system=d["system"]))
                else:
                    self._say(t(k, self.lang, **d))
            elif action.startswith("owned:"):
                ok, k, d = e.buy_freighter(int(action.split(":")[1]))
                self.audio.play("empire_coin" if ok else "ui_boundary")
                if ok:
                    self._say(t(k, self.lang, name=t(f"st_{d['station_id']}", self.lang), income=d["income"]))
                else:
                    self._say(t(k, self.lang, **d))

    def _handle_combat_key(self, key: int) -> None:
        e = self.engine
        if not e.combat:
            self._enter_screen("dock")
            return
        if key == pygame.K_LEFT:
            locked, angle = e.combat_steer(-0.22)
            self.audio.play("lock_on" if locked else "radar_ping", pan=angle)
            if locked and not self._was_locked:
                self._say(t("combat_lock", self.lang))
            self._was_locked = locked
        elif key == pygame.K_RIGHT:
            locked, angle = e.combat_steer(0.22)
            self.audio.play("lock_on" if locked else "radar_ping", pan=angle)
            if locked and not self._was_locked:
                self._say(t("combat_lock", self.lang))
            self._was_locked = locked
        elif key in (pygame.K_SPACE, pygame.K_RETURN):
            self.audio.play("laser", pan=e.combat.enemy_angle)
            res, d = e.combat_fire()
            if res == "combat_win":
                self.audio.play("explosion")
                self._enter_screen("dock", intro_override=t("combat_win", self.lang, reward=d["reward"]))
            elif res == "combat_hit":
                self.audio.play("hit_enemy", pan=e.combat.enemy_angle if e.combat else 0.0)
                self._say(t("combat_hit", self.lang, ehp=d["ehp"]))
            else:
                self._say(t("combat_miss", self.lang))
        elif key == pygame.K_f:
            res, d = e.combat_fire_missile()
            if res == "combat_win":
                self.audio.play("missile")
                self.audio.play("explosion")
                self._enter_screen("dock", intro_override=t("combat_win", self.lang, reward=d["reward"]))
            elif res == "combat_missile_hit":
                self.audio.play("missile")
                self._say(t(res, self.lang, **d))
            else:
                self.audio.play("ui_boundary")
                self._say(t(res, self.lang))
        elif key == pygame.K_1:
            e.combat_set_power("weapons")
            self.audio.play("power_shift")
            self._say(t("combat_power", self.lang, mode=t("pwr_weapons", self.lang)))
        elif key == pygame.K_2:
            e.combat_set_power("shields")
            self.audio.play("power_shift")
            self._say(t("combat_power", self.lang, mode=t("pwr_shields", self.lang)))
        elif key == pygame.K_3:
            e.combat_set_power("engines")
            self.audio.play("power_shift")
            self._say(t("combat_power", self.lang, mode=t("pwr_engines", self.lang)))
        elif key == pygame.K_e:
            ok, k, d = e.combat_shield_boost()
            self.audio.play("shield_boost" if ok else "ui_boundary")
            self._say(t(k, self.lang, **d))
        elif key in (pygame.K_w, pygame.K_ESCAPE):
            ok, k, d = e.combat_escape()
            if ok:
                self.audio.play("warp")
                self._enter_screen("dock", intro_override=t(k, self.lang, system=d["system"]))
            else:
                self.audio.play("ui_boundary")
                self._say(t(k, self.lang))

    def _update(self, dt: float) -> None:
        if self.screen_name == "combat" and self.engine.combat:
            self._radar_timer -= dt
            if self._radar_timer <= 0:
                self._radar_timer = 0.55
                ang = self.engine.combat.enemy_angle
                self.audio.play("lock_on" if abs(ang) <= 0.24 else "radar_ping", pan=ang, volume=0.75)
            ev = self.engine.combat_tick(dt)
            if ev:
                kind, d = ev
                if kind == "combat_enemy_hit":
                    self.audio.play("hit_player")
                    self._say(t(kind, self.lang, shields=d["shields"], hull=d["hull"]))
                elif kind == "combat_destroyed":
                    self.audio.play("explosion")
                    self._enter_screen("dock", intro_override=t(kind, self.lang, penalty=d["penalty"]))

    def _draw(self) -> None:
        if self.headless or not self.screen:
            return
        self.screen.fill((7, 11, 22))
        e = self.engine
        hdr = f"STELLAR FRONTIER v{__version__} [{self.lang.upper()}]  |  {e.current_system.name}  |  {e.credits} Cr  |  Fuel {e.fuel}/{e.max_fuel}"
        self.screen.blit(self.font_lg.render(hdr[:82], True, (110, 210, 255)), (20, 16))

        if self.screen_name == "combat" and e.combat:
            c = e.combat
            pygame.draw.rect(self.screen, (20, 30, 52), (40, 120, WINDOW_W - 80, 180), border_radius=12)
            # Center crosshair
            cx = WINDOW_W // 2
            pygame.draw.line(self.screen, (80, 240, 160), (cx, 130), (cx, 290), 2)
            # Enemy blip
            ex = int(cx + c.enemy_angle * (WINDOW_W // 2 - 90))
            col = (255, 220, 70) if abs(c.enemy_angle) <= 0.24 else (255, 85, 85)
            pygame.draw.circle(self.screen, col, (ex, 210), 16)
            info = f"Target: {c.enemy_name}  Hull: {c.enemy_hull}/{c.enemy_max_hull}  |  Shields: {e.shields}  Hull: {e.hull}"
            self.screen.blit(self.font_md.render(info, True, (245, 248, 255)), (40, 325))
        else:
            items = self._get_items()
            start = max(0, self.idx - 5)
            y = 74
            for i in range(start, min(len(items), start + 11)):
                sel = i == self.idx
                if sel:
                    pygame.draw.rect(self.screen, (24, 44, 78), (18, y - 3, WINDOW_W - 36, 32), border_radius=6)
                col = (255, 235, 110) if sel else (210, 222, 238)
                prefix = "▶ " if sel else "   "
                self.screen.blit(self.font_md.render((prefix + items[i][1])[:96], True, col), (24, y))
                y += 35

        self.screen.blit(self.font_sm.render(self.last_msg[:115], True, (150, 225, 210)), (20, WINDOW_H - 36))
        pygame.display.flip()

    def run(self) -> int:
        if self.headless:
            self._enter_screen("title")
            self._activate_item("new")
            self.engine.buy_commodity("chips", 1)
            self.engine.build_station("solar")
            self.engine.advance_cycle()
            self.shutdown()
            return 0

        clock = pygame.time.Clock()
        self._enter_screen("title")
        while self.running:
            dt = min(0.05, clock.tick(60) / 1000.0)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F4 and (event.mod & pygame.KMOD_ALT):
                        self.running = False
                    else:
                        self._handle_key(event.key)
            self._update(dt)
            self._draw()

        self.shutdown()
        return 0

    def shutdown(self) -> None:
        self.audio.shutdown()
        self.tts.shutdown()
        if not self.headless:
            pygame.quit()


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stellar Frontier")
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args(argv)
    app = StellarFrontierApp(headless=args.smoke_test)
    rc = app.run()
    if args.smoke_test:
        print(f"SMOKE_TEST_OK StellarFrontier v{__version__}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
