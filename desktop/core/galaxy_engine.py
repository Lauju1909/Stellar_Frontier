"""Core Galactic Simulation, Economy, Empire & Stereo Combat Engine for Stellar Frontier."""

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
class Mission:
    id: str
    kind: str  # cargo, bounty, passenger, recon
    title_de: str
    title_en: str
    origin_id: str
    dest_id: str
    faction: str
    reward: int
    rep_reward: int
    active: bool = False


@dataclass
class CombatState:
    enemy_name: str
    enemy_hull: int
    enemy_max_hull: int
    enemy_angle: float  # -1.0 (far left) .. +1.0 (far right)
    enemy_vel: float
    enemy_attack_timer: float
    reward: int
    bounty_mission_id: Optional[str] = None
    target_system_id: str = "sol"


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
    ShipDef("scout", "Sparrow Scout", 0, 12, 80, 50, 40, 14.0, 14),
    ShipDef("trader", "Aurora Trader", 4500, 32, 120, 80, 65, 18.0, 18),
    ShipDef("interceptor", "Valkyrie Interceptor", 8500, 18, 150, 130, 60, 20.0, 32),
    ShipDef("hauler", "Atlas Heavy Hauler", 16000, 70, 210, 140, 95, 22.0, 24),
    ShipDef("corvette", "Sovereign Corvette", 32000, 45, 320, 240, 110, 28.0, 52),
    ShipDef("carrier", "Titan Command Carrier", 75000, 130, 520, 400, 160, 36.0, 75),
]

STATION_DEFS: List[StationDef] = [
    StationDef("solar", 3200, 380, 900, 650),
    StationDef("mine", 5500, 680, 1200, 800),
    StationDef("fab", 9500, 1250, 1800, 1100),
    StationDef("med", 13000, 1750, 2200, 1300),
    StationDef("hub", 24000, 3400, 3500, 1800),
]

