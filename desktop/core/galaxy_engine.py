"""Core Galactic Simulation, Story Campaign, Crew, Anomalies, Economy, Empire & Stereo Combat Engine (v1.1.0)."""

from __future__ import annotations

import json
import math
import os
import random
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class StarSystem:
    id: str
    name: str
    x: float
    y: float
    faction: str  # fed, emp, guild, rim
    security: float  # 0.1 .. 1.0
    economy: str  # agri, mining, hightech, industrial, military, frontier
    has_gas_giant: bool
    event: str = "none"
    scanned: bool = False


@dataclass
class Commodity:
    id: str
    base_price: int
    cheap_in: Tuple[str, ...]
    dear_in: Tuple[str, ...]


@dataclass
class ShipDef:
    id: str
    name: str
    price: int
    cargo: int
    hull: int
    shields: int
    fuel: int
    jump_range: float
    laser_power: int
    max_missiles: int


@dataclass
class StationDef:
    id: str
    cost: int
    base_income: int
    freighter_cost: int
    drone_cost: int


@dataclass
class OwnedStation:
    station_id: str
    system_id: str
    freighters: int = 0
    drones: int = 0


@dataclass
class Officer:
    id: str
    name: str
    role: str  # navigator, gunner, trader, engineer, fleet
    hire_cost: int
    salary: int
    level: int = 1
    xp: int = 0


@dataclass
class Mission:
    id: str
    kind: str  # cargo, bounty, passenger, recon, boss
    title_de: str
    title_en: str
    origin_id: str
    dest_id: str
    faction: str
    reward: int
    rep_reward: int
    active: bool = False


@dataclass
class StoryChapter:
    step: int
    target_system: str
    title_de: str
    title_en: str
    brief_de: str
    brief_en: str
    kind: str  # visit_scan, deliver_chips, defeat_boss, build_station, final_boss
    reward: int


@dataclass
class RivalCorp:
    id: str
    name: str
    net_worth: int
    stations: int
    growth_rate: float


@dataclass
class CombatState:
    enemy_name: str
    enemy_class: str  # drone, raider, gunship, boss
    enemy_hull: int
    enemy_max_hull: int
    enemy_angle: float  # -1.0 (far left) .. +1.0 (far right)
    enemy_vel: float
    enemy_attack_timer: float
    enemy_dmg_min: int
    enemy_dmg_max: int
    reward: int
    bounty_mission_id: Optional[str] = None
    story_boss: bool = False
    target_system_id: str = "sol"
    power_mode: str = "balanced"  # weapons, shields, engines, balanced


@dataclass
class DeepScanState:
    system_id: str
    target_angle: float  # -1.0 .. +1.0
    cursor_angle: float = 0.0
    kind: str = "wreck"  # wreck, asteroid, artifact, sos
    scans_left: int = 8


@dataclass
class RandomEncounter:
    kind: str  # distress, smuggler, solar_flare, derelict_pod
    title_de: str
    title_en: str
    desc_de: str
    desc_en: str
    opt_a_de: str
    opt_a_en: str
    opt_b_de: str
    opt_b_en: str
    dest_id: str


COMMODITIES: List[Commodity] = [
    Commodity("water", 40, ("agri", "frontier"), ("mining", "industrial")),
    Commodity("food", 65, ("agri",), ("mining", "hightech", "military")),
    Commodity("ore", 110, ("mining", "frontier"), ("industrial", "hightech")),
    Commodity("fuel", 95, ("mining", "industrial"), ("frontier", "agri")),
    Commodity("chips", 240, ("hightech",), ("industrial", "military", "frontier")),
    Commodity("meds", 210, ("hightech", "agri"), ("frontier", "military", "mining")),
    Commodity("machinery", 290, ("industrial",), ("mining", "agri", "frontier")),
    Commodity("luxury", 420, ("hightech", "agri"), ("military", "industrial")),
    Commodity("weapons", 520, ("military", "industrial"), ("frontier",)),
    Commodity("isotopes", 680, ("frontier", "mining"), ("hightech", "military")),
]

SHIPS: List[ShipDef] = [
    ShipDef("scout", "Sparrow Scout", 0, 14, 90, 55, 45, 14.0, 15, 4),
    ShipDef("trader", "Aurora Trader", 4500, 36, 130, 85, 70, 18.0, 19, 6),
    ShipDef("interceptor", "Valkyrie Interceptor", 8500, 20, 165, 140, 65, 20.0, 34, 10),
    ShipDef("hauler", "Atlas Heavy Hauler", 16000, 75, 225, 150, 100, 22.0, 26, 8),
    ShipDef("corvette", "Sovereign Corvette", 32000, 50, 340, 260, 120, 28.0, 54, 14),
    ShipDef("carrier", "Titan Command Carrier", 75000, 140, 540, 420, 175, 36.0, 78, 22),
]

STATION_DEFS: List[StationDef] = [
    StationDef("solar", 3200, 380, 900, 650),
    StationDef("mine", 5500, 680, 1200, 800),
    StationDef("fab", 9500, 1250, 1800, 1100),
    StationDef("med", 13000, 1750, 2200, 1300),
    StationDef("hub", 24000, 3400, 3500, 1800),
]

OFFICER_POOL: List[Officer] = [
    Officer("nav_kira", "Kira Vance", "navigator", 1200, 65),
    Officer("gun_marcus", "Marcus Cole", "gunner", 1500, 80),
    Officer("trd_lena", "Elena Rostova", "trader", 1400, 75),
    Officer("eng_tomas", "Tomas Lindqvist", "engineer", 1600, 85),
    Officer("flt_zara", "Admiral Zara", "fleet", 2600, 120),
]

STORY_CHAPTERS: List[StoryChapter] = [
    StoryChapter(
        0, "lave",
        "Kapitel 1: Das Signal von Lave", "Chapter 1: The Signal at Lave",
        "Ein verschlüsseltes Notsignal aus der alten Galaxie wurde in Lave Crossroads geortet. Fliege nach Lave Crossroads und starte dort den Tiefenraum-Scanner!",
        "An encrypted ancient signal was detected at Lave Crossroads. Jump to Lave Crossroads and run the Deep-Space Scanner!",
        "visit_scan", 1200,
    ),
    StoryChapter(
        1, "vega",
        "Kapitel 2: Versorgungsengpass auf Vega Hub", "Chapter 2: Supply Run to Vega Hub",
        "Die Forscher auf Vega Hub brauchen 3 Mikrochips, um das Signal zu entschlüsseln. Kaufe 3 Mikrochips (z. B. auf Sol Prime) und liefere sie auf Vega Hub ab!",
        "Researchers at Vega Hub need 3 Microchips to decode the signal. Buy 3 Microchips (e.g. at Sol Prime) and deliver them at Vega Hub!",
        "deliver_chips", 2400,
    ),
    StoryChapter(
        2, "freeport",
        "Kapitel 3: Korsaren-Königin Vex", "Chapter 3: Corsair Queen Vex",
        "Die Piratenanführerin Vex hat die Entschlüsselungsdaten in Freeport Omega gestohlen! Reise nach Freeport Omega und besiege ihr Flaggschiff im Kampf!",
        "Pirate leader Vex stole the decryption keys in Freeport Omega! Travel to Freeport Omega and defeat her flagship in combat!",
        "defeat_boss", 4000,
    ),
    StoryChapter(
        3, "helios",
        "Kapitel 4: Eigener Brückenkopf", "Chapter 4: Forward Operating Base",
        "Für den Vorstoß in den gefährlichen Grenzsektor brauchst du ein stabiles Einkommen. Errichte mindestens eine eigene Raumstation irgendwo in der Galaxie!",
        "To push into the dangerous Frontier Rim you need steady income. Build at least one space station anywhere in the galaxy!",
        "build_station", 3500,
    ),
    StoryChapter(
        4, "nebula",
        "Kapitel 5: Relikt im Nebel", "Chapter 5: Relic in the Nebula",
        "Die entschlüsselte Sternenkarte zeigt auf Nebula Outpost. Rüste deinen Hyperdrive auf, fliege nach Nebula Outpost und scanne die uralte Anomalie!",
        "The decoded star chart points to Nebula Outpost. Upgrade your Hyperdrive, jump to Nebula Outpost, and scan the ancient anomaly!",
        "visit_scan", 6000,
    ),
    StoryChapter(
        5, "void",
        "Kapitel 6: Der Leviathan der Leere", "Chapter 6: The Void Leviathan",
        "Am Rand der Galaxie (Void's Edge) bewacht der riesige Dreadnought 'Void Leviathan' das letzte Relikt. Besiege ihn und sichere den Frieden der Galaxie!",
        "At Void's Edge, the massive Dreadnought 'Void Leviathan' guards the final relic. Defeat it to secure the galaxy!",
        "final_boss", 15000,
    ),
]

ACHIEVEMENTS: List[Tuple[str, str, str, int]] = [
    ("first_trade", "Erster Handel", "First Trade", 250),
    ("first_scan", "Tiefenraum-Entdecker", "Deep-Space Explorer", 400),
    ("pirate_hunter", "Piratenjäger (3 Siege)", "Pirate Hunter (3 Wins)", 800),
    ("boss_slayer", "Boss-Bezwinger", "Boss Slayer", 2000),
    ("empire_baron", "Stationen-Baron (2 Stationen)", "Station Baron (2 Stations)", 1500),
    ("crew_captain", "Kommandant mit Crew (2 Offiziere)", "Crew Commander (2 Officers)", 900),
    ("wealth_25k", "Handelsmagnat (25.000 Cr)", "Trade Magnate (25,000 Cr)", 2000),
    ("campaign_hero", "Retter der Galaxie (Kampagne fertig)", "Savior of the Galaxy (Campaign Complete)", 5000),
]

UPGRADE_KEYS = ("drive", "shields", "lasers", "cargo", "scoop", "radar")
POWER_MODES = ("balanced", "weapons", "shields", "engines")

GALAXY_SEED_SYSTEMS: List[StarSystem] = [
    StarSystem("sol", "Sol Prime", 0.0, 0.0, "fed", 0.95, "hightech", True),
    StarSystem("alpha", "Alpha Centauri", 6.0, 4.0, "fed", 0.90, "agri", False),
    StarSystem("vega", "Vega Hub", 11.0, -5.0, "fed", 0.85, "industrial", True),
    StarSystem("sirius", "Sirius Orbital", 4.0, -9.0, "fed", 0.88, "mining", False),
    StarSystem("lave", "Lave Crossroads", -8.0, 3.0, "guild", 0.72, "agri", False),
    StarSystem("freeport", "Freeport Omega", -14.0, -4.0, "guild", 0.65, "industrial", True),
    StarSystem("helios", "Helios Refinery", -10.0, 11.0, "guild", 0.70, "mining", True),
    StarSystem("meridian", "Meridian Exchange", -3.0, 14.0, "guild", 0.78, "hightech", False),
    StarSystem("achenar", "Achenar Citadel", 18.0, 9.0, "emp", 0.92, "military", True),
    StarSystem("imperia", "Imperia Nova", 24.0, 3.0, "emp", 0.88, "hightech", False),
    StarSystem("valhalla", "Valhalla Dock", 20.0, -10.0, "emp", 0.80, "industrial", True),
    StarSystem("bastion", "Bastion IV", 14.0, -16.0, "emp", 0.85, "military", False),
    StarSystem("kepler", "Kepler Drift", -20.0, 12.0, "rim", 0.35, "frontier", True),
    StarSystem("obsidian", "Obsidian Belt", -24.0, -12.0, "rim", 0.25, "mining", False),
    StarSystem("nebula", "Nebula Outpost", 2.0, 24.0, "rim", 0.30, "frontier", True),
    StarSystem("void", "Void's Edge", -12.0, -24.0, "rim", 0.15, "frontier", True),
]