UPGRADE_KEYS = ("drive", "shields", "lasers", "cargo", "scoop", "radar")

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
    """Full deterministic game engine for Stellar Frontier."""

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
        self.credits: int = 1500
        self.current_system_id: str = "sol"
        self.ship_id: str = "scout"
        self.upgrades: Dict[str, int] = {k: 1 for k in UPGRADE_KEYS}
        self.hull: int = self.max_hull
        self.shields: int = self.max_shields
        self.fuel: int = self.max_fuel
        self.cargo: Dict[str, int] = {c.id: 0 for c in COMMODITIES}
        self.reputation: Dict[str, int] = {"fed": 10, "emp": 0, "guild": 10, "rim": 0}
        self.stations: List[OwnedStation] = []
        self.missions: List[Mission] = []
        self.combat: Optional[CombatState] = None
        self.stats = {"trades": 0, "jumps": 0, "pirates_defeated": 0, "missions_done": 0}

        self.systems: Dict[str, StarSystem] = {
            s.id: StarSystem(
                s.id, s.name, s.x, s.y, s.faction, s.security, s.economy, s.has_gas_giant, "none"
            )
            for s in GALAXY_SEED_SYSTEMS
        }
        self.market_stock: Dict[str, Dict[str, int]] = {}
        self.market_prices: Dict[str, Dict[str, Tuple[int, int]]] = {}
        self._refresh_markets()
        self._generate_system_missions()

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
    def jump_range(self) -> float:
        return self.ship.jump_range + (self.upgrades["drive"] - 1) * 5.0

    @property
    def laser_damage(self) -> int:
        return self.ship.laser_power + (self.upgrades["lasers"] - 1) * 10

    @property
    def cargo_used(self) -> int:
        return sum(self.cargo.values())

    def distance(self, sys_a: str, sys_b: str) -> float:
        a = self.systems[sys_a]
        b = self.systems[sys_b]
        return round(math.hypot(a.x - b.x, a.y - b.y), 1)

    def fuel_cost(self, dist: float) -> int:
        efficiency = max(0.55, 1.0 - (self.upgrades["drive"] - 1) * 0.1)
        return max(3, int(math.ceil(dist * 1.1 * efficiency)))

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

    # --- Economy & Markets ---
    def _refresh_markets(self) -> None:
        events = ["none", "none", "none", "boom", "famine", "blockade", "tech", "ore"]
        for sid, sys_obj in self.systems.items():
            if self.cycle > 1 and self.rng.random() < 0.25:
                sys_obj.event = self.rng.choice(events)
            prices: Dict[str, Tuple[int, int]] = {}
            stock: Dict[str, int] = {}
            for c in COMMODITIES:
                mult = 1.0
                if sys_obj.economy in c.cheap_in:
                    mult *= 0.72
                if sys_obj.economy in c.dear_in:
                    mult *= 1.38
                # Event modifiers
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
                buy = max(12, int(round(c.base_price * mult * jitter)))
                sell = max(10, int(round(buy * 0.90)))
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

    # --- Navigation, Fuel Scoop, Refuel & Repair ---
    def reachable_systems(self) -> List[Tuple[StarSystem, float, int]]:
        res = []
        for sid, s in self.systems.items():
            if sid == self.current_system_id:
                continue
            dist = self.distance(self.current_system_id, sid)
            res.append((s, dist, self.fuel_cost(dist)))
        res.sort(key=lambda item: item[1])
        return res

    def jump_to(self, dest_id: str, allow_pirates: bool = True) -> Tuple[bool, str, Dict[str, object]]:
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
        ambush_chance = max(0.0, (1.0 - dest.security) * 0.45)
        if allow_pirates and self.rng.random() < ambush_chance:
            self.combat = self._spawn_pirate(dest_id, bounty_mission_id=None)
            return True, "jump_pirate", {"system": dest.name}

        self.current_system_id = dest_id
        self.shields = self.max_shields
        cycle_info = self.advance_cycle()
        self._generate_system_missions()
        return True, "jump_ok", {"system": dest.name, "cycle": self.cycle, "cycle_info": cycle_info}

    def scoop_fuel(self) -> Tuple[bool, str, Dict[str, object]]:
        if not self.current_system.has_gas_giant:
            return False, "scoop_no_gas", {}
        gain = min(self.max_fuel - self.fuel, 14 + (self.upgrades["scoop"] - 1) * 10)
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
        return int(round(sdef.base_income * (1.0 + 0.40 * st.freighters)))

    def total_empire_income(self) -> int:
        return sum(self.station_income(st) for st in self.stations)

    def build_station(self, station_id: str) -> Tuple[bool, str, Dict[str, object]]:
        sdef = next((d for d in STATION_DEFS if d.id == station_id), None)
        if not sdef:
            return False, "err_credits", {"need": 0}
        if self.credits < sdef.cost:
            return False, "err_credits", {"need": sdef.cost}
        self.credits -= sdef.cost
        self.stations.append(OwnedStation(station_id=station_id, system_id=self.current_system_id))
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

    def advance_cycle(self) -> Dict[str, object]:
        self.cycle += 1
        income = self.total_empire_income()
        self.credits += income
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
        return {
            "cycle": self.cycle,
            "income": income,
            "raid_status": raid_status,
            "raid_station": raid_station,
            "raid_loss": raid_loss,
        }

    # --- Missions ---
    def _generate_system_missions(self) -> None:
        # Keep active missions, replace inactive board offers for current system
        active = [m for m in self.missions if m.active]
        nearby = [s for s, d, _ in self.reachable_systems() if d <= max(self.jump_range, 16.0)]
        if not nearby:
            nearby = [s for s in self.systems.values() if s.id != self.current_system_id][:3]

        offers: List[Mission] = []
        for idx, dest in enumerate(nearby[:3]):
            dist = self.distance(self.current_system_id, dest.id)
            kind = ("cargo", "passenger", "bounty")[idx % 3]
            reward = int(round(450 + dist * 45 + (1.0 - dest.security) * 400))
            if kind == "cargo":
                t_de = f"Eilfracht nach {dest.name}"
                t_en = f"Urgent Cargo Run to {dest.name}"
            elif kind == "passenger":
                t_de = f"VIP-Passagiertransport nach {dest.name}"
                t_en = f"VIP Passenger Charter to {dest.name}"
            else:
                t_de = f"Piraten-Kopfgeld im Sektor {self.current_system.name}"
                t_en = f"Pirate Bounty in {self.current_system.name} Sector"
                dest = self.current_system
                reward = int(round(650 + (1.0 - self.current_system.security) * 700))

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
                    rep_reward=12,
                    active=False,
                )
            )
        self.missions = active + offers

    def interact_mission(self, idx: int) -> Tuple[bool, str, Dict[str, object]]:
        if idx < 0 or idx >= len(self.missions):
            return False, "mission_limit", {}
        m = self.missions[idx]
        if not m.active:
            active_count = sum(1 for item in self.missions if item.active)
            if active_count >= 3:
                return False, "mission_limit", {}
            m.active = True
            if m.kind == "bounty":
                self.combat = self._spawn_pirate(self.current_system_id, bounty_mission_id=m.id)
                return True, "mission_bounty_launch", {"mission": m}
            return True, "mission_accepted", {"mission": m}
        # Turn in active delivery/passenger mission if at destination
        if m.active and m.dest_id == self.current_system_id and m.kind != "bounty":
            self.credits += m.reward
            self.reputation[m.faction] = self.reputation.get(m.faction, 0) + m.rep_reward
            self.stats["missions_done"] += 1
            self.missions.remove(m)
            return True, "mission_completed", {"mission": m}
        if m.active and m.kind == "bounty":
            self.combat = self._spawn_pirate(self.current_system_id, bounty_mission_id=m.id)
            return True, "mission_bounty_launch", {"mission": m}
        return False, "mission_accepted", {"mission": m}

    # --- Real-Time Stereo Space Combat ---
    def _spawn_pirate(self, target_system_id: str, bounty_mission_id: Optional[str]) -> CombatState:
        hp = self.rng.randint(45, 85) + (self.cycle // 10) * 10
        names = ["Crimson Raider", "Void Fang", "Nebula Corsair", "Iron Jackal"]
        return CombatState(
            enemy_name=self.rng.choice(names),
            enemy_hull=hp,
            enemy_max_hull=hp,
            enemy_angle=self.rng.choice([-0.75, 0.75]),
            enemy_vel=self.rng.choice([-0.35, 0.35]),
            enemy_attack_timer=2.6,
            reward=self.rng.randint(380, 720),
            bounty_mission_id=bounty_mission_id,
            target_system_id=target_system_id,
        )

    def combat_steer(self, delta: float) -> Tuple[bool, float]:
        if not self.combat:
            return False, 0.0
        self.combat.enemy_angle = max(-1.0, min(1.0, self.combat.enemy_angle - delta))
        locked = abs(self.combat.enemy_angle) <= 0.24
        return locked, self.combat.enemy_angle

    def combat_fire(self) -> Tuple[str, Dict[str, object]]:
        if not self.combat:
            return "none", {}
        if abs(self.combat.enemy_angle) <= 0.28:
            dmg = self.laser_damage
            self.combat.enemy_hull = max(0, self.combat.enemy_hull - dmg)
            if self.combat.enemy_hull <= 0:
                reward = self.combat.reward
                bounty_id = self.combat.bounty_mission_id
                dest_id = self.combat.target_system_id
                self.credits += reward
                self.stats["pirates_defeated"] += 1
                self.combat = None
                self.current_system_id = dest_id
                self.shields = self.max_shields
                if bounty_id:
                    m = next((x for x in self.missions if x.id == bounty_id), None)
                    if m:
                        self.credits += m.reward
                        self.reputation[m.faction] = self.reputation.get(m.faction, 0) + m.rep_reward
                        reward += m.reward
                        self.stats["missions_done"] += 1
                        self.missions.remove(m)
                self._generate_system_missions()
                return "combat_win", {"reward": reward}
            return "combat_hit", {"ehp": self.combat.enemy_hull}
        return "combat_miss", {"angle": self.combat.enemy_angle}

    def combat_shield_boost(self) -> Tuple[bool, str, Dict[str, object]]:
        if not self.combat:
            return False, "combat_no_energy", {}
        if self.fuel < 4:
            return False, "combat_no_energy", {}
        self.fuel -= 4
        self.shields = min(self.max_shields, self.shields + 35)
        return True, "combat_shield_boost", {"shields": self.shields}

    def combat_escape(self) -> Tuple[bool, str, Dict[str, object]]:
        if not self.combat:
            return False, "combat_escape_fail", {}
        if self.fuel < 5:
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
            dmg = self.rng.randint(10, 22)
            if self.shields >= dmg:
                self.shields -= dmg
            else:
                rem = dmg - self.shields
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

    # --- Persistence ---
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
            "cargo": self.cargo,
            "reputation": self.reputation,
            "stations": [asdict(s) for s in self.stations],
            "missions": [asdict(m) for m in self.missions],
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
            self.credits = int(data.get("credits", 1500))
            self.current_system_id = str(data.get("current_system_id", "sol"))
            self.ship_id = str(data.get("ship_id", "scout"))
            self.upgrades = {k: int(data.get("upgrades", {}).get(k, 1)) for k in UPGRADE_KEYS}
            self.hull = int(data.get("hull", self.max_hull))
            self.shields = int(data.get("shields", self.max_shields))
            self.fuel = int(data.get("fuel", self.max_fuel))
            self.cargo = {c.id: int(data.get("cargo", {}).get(c.id, 0)) for c in COMMODITIES}
            self.reputation = dict(data.get("reputation", self.reputation))
            self.stations = [OwnedStation(**s) for s in data.get("stations", [])]
            self.missions = [Mission(**m) for m in data.get("missions", [])]
            self.stats = dict(data.get("stats", self.stats))
            self.combat = None
            self._refresh_markets()
            return True
        except Exception:
            return False