class GalaxyEngine:
    """Expanded deterministic game engine for Stellar Frontier v1.1.0."""

    def __init__(self, seed: Optional[int] = None, save_path: Optional[str] = None) -> None:
        self.rng = random.Random(seed)
        if save_path is None:
            base = os.path.join(os.path.expanduser("~"), ".stellar_frontier")
            os.makedirs(base, exist_ok=True)
            save_path = os.path.join(base, "save.json")
        self.save_path = save_path
        self.new_game()

    def new_game(self) -> None:
        self.cycle: int = 1
        self.credits: int = 1800
        self.current_system_id: str = "sol"
        self.ship_id: str = "scout"
        self.upgrades: Dict[str, int] = {k: 1 for k in UPGRADE_KEYS}
        self.crew: List[Officer] = []
        self.hull: int = self.max_hull
        self.shields: int = self.max_shields
        self.fuel: int = self.max_fuel
        self.missiles: int = 2
        self.cargo: Dict[str, int] = {c.id: 0 for c in COMMODITIES}
        self.reputation: Dict[str, int] = {"fed": 10, "emp": 0, "guild": 10, "rim": 0}
        self.stations: List[OwnedStation] = []
        self.missions: List[Mission] = []
        self.story_step: int = 0  # 0..len(STORY_CHAPTERS); == len means complete
        self.achievements: List[str] = []
        self.rivals: List[RivalCorp] = [
            RivalCorp("helios_corp", "Helios Logistics", 12000, 2, 1.04),
            RivalCorp("vanguard", "Vanguard Mining Corp", 22000, 4, 1.045),
            RivalCorp("obsidian_syn", "Obsidian Syndicate", 45000, 6, 1.05),
        ]
        self.galnet_news_de: str = "GalNet: Die Handelsrouten im Sol-Sektor boomen. Gerüchte über ein uraltes Signal in Lave Crossroads!"
        self.galnet_news_en: str = "GalNet: Trade lanes around Sol are booming. Rumors of an ancient signal in Lave Crossroads!"
        self.combat: Optional[CombatState] = None
        self.deep_scan: Optional[DeepScanState] = None
        self.encounter: Optional[RandomEncounter] = None
        self.stats = {
            "trades": 0,
            "jumps": 0,
            "pirates_defeated": 0,
            "bosses_defeated": 0,
            "missions_done": 0,
            "anomalies_found": 0,
        }

        self.systems: Dict[str, StarSystem] = {
            s.id: StarSystem(
                s.id, s.name, s.x, s.y, s.faction, s.security, s.economy, s.has_gas_giant, "none", False
            )
            for s in GALAXY_SEED_SYSTEMS
        }
        self.market_stock: Dict[str, Dict[str, int]] = {}
        self.market_prices: Dict[str, Dict[str, Tuple[int, int]]] = {}
        self._refresh_markets()
        self._generate_system_missions()

    # --- Officer bonus helpers ---
    def _officer_level(self, role: str) -> int:
        return sum(o.level for o in self.crew if o.role == role)

    def _award_crew_xp(self, amount: int) -> None:
        for o in self.crew:
            o.xp += amount
            while o.level < 5 and o.xp >= o.level * 100:
                o.xp -= o.level * 100
                o.level += 1

    # --- Derived ship stats ---
    @property
    def ship(self) -> ShipDef:
        for s in SHIPS:
            if s.id == self.ship_id:
                return s
        return SHIPS[0]

    @property
    def current_system(self) -> StarSystem:
        return self.systems[self.current_system_id]

    @property
    def max_hull(self) -> int:
        return self.ship.hull

    @property
    def max_shields(self) -> int:
        return self.ship.shields + (self.upgrades["shields"] - 1) * 35

    @property
    def max_fuel(self) -> int:
        return self.ship.fuel + (self.upgrades["drive"] - 1) * 15

    @property
    def max_cargo(self) -> int:
        return self.ship.cargo + (self.upgrades["cargo"] - 1) * 8

    @property
    def max_missiles(self) -> int:
        return self.ship.max_missiles

    @property
    def jump_range(self) -> float:
        return self.ship.jump_range + (self.upgrades["drive"] - 1) * 5.0 + self._officer_level("navigator") * 3.0

    @property
    def laser_damage(self) -> int:
        base = self.ship.laser_power + (self.upgrades["lasers"] - 1) * 10
        gunner_mult = 1.0 + 0.18 * self._officer_level("gunner")
        pwr_mult = 1.30 if (self.combat and self.combat.power_mode == "weapons") else 1.0
        return int(round(base * gunner_mult * pwr_mult))

    @property
    def cargo_used(self) -> int:
        return sum(self.cargo.values())

    @property
    def net_worth(self) -> int:
        station_val = sum(next(d.cost for d in STATION_DEFS if d.id == st.station_id) for st in self.stations)
        return self.credits + self.ship.price + station_val

    def distance(self, sys_a: str, sys_b: str) -> float:
        a = self.systems[sys_a]
        b = self.systems[sys_b]
        return round(math.hypot(a.x - b.x, a.y - b.y), 1)

    def fuel_cost(self, dist: float) -> int:
        nav_bonus = min(0.35, self._officer_level("navigator") * 0.10)
        efficiency = max(0.45, 1.0 - (self.upgrades["drive"] - 1) * 0.10 - nav_bonus)
        return max(2, int(math.ceil(dist * 1.1 * efficiency)))

    def faction_rank_index(self, faction: str) -> int:
        rep = self.reputation.get(faction, 0)
        if rep >= 200:
            return 4
        if rep >= 100:
            return 3
        if rep >= 45:
            return 2
        if rep >= 15:
            return 1
        return 0

    # --- Achievements ---
    def check_achievements(self) -> List[Tuple[str, str, str, int]]:
        unlocked: List[Tuple[str, str, str, int]] = []
        checks = {
            "first_trade": self.stats["trades"] >= 1,
            "first_scan": self.stats["anomalies_found"] >= 1,
            "pirate_hunter": self.stats["pirates_defeated"] >= 3,
            "boss_slayer": self.stats["bosses_defeated"] >= 1,
            "empire_baron": len(self.stations) >= 2,
            "crew_captain": len(self.crew) >= 2,
            "wealth_25k": self.net_worth >= 25000,
            "campaign_hero": self.story_step >= len(STORY_CHAPTERS),
        }
        for aid, name_de, name_en, bonus in ACHIEVEMENTS:
            if aid not in self.achievements and checks.get(aid, False):
                self.achievements.append(aid)
                self.credits += bonus
                unlocked.append((aid, name_de, name_en, bonus))
        return unlocked

    # --- Story Campaign ---
    def current_story(self) -> Optional[StoryChapter]:
        if 0 <= self.story_step < len(STORY_CHAPTERS):
            return STORY_CHAPTERS[self.story_step]
        return None

    def try_advance_story(self) -> Tuple[bool, str, Dict[str, object]]:
        ch = self.current_story()
        if not ch:
            return False, "story_all_done", {}
        if ch.kind == "visit_scan":
            if self.current_system_id == ch.target_system and self.current_system.scanned:
                return self._complete_story_chapter(ch)
            return False, "story_not_ready", {"target": self.systems[ch.target_system].name}
        if ch.kind == "deliver_chips":
            if self.current_system_id == ch.target_system and self.cargo.get("chips", 0) >= 3:
                self.cargo["chips"] -= 3
                return self._complete_story_chapter(ch)
            return False, "story_need_chips", {"target": self.systems[ch.target_system].name}
        if ch.kind == "build_station":
            if len(self.stations) >= 1:
                return self._complete_story_chapter(ch)
            return False, "story_need_station", {}
        if ch.kind in ("defeat_boss", "final_boss"):
            if self.current_system_id != ch.target_system:
                return False, "story_not_ready", {"target": self.systems[ch.target_system].name}
            boss_name = "Korsaren-Flaggschiff Vex" if ch.kind == "defeat_boss" else "Void Leviathan Dreadnought"
            boss_hp = 135 if ch.kind == "defeat_boss" else 240
            self.combat = CombatState(
                enemy_name=boss_name,
                enemy_class="boss",
                enemy_hull=boss_hp,
                enemy_max_hull=boss_hp,
                enemy_angle=0.75,
                enemy_vel=-0.38,
                enemy_attack_timer=2.5,
                enemy_dmg_min=16 if ch.kind == "defeat_boss" else 24,
                enemy_dmg_max=28 if ch.kind == "defeat_boss" else 40,
                reward=ch.reward,
                story_boss=True,
                target_system_id=self.current_system_id,
            )
            return True, "story_boss_launch", {"boss": boss_name}
        return False, "story_not_ready", {"target": self.systems[ch.target_system].name}

    def _complete_story_chapter(self, ch: StoryChapter) -> Tuple[bool, str, Dict[str, object]]:
        self.credits += ch.reward
        self.story_step += 1
        self._award_crew_xp(60)
        ach = self.check_achievements()
        return True, "story_chapter_done", {"chapter": ch, "reward": ch.reward, "achievements": ach}

    # --- Deep-Space Anomaly Scanner (Stereo Sonar Mini-Game) ---
    def start_deep_scan(self) -> Tuple[bool, str, Dict[str, object]]:
        if self.current_system.scanned:
            return False, "scan_already_done", {}
        kind = self.rng.choice(["wreck", "asteroid", "artifact", "sos"])
        angle = round(self.rng.uniform(-0.85, 0.85), 2)
        self.deep_scan = DeepScanState(
            system_id=self.current_system_id,
            target_angle=angle,
            cursor_angle=0.0,
            kind=kind,
            scans_left=8 + self.upgrades["radar"] * 2,
        )
        return True, "scan_started", {"angle": angle}

    def deep_scan_steer(self, delta: float) -> Tuple[float, bool]:
        if not self.deep_scan:
            return 0.0, False
        self.deep_scan.cursor_angle = max(-1.0, min(1.0, self.deep_scan.cursor_angle + delta))
        diff = self.deep_scan.target_angle - self.deep_scan.cursor_angle
        locked = abs(diff) <= (0.18 + self.upgrades["radar"] * 0.02)
        return diff, locked

    def deep_scan_lock(self) -> Tuple[bool, str, Dict[str, object]]:
        if not self.deep_scan:
            return False, "scan_already_done", {}
        ds = self.deep_scan
        diff = abs(ds.target_angle - ds.cursor_angle)
        tol = 0.20 + self.upgrades["radar"] * 0.02
        if diff > tol:
            ds.scans_left -= 1
            if ds.scans_left <= 0:
                self.deep_scan = None
                return False, "scan_lost", {}
            return False, "scan_miss", {"left": ds.scans_left, "dir": "left" if ds.target_angle < ds.cursor_angle else "right"}

        # Success! Resolve anomaly discovery
        self.current_system.scanned = True
        self.stats["anomalies_found"] += 1
        self._award_crew_xp(35)
        kind = ds.kind
        self.deep_scan = None
        if kind == "wreck":
            cr = self.rng.randint(450, 1100)
            self.credits += cr
            missiles_found = 1 if self.missiles < self.max_missiles else 0
            self.missiles += missiles_found
            self.check_achievements()
            return True, "scan_found_wreck", {"credits": cr, "missiles": missiles_found}
        if kind == "asteroid":
            free = max(0, self.max_cargo - self.cargo_used)
            ore_qty = min(free, self.rng.randint(3, 6))
            self.cargo["ore"] = self.cargo.get("ore", 0) + ore_qty
            cr = self.rng.randint(250, 550)
            self.credits += cr
            self.check_achievements()
            return True, "scan_found_asteroid", {"ore": ore_qty, "credits": cr}
        if kind == "artifact":
            cr = self.rng.randint(900, 1900)
            self.credits += cr
            self.check_achievements()
            return True, "scan_found_artifact", {"credits": cr}
        # sos
        cr = self.rng.randint(500, 950)
        self.credits += cr
        fac = self.current_system.faction
        self.reputation[fac] = self.reputation.get(fac, 0) + 15
        self.check_achievements()
        return True, "scan_found_sos", {"credits": cr, "faction": fac}

    # --- Crew & Officers ---
    def available_officers(self) -> List[Officer]:
        hired_ids = {o.id for o in self.crew}
        return [o for o in OFFICER_POOL if o.id not in hired_ids]

    def hire_officer(self, officer_id: str) -> Tuple[bool, str, Dict[str, object]]:
        if len(self.crew) >= 3:
            return False, "crew_full", {}
        if any(o.id == officer_id for o in self.crew):
            return False, "crew_already", {}
        proto = next((o for o in OFFICER_POOL if o.id == officer_id), None)
        if not proto:
            return False, "err_credits", {"need": 0}
        if self.credits < proto.hire_cost:
            return False, "err_credits", {"need": proto.hire_cost}
        self.credits -= proto.hire_cost
        self.crew.append(Officer(proto.id, proto.name, proto.role, proto.hire_cost, proto.salary, 1, 0))
        self.check_achievements()
        return True, "crew_hired", {"name": proto.name, "role": proto.role}

    def dismiss_officer(self, idx: int) -> Tuple[bool, str, Dict[str, object]]:
        if idx < 0 or idx >= len(self.crew):
            return False, "crew_already", {}
        removed = self.crew.pop(idx)
        return True, "crew_dismissed", {"name": removed.name}

    # --- Economy & Markets ---
    def _refresh_markets(self) -> None:
        events = ["none", "none", "none", "boom", "famine", "blockade", "tech", "ore"]
        for sid, sys_obj in self.systems.items():
            if self.cycle > 1 and self.rng.random() < 0.28:
                sys_obj.event = self.rng.choice(events)
            prices: Dict[str, Tuple[int, int]] = {}
            stock: Dict[str, int] = {}
            trader_lvl = self._officer_level("trader")
            buy_disc = max(0.80, 1.0 - trader_lvl * 0.04)
            sell_bonus = min(1.22, 1.0 + trader_lvl * 0.05)

            for c in COMMODITIES:
                mult = 1.0
                if sys_obj.economy in c.cheap_in:
                    mult *= 0.72
                if sys_obj.economy in c.dear_in:
                    mult *= 1.38
                if sys_obj.event == "boom":
                    mult *= 1.25
                elif sys_obj.event == "famine" and c.id in ("food", "water", "meds"):
                    mult *= 1.65
                elif sys_obj.event == "blockade" and c.id in ("weapons", "fuel"):
                    mult *= 1.55
                elif sys_obj.event == "tech" and c.id in ("chips", "isotopes"):
                    mult *= 0.70
                elif sys_obj.event == "ore" and c.id == "ore":
                    mult *= 0.65

                jitter = self.rng.uniform(0.92, 1.08)
                buy = max(12, int(round(c.base_price * mult * jitter * buy_disc)))
                sell = max(10, int(round(buy * 0.90 * sell_bonus)))
                prices[c.id] = (buy, sell)
                base_stock = 35 if sys_obj.economy in c.cheap_in else 14
                stock[c.id] = max(4, int(base_stock * self.rng.uniform(0.7, 1.4)))
            self.market_prices[sid] = prices
            self.market_stock[sid] = stock

    def buy_commodity(self, good_id: str, qty: int = 1) -> Tuple[bool, str, Dict[str, object]]:
        if qty <= 0:
            return False, "err_stock", {}
        buy_price, _ = self.market_prices[self.current_system_id][good_id]
        stock = self.market_stock[self.current_system_id][good_id]
        if stock < qty:
            return False, "err_stock", {}
        if self.cargo_used + qty > self.max_cargo:
            return False, "err_cargo", {"max_cargo": self.max_cargo}
        cost = buy_price * qty
        if self.credits < cost:
            return False, "err_credits", {"need": cost}
        self.credits -= cost
        self.cargo[good_id] = self.cargo.get(good_id, 0) + qty
        self.market_stock[self.current_system_id][good_id] -= qty
        self.stats["trades"] += 1
        self._award_crew_xp(8)
        self.check_achievements()
        return True, "bought", {"qty": qty, "good": good_id, "cost": cost}

    def sell_commodity(self, good_id: str, qty: int = 1) -> Tuple[bool, str, Dict[str, object]]:
        owned = self.cargo.get(good_id, 0)
        if owned < qty or qty <= 0:
            return False, "err_owned", {}
        _, sell_price = self.market_prices[self.current_system_id][good_id]
        gain = sell_price * qty
        self.cargo[good_id] -= qty
        self.credits += gain
        self.market_stock[self.current_system_id][good_id] += qty
        self.stats["trades"] += 1
        self._award_crew_xp(10)
        self.check_achievements()
        return True, "sold", {"qty": qty, "good": good_id, "gain": gain}

    def best_trade_route(self) -> Optional[Dict[str, object]]:
        best = None
        cur_prices = self.market_prices[self.current_system_id]
        for sid, sys_obj in self.systems.items():
            if sid == self.current_system_id:
                continue
            dist = self.distance(self.current_system_id, sid)
            if dist > self.jump_range:
                continue
            dest_prices = self.market_prices[sid]
            for c in COMMODITIES:
                if self.market_stock[self.current_system_id][c.id] <= 0:
                    continue
                buy = cur_prices[c.id][0]
                sell = dest_prices[c.id][1]
                profit = sell - buy
                if profit > 15 and (best is None or profit > best["profit"]):
                    best = {
                        "good_id": c.id,
                        "buy": buy,
                        "sell": sell,
                        "profit": profit,
                        "dest_id": sid,
                        "dest_name": sys_obj.name,
                        "dist": dist,
                    }
        return best

    # --- Navigation, Random Jump Encounters, Fuel Scoop, Refuel & Repair ---
    def reachable_systems(self) -> List[Tuple[StarSystem, float, int]]:
        res = []
        for sid, s in self.systems.items():
            if sid == self.current_system_id:
                continue
            dist = self.distance(self.current_system_id, sid)
            res.append((s, dist, self.fuel_cost(dist)))
        res.sort(key=lambda item: item[1])
        return res

    def jump_to(
        self,
        dest_id: str,
        allow_pirates: bool = True,
        allow_encounters: bool = True,
    ) -> Tuple[bool, str, Dict[str, object]]:
        if dest_id not in self.systems or dest_id == self.current_system_id:
            return False, "err_range", {"dist": 0, "range": self.jump_range}
        dist = self.distance(self.current_system_id, dest_id)
        if dist > self.jump_range:
            return False, "err_range", {"dist": dist, "range": self.jump_range}
        fcost = self.fuel_cost(dist)
        if self.fuel < fcost:
            return False, "err_fuel", {"need": fcost, "have": self.fuel}

        self.fuel -= fcost
        self.stats["jumps"] += 1
        dest = self.systems[dest_id]

        # Pirate ambush check in lower-security sectors
        ambush_chance = max(0.0, (1.0 - dest.security) * 0.42)
        if allow_pirates and self.rng.random() < ambush_chance:
            self.combat = self._spawn_pirate(dest_id, bounty_mission_id=None)
            return True, "jump_pirate", {"system": dest.name}

        # Dynamic Deep-Space Random Encounter (22% chance)
        if allow_encounters and self.rng.random() < 0.22:
            self.encounter = self._roll_encounter(dest_id)
            return True, "jump_encounter", {"encounter": self.encounter}

        return self._arrive_at(dest_id)

    def _arrive_at(self, dest_id: str) -> Tuple[bool, str, Dict[str, object]]:
        self.current_system_id = dest_id
        self.shields = self.max_shields
        cycle_info = self.advance_cycle()
        self._generate_system_missions()
        self._award_crew_xp(12)
        return True, "jump_ok", {"system": self.current_system.name, "cycle": self.cycle, "cycle_info": cycle_info}

    def _roll_encounter(self, dest_id: str) -> RandomEncounter:
        choice = self.rng.choice(["distress", "smuggler", "derelict_pod"])
        if choice == "distress":
            return RandomEncounter(
                "distress",
                "SOS-Notsignal im Hyperraum!", "Hyperspace SOS Distress Signal!",
                "Ein beschädigter Händler bittet um Hilfe (kostet 5 Treibstoff). Es könnte aber auch ein Piratenköder sein!",
                "A crippled trader requests aid (costs 5 fuel). It might be genuine — or a pirate ambush!",
                "Helfen (5 Treibstoff einsetzen)", "Assist (spend 5 fuel)",
                "Ignorieren und weiterfliegen", "Ignore and continue",
                dest_id,
            )
        if choice == "smuggler":
            return RandomEncounter(
                "smuggler",
                "Geheimer Schmuggler-Kontakt", "Secret Smuggler Contact",
                "Ein unabhängiger Schmuggler bietet dir eine Kiste seltener Isotope für nur 400 Credits an!",
                "An independent smuggler offers you a crate of Rare Isotopes for only 400 Credits!",
                "Kaufen (400 Cr für 2 Isotope)", "Buy (400 Cr for 2 Isotopes)",
                "Ablehnen und weiterfliegen", "Decline and continue",
                dest_id,
            )
        return RandomEncounter(
            "derelict_pod",
            "Treibende Rettungskapsel geortet", "Drifting Escape Pod Detected",
            "Dein Audio-Radar erfasst eine treibende Datenkapsel in einem Asteroidenfeld.",
            "Your audio radar detects a drifting data pod inside a small asteroid belt.",
            "Kapsel bergen (kleines Hüllen-Risiko)", "Salvage pod (minor hull risk)",
            "Sicher umfliegen", "Bypass safely",
            dest_id,
        )

    def resolve_encounter(self, accept: bool) -> Tuple[bool, str, Dict[str, object]]:
        if not self.encounter:
            return False, "jump_ok", {"system": self.current_system.name, "cycle": self.cycle}
        enc = self.encounter
        self.encounter = None
        dest_id = enc.dest_id

        if not accept:
            _, _, arr = self._arrive_at(dest_id)
            return True, "enc_ignored", arr

        if enc.kind == "distress":
            if self.fuel >= 5:
                self.fuel -= 5
                if self.rng.random() < 0.72:
                    reward = self.rng.randint(550, 1200)
                    self.credits += reward
                    self.reputation["guild"] += 12
                    _, _, arr = self._arrive_at(dest_id)
                    arr["reward"] = reward
                    return True, "enc_distress_ok", arr
                # Ambush!
                self.combat = self._spawn_pirate(dest_id, bounty_mission_id=None)
                return True, "enc_distress_trap", {"enemy": self.combat.enemy_name}
            _, _, arr = self._arrive_at(dest_id)
            return True, "enc_ignored", arr

        if enc.kind == "smuggler":
            if self.credits >= 400 and self.cargo_used + 2 <= self.max_cargo:
                self.credits -= 400
                self.cargo["isotopes"] = self.cargo.get("isotopes", 0) + 2
                _, _, arr = self._arrive_at(dest_id)
                return True, "enc_smuggler_ok", arr
            _, _, arr = self._arrive_at(dest_id)
            return True, "enc_ignored", arr

        # derelict_pod
        if self.rng.random() < 0.75:
            reward = self.rng.randint(600, 1400)
            self.credits += reward
            _, _, arr = self._arrive_at(dest_id)
            arr["reward"] = reward
            return True, "enc_pod_ok", arr
        dmg = self.rng.randint(12, 24)
        self.hull = max(10, self.hull - dmg)
        _, _, arr = self._arrive_at(dest_id)
        arr["dmg"] = dmg
        return True, "enc_pod_dmg", arr

    def scoop_fuel(self) -> Tuple[bool, str, Dict[str, object]]:
        if not self.current_system.has_gas_giant:
            return False, "scoop_no_gas", {}
        gain = min(self.max_fuel - self.fuel, 16 + (self.upgrades["scoop"] - 1) * 10)
        self.fuel = min(self.max_fuel, self.fuel + max(0, gain))
        return True, "scoop_ok", {"system": self.current_system.name, "gained": gain, "fuel": self.fuel, "max_fuel": self.max_fuel}

    def refuel_cost(self) -> Tuple[int, int]:
        missing = self.max_fuel - self.fuel
        return missing, missing * 4

    def refuel(self) -> Tuple[bool, str, Dict[str, object]]:
        missing, cost = self.refuel_cost()
        if missing <= 0:
            return False, "refuel_full", {}
        if self.credits < cost:
            return False, "err_credits", {"need": cost}
        self.credits -= cost
        self.fuel = self.max_fuel
        return True, "refuel_ok", {"amount": missing, "cost": cost}

    def repair_cost(self) -> int:
        return (self.max_hull - self.hull) * 6

    def repair_hull(self) -> Tuple[bool, str, Dict[str, object]]:
        cost = self.repair_cost()
        if cost <= 0:
            return False, "repair_full", {}
        if self.credits < cost:
            return False, "err_credits", {"need": cost}
        self.credits -= cost
        self.hull = self.max_hull
        self.shields = self.max_shields
        return True, "repair_ok", {"cost": cost}

    def buy_missile(self) -> Tuple[bool, str, Dict[str, object]]:
        if self.missiles >= self.max_missiles:
            return False, "missile_full", {}
        cost = 180
        if self.credits < cost:
            return False, "err_credits", {"need": cost}
        self.credits -= cost
        self.missiles += 1
        return True, "missile_bought", {"count": self.missiles, "max": self.max_missiles, "cost": cost}

    # --- Shipyard & Upgrades ---
    def buy_ship(self, ship_id: str) -> Tuple[bool, str, Dict[str, object]]:
        target = next((s for s in SHIPS if s.id == ship_id), None)
        if not target or ship_id == self.ship_id:
            return False, "err_credits", {"need": 0}
        trade_in = int(self.ship.price * 0.5)
        net_cost = max(0, target.price - trade_in)
        if self.credits < net_cost:
            return False, "err_credits", {"need": net_cost}
        self.credits -= net_cost
        self.ship_id = target.id
        self.hull = self.max_hull
        self.shields = self.max_shields
        self.fuel = self.max_fuel
        self.missiles = min(self.max_missiles, max(self.missiles, 3))
        self.check_achievements()
        return True, "ship_bought", {"name": target.name}

    def upgrade_cost(self, key: str) -> int:
        lvl = self.upgrades.get(key, 1)
        return 750 * lvl * lvl

    def buy_upgrade(self, key: str) -> Tuple[bool, str, Dict[str, object]]:
        lvl = self.upgrades.get(key, 1)
        if lvl >= 5:
            return False, "err_credits", {"need": 0}
        cost = self.upgrade_cost(key)
        if self.credits < cost:
            return False, "err_credits", {"need": cost}
        self.credits -= cost
        self.upgrades[key] = lvl + 1
        self.shields = self.max_shields
        return True, "upgrade_bought", {"key": key, "lvl": lvl + 1}

    # --- Empire: Stations, Freighters & Defense Drones ---
    def station_income(self, st: OwnedStation) -> int:
        sdef = next(d for d in STATION_DEFS if d.id == st.station_id)
        fleet_mult = 1.0 + 0.15 * self._officer_level("fleet")
        return int(round(sdef.base_income * (1.0 + 0.40 * st.freighters) * fleet_mult))

    def total_empire_income(self) -> int:
        return sum(self.station_income(st) for st in self.stations)

    def total_crew_salary(self) -> int:
        return sum(o.salary for o in self.crew)

    def build_station(self, station_id: str) -> Tuple[bool, str, Dict[str, object]]:
        sdef = next((d for d in STATION_DEFS if d.id == station_id), None)
        if not sdef:
            return False, "err_credits", {"need": 0}
        if self.credits < sdef.cost:
            return False, "err_credits", {"need": sdef.cost}
        self.credits -= sdef.cost
        self.stations.append(OwnedStation(station_id=station_id, system_id=self.current_system_id))
        self.check_achievements()
        return True, "station_built", {"station_id": station_id, "system": self.current_system.name}

    def buy_freighter(self, station_idx: int) -> Tuple[bool, str, Dict[str, object]]:
        if station_idx < 0 or station_idx >= len(self.stations):
            return False, "err_credits", {"need": 0}
        st = self.stations[station_idx]
        sdef = next(d for d in STATION_DEFS if d.id == st.station_id)
        if self.credits < sdef.freighter_cost:
            return False, "err_credits", {"need": sdef.freighter_cost}
        self.credits -= sdef.freighter_cost
        st.freighters += 1
        return True, "freighter_bought", {"station_id": st.station_id, "income": self.station_income(st)}

    def buy_drone(self, station_idx: int) -> Tuple[bool, str, Dict[str, object]]:
        if station_idx < 0 or station_idx >= len(self.stations):
            return False, "err_credits", {"need": 0}
        st = self.stations[station_idx]
        sdef = next(d for d in STATION_DEFS if d.id == st.station_id)
        if self.credits < sdef.drone_cost:
            return False, "err_credits", {"need": sdef.drone_cost}
        self.credits -= sdef.drone_cost
        st.drones += 1
        return True, "drone_bought", {"station_id": st.station_id}

    def _update_galnet_and_rivals(self) -> None:
        for rv in self.rivals:
            rv.net_worth = int(round(rv.net_worth * rv.growth_rate + self.rng.randint(150, 650)))
            if self.cycle % 12 == 0:
                rv.stations += 1

        # Highlight an active event system in GalNet News
        event_sys = [s for s in self.systems.values() if s.event != "none"]
        if event_sys:
            pick = self.rng.choice(event_sys)
            self.galnet_news_de = f"GalNet Zyklus {self.cycle}: Markt-Alarm in {pick.name} ({pick.event})! Rivalen-Spitzenreiter: {max(self.rivals, key=lambda r: r.net_worth).name}."
            self.galnet_news_en = f"GalNet Cycle {self.cycle}: Market alert at {pick.name} ({pick.event})! Leading rival: {max(self.rivals, key=lambda r: r.net_worth).name}."

    def advance_cycle(self) -> Dict[str, object]:
        self.cycle += 1
        income = self.total_empire_income()
        salary = min(self.credits + income, self.total_crew_salary())
        self.credits += income - salary

        # Engineer auto-repair
        eng_lvl = self._officer_level("engineer")
        if eng_lvl > 0 and self.hull < self.max_hull:
            self.hull = min(self.max_hull, self.hull + eng_lvl * 10)

        raid_status = "none"
        raid_station = ""
        raid_loss = 0
        if self.stations and self.rng.random() < 0.20:
            target_st = self.rng.choice(self.stations)
            sys_obj = self.systems[target_st.system_id]
            if self.rng.random() > sys_obj.security:
                raid_station = target_st.station_id
                if target_st.drones > 0:
                    raid_status = "blocked"
                else:
                    raid_loss = min(self.credits, int(self.station_income(target_st) * 0.5))
                    self.credits -= raid_loss
                    raid_status = "loss"

        self._refresh_markets()
        self._update_galnet_and_rivals()
        self.check_achievements()
        return {
            "cycle": self.cycle,
            "income": income,
            "salary": salary,
            "raid_status": raid_status,
            "raid_station": raid_station,
            "raid_loss": raid_loss,
        }

    # --- Missions ---
    def _generate_system_missions(self) -> None:
        active = [m for m in self.missions if m.active]
        nearby = [s for s, d, _ in self.reachable_systems() if d <= max(self.jump_range, 16.0)]
        if not nearby:
            nearby = [s for s in self.systems.values() if s.id != self.current_system_id][:3]

        offers: List[Mission] = []
        for idx, dest in enumerate(nearby[:3]):
            dist = self.distance(self.current_system_id, dest.id)
            kind = ("cargo", "passenger", "bounty")[idx % 3]
            reward = int(round(480 + dist * 48 + (1.0 - dest.security) * 450))
            if kind == "cargo":
                t_de, t_en = f"Eilfracht nach {dest.name}", f"Urgent Cargo Run to {dest.name}"
            elif kind == "passenger":
                t_de, t_en = f"VIP-Passagiertransport nach {dest.name}", f"VIP Passenger Charter to {dest.name}"
            else:
                t_de, t_en = f"Piraten-Kopfgeld im Sektor {self.current_system.name}", f"Pirate Bounty in {self.current_system.name} Sector"
                dest = self.current_system
                reward = int(round(700 + (1.0 - self.current_system.security) * 750))

            offers.append(
                Mission(
                    id=f"m_{self.cycle}_{idx}_{dest.id}",
                    kind=kind,
                    title_de=t_de,
                    title_en=t_en,
                    origin_id=self.current_system_id,
                    dest_id=dest.id,
                    faction=self.current_system.faction,
                    reward=reward,
                    rep_reward=14,
                    active=False,
                )
            )
        # Add an Elite Boss Contract in Frontier / Military sectors!
        if self.current_system.economy in ("frontier", "military"):
            offers.append(
                Mission(
                    id=f"boss_{self.cycle}_{self.current_system_id}",
                    kind="boss",
                    title_de=f"ELITE-KOPFGELD: Dreadnought 'Iron Maw' bei {self.current_system.name}",
                    title_en=f"ELITE BOUNTY: Dreadnought 'Iron Maw' near {self.current_system.name}",
                    origin_id=self.current_system_id,
                    dest_id=self.current_system_id,
                    faction=self.current_system.faction,
                    reward=2800,
                    rep_reward=35,
                    active=False,
                )
            )
        self.missions = active + offers

    def interact_mission(self, idx: int) -> Tuple[bool, str, Dict[str, object]]:
        if idx < 0 or idx >= len(self.missions):
            return False, "mission_limit", {}
        m = self.missions[idx]
        if not m.active:
            if sum(1 for item in self.missions if item.active) >= 3:
                return False, "mission_limit", {}
            m.active = True
            if m.kind in ("bounty", "boss"):
                self.combat = self._spawn_pirate(self.current_system_id, bounty_mission_id=m.id, force_boss=(m.kind == "boss"))
                return True, "mission_bounty_launch", {"mission": m}
            return True, "mission_accepted", {"mission": m}
        if m.active and m.dest_id == self.current_system_id and m.kind not in ("bounty", "boss"):
            self.credits += m.reward
            self.reputation[m.faction] = self.reputation.get(m.faction, 0) + m.rep_reward
            self.stats["missions_done"] += 1
            self.missions.remove(m)
            self._award_crew_xp(30)
            self.check_achievements()
            return True, "mission_completed", {"mission": m}
        if m.active and m.kind in ("bounty", "boss"):
            self.combat = self._spawn_pirate(self.current_system_id, bounty_mission_id=m.id, force_boss=(m.kind == "boss"))
            return True, "mission_bounty_launch", {"mission": m}
        return False, "mission_accepted", {"mission": m}

    # --- Real-Time Stereo Space Combat (Classes, Bosses, Missiles, Power Modes) ---
    def _spawn_pirate(self, target_system_id: str, bounty_mission_id: Optional[str], force_boss: bool = False) -> CombatState:
        if force_boss:
            hp = 160 + (self.cycle // 8) * 15
            return CombatState(
                enemy_name="Dreadnought Iron Maw",
                enemy_class="boss",
                enemy_hull=hp,
                enemy_max_hull=hp,
                enemy_angle=self.rng.choice([-0.8, 0.8]),
                enemy_vel=0.34,
                enemy_attack_timer=2.5,
                enemy_dmg_min=18,
                enemy_dmg_max=30,
                reward=1800,
                bounty_mission_id=bounty_mission_id,
                target_system_id=target_system_id,
            )
        cls = self.rng.choice(["drone", "raider", "gunship"])
        if cls == "drone":
            hp, vel, dmin, dmax, rew = 38, 0.52, 7, 14, 320
            name = "Shadow Drone"
        elif cls == "gunship":
            hp, vel, dmin, dmax, rew = 95, 0.24, 15, 26, 780
            name = "Obsidian Gunship"
        else:
            hp, vel, dmin, dmax, rew = 62, 0.36, 10, 20, 520
            name = self.rng.choice(["Crimson Raider", "Void Fang", "Nebula Corsair"])
        hp += (self.cycle // 12) * 8
        return CombatState(
            enemy_name=name,
            enemy_class=cls,
            enemy_hull=hp,
            enemy_max_hull=hp,
            enemy_angle=self.rng.choice([-0.75, 0.75]),
            enemy_vel=self.rng.choice([-vel, vel]),
            enemy_attack_timer=2.6,
            enemy_dmg_min=dmin,
            enemy_dmg_max=dmax,
            reward=rew,
            bounty_mission_id=bounty_mission_id,
            target_system_id=target_system_id,
        )

    def combat_set_power(self, mode: str) -> str:
        if self.combat and mode in POWER_MODES:
            self.combat.power_mode = mode
        return mode

    def combat_steer(self, delta: float) -> Tuple[bool, float]:
        if not self.combat:
            return False, 0.0
        mult = 1.35 if self.combat.power_mode == "engines" else 1.0
        self.combat.enemy_angle = max(-1.0, min(1.0, self.combat.enemy_angle - delta * mult))
        cone = 0.24 + self._officer_level("gunner") * 0.03
        locked = abs(self.combat.enemy_angle) <= cone
        return locked, self.combat.enemy_angle

    def _resolve_enemy_defeat(self) -> Tuple[str, Dict[str, object]]:
        assert self.combat is not None
        reward = self.combat.reward
        bounty_id = self.combat.bounty_mission_id
        is_boss = self.combat.enemy_class == "boss"
        is_story = self.combat.story_boss
        dest_id = self.combat.target_system_id

        self.credits += reward
        self.stats["pirates_defeated"] += 1
        if is_boss:
            self.stats["bosses_defeated"] += 1
        self.combat = None
        self.current_system_id = dest_id
        self.shields = self.max_shields
        self._award_crew_xp(50 if is_boss else 25)

        if bounty_id:
            m = next((x for x in self.missions if x.id == bounty_id), None)
            if m:
                self.credits += m.reward
                self.reputation[m.faction] = self.reputation.get(m.faction, 0) + m.rep_reward
                reward += m.reward
                self.stats["missions_done"] += 1
                self.missions.remove(m)

        if is_story and self.story_step < len(STORY_CHAPTERS):
            self.story_step += 1

        self._generate_system_missions()
        self.check_achievements()
        return "combat_win", {"reward": reward, "boss": is_boss}

    def combat_fire(self) -> Tuple[str, Dict[str, object]]:
        if not self.combat:
            return "none", {}
        cone = 0.28 + self._officer_level("gunner") * 0.03
        if abs(self.combat.enemy_angle) <= cone:
            dmg = self.laser_damage
            self.combat.enemy_hull = max(0, self.combat.enemy_hull - dmg)
            if self.combat.enemy_hull <= 0:
                return self._resolve_enemy_defeat()
            return "combat_hit", {"ehp": self.combat.enemy_hull, "dmg": dmg}
        return "combat_miss", {"angle": self.combat.enemy_angle}

    def combat_fire_missile(self) -> Tuple[str, Dict[str, object]]:
        if not self.combat:
            return "none", {}
        if self.missiles <= 0:
            return "combat_no_missiles", {}
        if abs(self.combat.enemy_angle) > 0.55:
            return "combat_miss", {"angle": self.combat.enemy_angle}
        self.missiles -= 1
        dmg = 55 + self.upgrades["lasers"] * 12
        self.combat.enemy_hull = max(0, self.combat.enemy_hull - dmg)
        if self.combat.enemy_hull <= 0:
            return self._resolve_enemy_defeat()
        return "combat_missile_hit", {"ehp": self.combat.enemy_hull, "dmg": dmg, "left": self.missiles}

    def combat_shield_boost(self) -> Tuple[bool, str, Dict[str, object]]:
        if not self.combat or self.fuel < 4:
            return False, "combat_no_energy", {}
        self.fuel -= 4
        bonus = 38 + self._officer_level("engineer") * 12
        self.shields = min(self.max_shields, self.shields + bonus)
        return True, "combat_shield_boost", {"shields": self.shields}

    def combat_escape(self) -> Tuple[bool, str, Dict[str, object]]:
        if not self.combat or self.fuel < 5:
            return False, "combat_escape_fail", {}
        self.fuel -= 5
        dest_id = self.combat.target_system_id
        self.combat = None
        self.current_system_id = dest_id
        self._generate_system_missions()
        return True, "combat_escape", {"system": self.current_system.name}

    def combat_tick(self, dt: float) -> Optional[Tuple[str, Dict[str, object]]]:
        if not self.combat or dt <= 0:
            return None
        c = self.combat
        c.enemy_angle += c.enemy_vel * dt
        if c.enemy_angle >= 0.95:
            c.enemy_angle = 0.95
            c.enemy_vel = -abs(c.enemy_vel)
        elif c.enemy_angle <= -0.95:
            c.enemy_angle = -0.95
            c.enemy_vel = abs(c.enemy_vel)

        c.enemy_attack_timer -= dt
        if c.enemy_attack_timer <= 0:
            c.enemy_attack_timer = 2.8
            raw = self.rng.randint(c.enemy_dmg_min, c.enemy_dmg_max)
            if c.power_mode == "shields":
                raw = max(4, int(round(raw * 0.65)))
            if self.shields >= raw:
                self.shields -= raw
            else:
                rem = raw - self.shields
                self.shields = 0
                self.hull = max(0, self.hull - rem)
            if self.hull <= 0:
                penalty = min(self.credits, 500)
                self.credits -= penalty
                self.combat = None
                self.current_system_id = "sol"
                self.hull = self.max_hull
                self.shields = self.max_shields
                self.fuel = self.max_fuel
                return "combat_destroyed", {"penalty": penalty}
            return "combat_enemy_hit", {"shields": self.shields, "hull": self.hull}
        return None

    # --- Persistence (backward compatible with v1.0.0 saves!) ---
    def has_save(self) -> bool:
        return os.path.exists(self.save_path)

    def save(self) -> None:
        payload = {
            "cycle": self.cycle,
            "credits": self.credits,
            "current_system_id": self.current_system_id,
            "ship_id": self.ship_id,
            "upgrades": self.upgrades,
            "hull": self.hull,
            "shields": self.shields,
            "fuel": self.fuel,
            "missiles": self.missiles,
            "cargo": self.cargo,
            "reputation": self.reputation,
            "stations": [asdict(s) for s in self.stations],
            "crew": [asdict(o) for o in self.crew],
            "missions": [asdict(m) for m in self.missions],
            "story_step": self.story_step,
            "achievements": self.achievements,
            "rivals": [asdict(r) for r in self.rivals],
            "scanned_systems": [sid for sid, s in self.systems.items() if s.scanned],
            "stats": self.stats,
        }
        os.makedirs(os.path.dirname(os.path.abspath(self.save_path)), exist_ok=True)
        with open(self.save_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def load(self) -> bool:
        if not self.has_save():
            return False
        try:
            with open(self.save_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.cycle = int(data.get("cycle", 1))
            self.credits = int(data.get("credits", 1800))
            self.current_system_id = str(data.get("current_system_id", "sol"))
            self.ship_id = str(data.get("ship_id", "scout"))
            self.upgrades = {k: int(data.get("upgrades", {}).get(k, 1)) for k in UPGRADE_KEYS}
            self.crew = [Officer(**o) for o in data.get("crew", [])]
            self.hull = int(data.get("hull", self.max_hull))
            self.shields = int(data.get("shields", self.max_shields))
            self.fuel = int(data.get("fuel", self.max_fuel))
            self.missiles = int(data.get("missiles", 2))
            self.cargo = {c.id: int(data.get("cargo", {}).get(c.id, 0)) for c in COMMODITIES}
            self.reputation = dict(data.get("reputation", self.reputation))
            self.stations = [OwnedStation(**s) for s in data.get("stations", [])]
            self.missions = [Mission(**m) for m in data.get("missions", [])]
            self.story_step = int(data.get("story_step", 0))
            self.achievements = list(data.get("achievements", []))
            if data.get("rivals"):
                self.rivals = [RivalCorp(**r) for r in data["rivals"]]
            scanned = set(data.get("scanned_systems", []))
            for sid, s in self.systems.items():
                s.scanned = sid in scanned
            self.stats.update(data.get("stats", {}))
            self.combat = None
            self.deep_scan = None
            self.encounter = None
            self._refresh_markets()
            return True
        except Exception:
            return False
