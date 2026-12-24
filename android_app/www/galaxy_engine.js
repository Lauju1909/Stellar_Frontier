/* Pure JS Galaxy Simulation Engine for Stellar Frontier (100% parity with Desktop) */
(function (root) {
  const COMMODITIES = [
    { id: "water", base: 40, cheap: ["agri", "frontier"], dear: ["mining", "industrial"] },
    { id: "food", base: 65, cheap: ["agri"], dear: ["mining", "hightech", "military"] },
    { id: "ore", base: 110, cheap: ["mining", "frontier"], dear: ["industrial", "hightech"] },
    { id: "fuel", base: 95, cheap: ["mining", "industrial"], dear: ["frontier", "agri"] },
    { id: "chips", base: 240, cheap: ["hightech"], dear: ["industrial", "military", "frontier"] },
    { id: "meds", base: 210, cheap: ["hightech", "agri"], dear: ["frontier", "military", "mining"] },
    { id: "machinery", base: 290, cheap: ["industrial"], dear: ["mining", "agri", "frontier"] },
    { id: "luxury", base: 420, cheap: ["hightech", "agri"], dear: ["military", "industrial"] },
    { id: "weapons", base: 520, cheap: ["military", "industrial"], dear: ["frontier"] },
    { id: "isotopes", base: 680, cheap: ["frontier", "mining"], dear: ["hightech", "military"] },
  ];

  const SHIPS = [
    { id: "scout", name: "Sparrow Scout", price: 0, cargo: 12, hull: 80, shields: 50, fuel: 40, range: 14, laser: 14 },
    { id: "trader", name: "Aurora Trader", price: 4500, cargo: 32, hull: 120, shields: 80, fuel: 65, range: 18, laser: 18 },
    { id: "interceptor", name: "Valkyrie Interceptor", price: 8500, cargo: 18, hull: 150, shields: 130, fuel: 60, range: 20, laser: 32 },
    { id: "hauler", name: "Atlas Heavy Hauler", price: 16000, cargo: 70, hull: 210, shields: 140, fuel: 95, range: 22, laser: 24 },
    { id: "corvette", name: "Sovereign Corvette", price: 32000, cargo: 45, hull: 320, shields: 240, fuel: 110, range: 28, laser: 52 },
    { id: "carrier", name: "Titan Command Carrier", price: 75000, cargo: 130, hull: 520, shields: 400, fuel: 160, range: 36, laser: 75 },
  ];

  const STATIONS = [
    { id: "solar", cost: 3200, baseIncome: 380, fCost: 900, dCost: 650 },
    { id: "mine", cost: 5500, baseIncome: 680, fCost: 1200, dCost: 800 },
    { id: "fab", cost: 9500, baseIncome: 1250, fCost: 1800, dCost: 1100 },
    { id: "med", cost: 13000, baseIncome: 1750, fCost: 2200, dCost: 1300 },
    { id: "hub", cost: 24000, baseIncome: 3400, fCost: 3500, dCost: 1800 },
  ];

  const UPGRADE_KEYS = ["drive", "shields", "lasers", "cargo", "scoop", "radar"];

  const OFFICERS = [
    { id: "nav_kira", name: "Kira Vance", role: "Navigator (+Range, -Fuel)", cost: 1200, salary: 65, kind: "navigator" },
    { id: "gun_marcus", name: "Marcus Cole", role: "Gunner (+Laser, +Lock)", cost: 1500, salary: 80, kind: "gunner" },
    { id: "trd_lena", name: "Elena Rostova", role: "Quartermaster (+Trade)", cost: 1400, salary: 75, kind: "trader" },
    { id: "eng_tomas", name: "Tomas Lindqvist", role: "Engineer (Auto-Repair)", cost: 1600, salary: 85, kind: "engineer" },
    { id: "flt_zara", name: "Admiral Zara", role: "Fleet Ops (+Station Income)", cost: 2600, salary: 120, kind: "fleet" },
  ];

  const STORY_CHAPTERS = [
    { target: "lave", kind: "visit_scan", reward: 1200, titleDe: "Kapitel 1: Signal von Lave", titleEn: "Chapter 1: Signal at Lave", briefDe: "Fliege nach Lave Crossroads und scanne die Tiefenraum-Anomalie!", briefEn: "Jump to Lave Crossroads and scan the deep-space anomaly!" },
    { target: "vega", kind: "deliver_chips", reward: 2400, titleDe: "Kapitel 2: Mikrochips für Vega Hub", titleEn: "Chapter 2: Microchips for Vega Hub", briefDe: "Liefere 3 Mikrochips auf Vega Hub ab!", briefEn: "Deliver 3 Microchips to Vega Hub!" },
    { target: "freeport", kind: "defeat_boss", reward: 4000, titleDe: "Kapitel 3: Korsaren-Königin Vex", titleEn: "Chapter 3: Corsair Queen Vex", briefDe: "Fliege nach Freeport Omega und besiege Flaggschiff Vex!", briefEn: "Travel to Freeport Omega and defeat flagship Vex!" },
    { target: "helios", kind: "build_station", reward: 3500, titleDe: "Kapitel 4: Eigener Brückenkopf", titleEn: "Chapter 4: Forward Base", briefDe: "Baue mindestens 1 eigene Raumstation!", briefEn: "Build at least 1 space station!" },
    { target: "nebula", kind: "visit_scan", reward: 6000, titleDe: "Kapitel 5: Relikt im Nebel", titleEn: "Chapter 5: Relic in the Nebula", briefDe: "Fliege nach Nebula Outpost und scanne die Anomalie!", briefEn: "Jump to Nebula Outpost and scan the anomaly!" },
    { target: "void", kind: "final_boss", reward: 15000, titleDe: "Kapitel 6: Void Leviathan", titleEn: "Chapter 6: Void Leviathan", briefDe: "Besiege den Void Leviathan in Void's Edge!", briefEn: "Defeat the Void Leviathan at Void's Edge!" },
  ];

  const SYSTEMS_SEED = [
    { id: "sol", name: "Sol Prime", x: 0, y: 0, faction: "fed", sec: 0.95, econ: "hightech", gas: true },
    { id: "alpha", name: "Alpha Centauri", x: 6, y: 4, faction: "fed", sec: 0.9, econ: "agri", gas: false },
    { id: "vega", name: "Vega Hub", x: 11, y: -5, faction: "fed", sec: 0.85, econ: "industrial", gas: true },
    { id: "sirius", name: "Sirius Orbital", x: 4, y: -9, faction: "fed", sec: 0.88, econ: "mining", gas: false },
    { id: "lave", name: "Lave Crossroads", x: -8, y: 3, faction: "guild", sec: 0.72, econ: "agri", gas: false },
    { id: "freeport", name: "Freeport Omega", x: -14, y: -4, faction: "guild", sec: 0.65, econ: "industrial", gas: true },
    { id: "helios", name: "Helios Refinery", x: -10, y: 11, faction: "guild", sec: 0.7, econ: "mining", gas: true },
    { id: "meridian", name: "Meridian Exchange", x: -3, y: 14, faction: "guild", sec: 0.78, econ: "hightech", gas: false },
    { id: "achenar", name: "Achenar Citadel", x: 18, y: 9, faction: "emp", sec: 0.92, econ: "military", gas: true },
    { id: "imperia", name: "Imperia Nova", x: 24, y: 3, faction: "emp", sec: 0.88, econ: "hightech", gas: false },
    { id: "valhalla", name: "Valhalla Dock", x: 20, y: -10, faction: "emp", sec: 0.8, econ: "industrial", gas: true },
    { id: "bastion", name: "Bastion IV", x: 14, y: -16, faction: "emp", sec: 0.85, econ: "military", gas: false },
    { id: "kepler", name: "Kepler Drift", x: -20, y: 12, faction: "rim", sec: 0.35, econ: "frontier", gas: true },
    { id: "obsidian", name: "Obsidian Belt", x: -24, y: -12, faction: "rim", sec: 0.25, econ: "mining", gas: false },
    { id: "nebula", name: "Nebula Outpost", x: 2, y: 24, faction: "rim", sec: 0.3, econ: "frontier", gas: true },
    { id: "void", name: "Void's Edge", x: -12, y: -24, faction: "rim", sec: 0.15, econ: "frontier", gas: true },
  ];

  class GalaxyEngine {
    constructor(rng = Math.random) {
      this.rng = rng;
      this.newGame();
    }

    newGame() {
      this.cycle = 1;
      this.credits = 1800;
      this.systemId = "sol";
      this.shipId = "scout";
      this.upgrades = { drive: 1, shields: 1, lasers: 1, cargo: 1, scoop: 1, radar: 1 };
      this.crew = [];
      this.missiles = 2;
      this.storyStep = 0;
      this.rivals = [
        { name: "Helios Logistics", worth: 12000, rate: 1.04 },
        { name: "Vanguard Mining", worth: 22000, rate: 1.045 },
        { name: "Obsidian Syndicate", worth: 45000, rate: 1.05 },
      ];
      this.hull = this.maxHull;
      this.shields = this.maxShields;
      this.fuel = this.maxFuel;
      this.cargo = {};
      COMMODITIES.forEach((c) => (this.cargo[c.id] = 0));
      this.reputation = { fed: 10, emp: 0, guild: 10, rim: 0 };
      this.stations = [];
      this.missions = [];
      this.combat = null;
      this.systems = {};
      SYSTEMS_SEED.forEach((s) => (this.systems[s.id] = Object.assign({ event: "none", scanned: false }, s)));
      this.prices = {};
      this.stock = {};
      this._refreshMarkets();
      this._generateMissions();
    }

    get ship() { return SHIPS.find((s) => s.id === this.shipId) || SHIPS[0]; }
    get currentSystem() { return this.systems[this.systemId]; }
    get maxHull() { return this.ship.hull; }
    get maxShields() { return this.ship.shields + (this.upgrades.shields - 1) * 35; }
    get maxFuel() { return this.ship.fuel + (this.upgrades.drive - 1) * 15; }
    get maxCargo() { return this.ship.cargo + (this.upgrades.cargo - 1) * 8; }
    get jumpRange() { return this.ship.range + (this.upgrades.drive - 1) * 5 + (this.crew.some((o) => o.kind === "navigator") ? 4 : 0); }
    get laserPower() { return Math.round((this.ship.laser + (this.upgrades.lasers - 1) * 10) * (this.crew.some((o) => o.kind === "gunner") ? 1.25 : 1)); }
    get maxMissiles() { return 4 + Math.floor(this.ship.hull / 40); }
    get netWorth() { return this.credits + this.ship.price + this.stations.reduce((s, st) => s + (STATIONS.find((d) => d.id === st.stationId)?.cost || 0), 0); }

    hireOfficer(id) {
      if (this.crew.length >= 3) return { ok: false, key: "crewFull" };
      const proto = OFFICERS.find((o) => o.id === id);
      if (!proto || this.crew.some((o) => o.id === id)) return { ok: false, key: "crewFull" };
      if (this.credits < proto.cost) return { ok: false, key: "errCredits", data: { need: proto.cost } };
      this.credits -= proto.cost;
      this.crew.push(Object.assign({}, proto));
      return { ok: true, key: "crewHired", data: { name: proto.name } };
    }

    dismissOfficer(idx) {
      const removed = this.crew.splice(idx, 1)[0];
      return { ok: true, key: "crewDismissed", data: { name: removed ? removed.name : "" } };
    }

    buyMissile() {
      if (this.missiles >= this.maxMissiles) return { ok: false, key: "missileFull" };
      if (this.credits < 180) return { ok: false, key: "errCredits", data: { need: 180 } };
      this.credits -= 180;
      this.missiles += 1;
      return { ok: true, key: "missileBought", data: { count: this.missiles, max: this.maxMissiles } };
    }

    runDeepScan() {
      if (this.currentSystem.scanned) return { ok: false, key: "scanDone" };
      this.currentSystem.scanned = true;
      const credits = 500 + Math.floor(this.rng() * 1100);
      this.credits += credits;
      return { ok: true, key: "scanFound", data: { credits } };
    }

    currentStory() { return STORY_CHAPTERS[this.storyStep] || null; }

    advanceStory() {
      const ch = this.currentStory();
      if (!ch) return { ok: false, key: "storyDone" };
      if (ch.kind === "visit_scan" && this.systemId === ch.target && this.currentSystem.scanned) {
        this.credits += ch.reward; this.storyStep++; return { ok: true, key: "storyProgress", data: { reward: ch.reward } };
      }
      if (ch.kind === "deliver_chips" && this.systemId === ch.target && (this.cargo.chips || 0) >= 3) {
        this.cargo.chips -= 3; this.credits += ch.reward; this.storyStep++; return { ok: true, key: "storyProgress", data: { reward: ch.reward } };
      }
      if (ch.kind === "build_station" && this.stations.length >= 1) {
        this.credits += ch.reward; this.storyStep++; return { ok: true, key: "storyProgress", data: { reward: ch.reward } };
      }
      if ((ch.kind === "defeat_boss" || ch.kind === "final_boss") && this.systemId === ch.target) {
        this.combat = {
          enemyName: ch.kind === "defeat_boss" ? "Corsair Queen Vex" : "Void Leviathan",
          enemyHull: ch.kind === "defeat_boss" ? 130 : 220,
          enemyMaxHull: ch.kind === "defeat_boss" ? 130 : 220,
          angle: 0.7, vel: -0.35, attackTimer: 2.5, reward: ch.reward, bountyId: null, storyBoss: true, targetSysId: this.systemId,
        };
        return { ok: true, key: "jumpPirate", data: { system: this.currentSystem.name, enemy: this.combat.enemyName } };
      }
      return { ok: false, key: "storyNotReady", data: { target: this.systems[ch.target].name } };
    }

    combatFireMissile() {
      if (!this.combat) return { key: "none" };
      if (this.missiles <= 0) return { key: "noMissiles", data: {} };
      this.missiles -= 1;
      const dmg = 55 + this.upgrades.lasers * 12;
      this.combat.enemyHull = Math.max(0, this.combat.enemyHull - dmg);
      if (this.combat.enemyHull <= 0) {
        const reward = this.combat.reward;
        const isStory = this.combat.storyBoss;
        this.credits += reward;
        this.systemId = this.combat.targetSysId;
        this.combat = null;
        this.shields = this.maxShields;
        if (isStory && this.storyStep < STORY_CHAPTERS.length) this.storyStep++;
        this._generateMissions();
        return { key: "combatWin", data: { reward } };
      }
      return { key: "missileHit", data: { ehp: this.combat.enemyHull } };
    }
    get cargoUsed() { return Object.values(this.cargo).reduce((a, b) => a + b, 0); }

    distance(aId, bId) {
      const a = this.systems[aId];
      const b = this.systems[bId];
      return Math.round(Math.hypot(a.x - b.x, a.y - b.y) * 10) / 10;
    }

    fuelCost(dist) {
      const eff = Math.max(0.55, 1 - (this.upgrades.drive - 1) * 0.1);
      return Math.max(3, Math.ceil(dist * 1.1 * eff));
    }

    _refreshMarkets() {
      const evs = ["none", "none", "none", "boom", "famine", "blockade", "tech", "ore"];
      for (const sys of Object.values(this.systems)) {
        if (this.cycle > 1 && this.rng() < 0.25) sys.event = evs[Math.floor(this.rng() * evs.length)];
        this.prices[sys.id] = {};
        this.stock[sys.id] = {};
        for (const c of COMMODITIES) {
          let m = 1.0;
          if (c.cheap.includes(sys.econ)) m *= 0.72;
          if (c.dear.includes(sys.econ)) m *= 1.38;
          if (sys.event === "boom") m *= 1.25;
          if (sys.event === "famine" && ["food", "water", "meds"].includes(c.id)) m *= 1.65;
          if (sys.event === "blockade" && ["weapons", "fuel"].includes(c.id)) m *= 1.55;
          if (sys.event === "tech" && ["chips", "isotopes"].includes(c.id)) m *= 0.7;
          if (sys.event === "ore" && c.id === "ore") m *= 0.65;
          const jitter = 0.92 + this.rng() * 0.16;
          const buy = Math.max(12, Math.round(c.base * m * jitter));
          const sell = Math.max(10, Math.round(buy * 0.9));
          this.prices[sys.id][c.id] = { buy, sell };
          const baseStock = c.cheap.includes(sys.econ) ? 35 : 14;
          this.stock[sys.id][c.id] = Math.max(4, Math.floor(baseStock * (0.7 + this.rng() * 0.7)));
        }
      }
    }

    buyCommodity(goodId, qty = 1) {
      const st = this.stock[this.systemId][goodId];
      if (st < qty) return { ok: false, key: "errStock" };
      if (this.cargoUsed + qty > this.maxCargo) return { ok: false, key: "errCargo" };
      const cost = this.prices[this.systemId][goodId].buy * qty;
      if (this.credits < cost) return { ok: false, key: "errCredits", data: { need: cost } };
      this.credits -= cost;
      this.cargo[goodId] = (this.cargo[goodId] || 0) + qty;
      this.stock[this.systemId][goodId] -= qty;
      return { ok: true, key: "bought", data: { qty, goodId, cost } };
    }

    sellCommodity(goodId, qty = 1) {
      if ((this.cargo[goodId] || 0) < qty) return { ok: false, key: "errOwned" };
      const gain = this.prices[this.systemId][goodId].sell * qty;
      this.cargo[goodId] -= qty;
      this.credits += gain;
      this.stock[this.systemId][goodId] += qty;
      return { ok: true, key: "sold", data: { qty, goodId, gain } };
    }

    bestTradeRoute() {
      let best = null;
      const curP = this.prices[this.systemId];
      for (const sys of Object.values(this.systems)) {
        if (sys.id === this.systemId) continue;
        const dist = this.distance(this.systemId, sys.id);
        if (dist > this.jumpRange) continue;
        const dstP = this.prices[sys.id];
        for (const c of COMMODITIES) {
          if (this.stock[this.systemId][c.id] <= 0) continue;
          const profit = dstP[c.id].sell - curP[c.id].buy;
          if (profit > 15 && (!best || profit > best.profit)) {
            best = { goodId: c.id, buy: curP[c.id].buy, sell: dstP[c.id].sell, profit, dest: sys.name, dist };
          }
        }
      }
      return best;
    }

    reachableSystems() {
      return Object.values(this.systems)
        .filter((s) => s.id !== this.systemId)
        .map((s) => {
          const dist = this.distance(this.systemId, s.id);
          return { sys: s, dist, fuel: this.fuelCost(dist) };
        })
        .sort((a, b) => a.dist - b.dist);
    }

    jumpTo(destId, allowPirates = true) {
      const dist = this.distance(this.systemId, destId);
      if (dist > this.jumpRange) return { ok: false, key: "errRange", data: { dist, range: this.jumpRange } };
      const fcost = this.fuelCost(dist);
      if (this.fuel < fcost) return { ok: false, key: "errFuel", data: { need: fcost, have: this.fuel } };
      this.fuel -= fcost;
      const dest = this.systems[destId];
      const ambush = Math.max(0, (1 - dest.sec) * 0.45);
      if (allowPirates && this.rng() < ambush) {
        this.combat = this._spawnPirate(destId, null);
        return { ok: true, key: "jumpPirate", data: { system: dest.name, enemy: this.combat.enemyName } };
      }
      this.systemId = destId;
      this.shields = this.maxShields;
      const cyc = this.advanceCycle();
      this._generateMissions();
      return { ok: true, key: "jumpOk", data: { system: dest.name, cycle: this.cycle, income: cyc.income } };
    }

    scoopFuel() {
      if (!this.currentSystem.gas) return { ok: false, key: "scoopNone" };
      const gained = Math.min(this.maxFuel - this.fuel, 14 + (this.upgrades.scoop - 1) * 10);
      this.fuel = Math.min(this.maxFuel, this.fuel + Math.max(0, gained));
      return { ok: true, key: "scoopOk", data: { gained, fuel: this.fuel, max: this.maxFuel } };
    }

    refuel() {
      const missing = this.maxFuel - this.fuel;
      if (missing <= 0) return { ok: false, key: "refuelFull" };
      const cost = missing * 4;
      if (this.credits < cost) return { ok: false, key: "errCredits", data: { need: cost } };
      this.credits -= cost;
      this.fuel = this.maxFuel;
      return { ok: true, key: "refuelOk", data: { amount: missing, cost } };
    }

    repair() {
      const cost = (this.maxHull - this.hull) * 6;
      if (cost <= 0) return { ok: false, key: "repairFull" };
      if (this.credits < cost) return { ok: false, key: "errCredits", data: { need: cost } };
      this.credits -= cost;
      this.hull = this.maxHull;
      this.shields = this.maxShields;
      return { ok: true, key: "repairOk", data: { cost } };
    }

    buyShip(shipId) {
      const target = SHIPS.find((s) => s.id === shipId);
      if (!target || shipId === this.shipId) return { ok: false, key: "errCredits", data: { need: 0 } };
      const net = Math.max(0, target.price - Math.floor(this.ship.price * 0.5));
      if (this.credits < net) return { ok: false, key: "errCredits", data: { need: net } };
      this.credits -= net;
      this.shipId = shipId;
      this.hull = this.maxHull;
      this.shields = this.maxShields;
      this.fuel = this.maxFuel;
      return { ok: true, key: "shipBought", data: { name: target.name } };
    }

    upgradeCost(key) {
      const lvl = this.upgrades[key] || 1;
      return 750 * lvl * lvl;
    }

    buyUpgrade(key) {
      const lvl = this.upgrades[key] || 1;
      if (lvl >= 5) return { ok: false, key: "errCredits", data: { need: 0 } };
      const cost = this.upgradeCost(key);
      if (this.credits < cost) return { ok: false, key: "errCredits", data: { need: cost } };
      this.credits -= cost;
      this.upgrades[key] = lvl + 1;
      this.shields = this.maxShields;
      return { ok: true, key: "upgradeBought", data: { key, lvl: lvl + 1 } };
    }

    stationIncome(st) {
      const def = STATIONS.find((d) => d.id === st.stationId);
      return Math.round(def.baseIncome * (1 + 0.4 * st.freighters));
    }

    totalEmpireIncome() {
      return this.stations.reduce((sum, st) => sum + this.stationIncome(st), 0);
    }

    buildStation(stationId) {
      const def = STATIONS.find((d) => d.id === stationId);
      if (!def) return { ok: false, key: "errCredits", data: { need: 0 } };
      if (this.credits < def.cost) return { ok: false, key: "errCredits", data: { need: def.cost } };
      this.credits -= def.cost;
      this.stations.push({ stationId, systemId: this.systemId, freighters: 0, drones: 0 });
      return { ok: true, key: "stationBuilt", data: { stationId, system: this.currentSystem.name } };
    }

    buyFreighter(idx) {
      const st = this.stations[idx];
      if (!st) return { ok: false, key: "errCredits", data: { need: 0 } };
      const def = STATIONS.find((d) => d.id === st.stationId);
      if (this.credits < def.fCost) return { ok: false, key: "errCredits", data: { need: def.fCost } };
      this.credits -= def.fCost;
      st.freighters += 1;
      return { ok: true, key: "freighterBought", data: { income: this.stationIncome(st) } };
    }

    buyDrone(idx) {
      const st = this.stations[idx];
      if (!st) return { ok: false, key: "errCredits", data: { need: 0 } };
      const def = STATIONS.find((d) => d.id === st.stationId);
      if (this.credits < def.dCost) return { ok: false, key: "errCredits", data: { need: def.dCost } };
      this.credits -= def.dCost;
      st.drones += 1;
      return { ok: true, key: "droneBought", data: {} };
    }

    advanceCycle() {
      this.cycle += 1;
      const fleetMult = this.crew.some((o) => o.kind === "fleet") ? 1.25 : 1.0;
      const income = Math.round(this.totalEmpireIncome() * fleetMult);
      const salary = Math.min(this.credits + income, this.crew.reduce((s, o) => s + o.salary, 0));
      this.credits += income - salary;
      if (this.crew.some((o) => o.kind === "engineer")) this.hull = Math.min(this.maxHull, this.hull + 12);
      this.rivals.forEach((r) => (r.worth = Math.round(r.worth * r.rate + 250)));
      this._refreshMarkets();
      return { cycle: this.cycle, income };
    }

    _generateMissions() {
      const active = this.missions.filter((m) => m.active);
      const nearby = this.reachableSystems().slice(0, 3);
      const offers = nearby.map((item, idx) => {
        const kind = ["cargo", "passenger", "bounty"][idx % 3];
        const dest = kind === "bounty" ? this.currentSystem : item.sys;
        const reward = Math.round(450 + item.dist * 45 + (1 - dest.sec) * 450);
        return {
          id: `m_${this.cycle}_${idx}_${dest.id}`,
          kind,
          titleDe: kind === "cargo" ? `Eilfracht nach ${dest.name}` : kind === "passenger" ? `VIP-Transport nach ${dest.name}` : `Piraten-Kopfgeld in ${dest.name}`,
          titleEn: kind === "cargo" ? `Urgent Cargo to ${dest.name}` : kind === "passenger" ? `VIP Charter to ${dest.name}` : `Pirate Bounty in ${dest.name}`,
          destId: dest.id,
          faction: this.currentSystem.faction,
          reward,
          rep: 12,
          active: false,
        };
      });
      this.missions = active.concat(offers);
    }

    interactMission(idx) {
      const m = this.missions[idx];
      if (!m) return { ok: false, key: "missionLimit" };
      if (!m.active) {
        if (this.missions.filter((x) => x.active).length >= 3) return { ok: false, key: "missionLimit" };
        m.active = true;
        if (m.kind === "bounty") {
          this.combat = this._spawnPirate(this.systemId, m.id);
          return { ok: true, key: "jumpPirate", data: { system: this.currentSystem.name, enemy: this.combat.enemyName } };
        }
        return { ok: true, key: "missionAccepted", data: { mission: m } };
      }
      if (m.destId === this.systemId && m.kind !== "bounty") {
        this.credits += m.reward;
        this.reputation[m.faction] = (this.reputation[m.faction] || 0) + m.rep;
        this.missions.splice(idx, 1);
        return { ok: true, key: "missionCompleted", data: { reward: m.reward, rep: m.rep } };
      }
      return { ok: false, key: "missionAccepted", data: { mission: m } };
    }

    _spawnPirate(targetSysId, bountyId) {
      const names = ["Crimson Raider", "Void Fang", "Nebula Corsair", "Iron Jackal"];
      const hp = 50 + Math.floor(this.rng() * 35);
      return {
        enemyName: names[Math.floor(this.rng() * names.length)],
        enemyHull: hp,
        enemyMaxHull: hp,
        angle: this.rng() < 0.5 ? -0.75 : 0.75,
        vel: this.rng() < 0.5 ? -0.35 : 0.35,
        attackTimer: 2.6,
        reward: 420 + Math.floor(this.rng() * 300),
        bountyId,
        targetSysId,
      };
    }

    combatSteer(delta) {
      if (!this.combat) return { locked: false, angle: 0 };
      this.combat.angle = Math.max(-1, Math.min(1, this.combat.angle - delta));
      return { locked: Math.abs(this.combat.angle) <= 0.24, angle: this.combat.angle };
    }

    combatFire() {
      if (!this.combat) return { key: "none" };
      if (Math.abs(this.combat.angle) <= 0.28) {
        this.combat.enemyHull = Math.max(0, this.combat.enemyHull - this.laserPower);
        if (this.combat.enemyHull <= 0) {
          let reward = this.combat.reward;
          const bId = this.combat.bountyId;
          const dst = this.combat.targetSysId;
          this.credits += reward;
          this.combat = null;
          this.systemId = dst;
          this.shields = this.maxShields;
          if (bId) {
            const mi = this.missions.findIndex((m) => m.id === bId);
            if (mi >= 0) {
              reward += this.missions[mi].reward;
              this.credits += this.missions[mi].reward;
              this.missions.splice(mi, 1);
            }
          }
          this._generateMissions();
          return { key: "combatWin", data: { reward } };
        }
        return { key: "combatHit", data: { ehp: this.combat.enemyHull } };
      }
      return { key: "combatMiss", data: {} };
    }

    combatShieldBoost() {
      if (!this.combat || this.fuel < 4) return { ok: false, key: "combatNoEnergy" };
      this.fuel -= 4;
      this.shields = Math.min(this.maxShields, this.shields + 35);
      return { ok: true, key: "combatShield", data: { shields: this.shields } };
    }

    combatEscape() {
      if (!this.combat || this.fuel < 5) return { ok: false, key: "combatEscapeFail" };
      this.fuel -= 5;
      this.systemId = this.combat.targetSysId;
      this.combat = null;
      this._generateMissions();
      return { ok: true, key: "combatEscape", data: { system: this.currentSystem.name } };
    }

    combatTick(dt) {
      if (!this.combat || dt <= 0) return null;
      const c = this.combat;
      c.angle += c.vel * dt;
      if (c.angle >= 0.95) { c.angle = 0.95; c.vel = -Math.abs(c.vel); }
      else if (c.angle <= -0.95) { c.angle = -0.95; c.vel = Math.abs(c.vel); }
      c.attackTimer -= dt;
      if (c.attackTimer <= 0) {
        c.attackTimer = 2.8;
        const dmg = 10 + Math.floor(this.rng() * 12);
        if (this.shields >= dmg) this.shields -= dmg;
        else { const r = dmg - this.shields; this.shields = 0; this.hull = Math.max(0, this.hull - r); }
        if (this.hull <= 0) {
          const penalty = Math.min(this.credits, 500);
          this.credits -= penalty;
          this.combat = null;
          this.systemId = "sol";
          this.hull = this.maxHull;
          this.shields = this.maxShields;
          this.fuel = this.maxFuel;
          return { key: "combatDestroyed", data: { penalty } };
        }
        return { key: "combatEnemyHit", data: { shields: this.shields, hull: this.hull } };
      }
      return null;
    }

    toJSON() {
      return {
        cycle: this.cycle, credits: this.credits, systemId: this.systemId, shipId: this.shipId,
        upgrades: this.upgrades, hull: this.hull, shields: this.shields, fuel: this.fuel, missiles: this.missiles,
        cargo: this.cargo, reputation: this.reputation, stations: this.stations, missions: this.missions,
        crew: this.crew, storyStep: this.storyStep, rivals: this.rivals,
        scanned: Object.values(this.systems).filter((s) => s.scanned).map((s) => s.id),
      };
    }

    loadJSON(data) {
      if (!data) return false;
      this.cycle = data.cycle || 1;
      this.credits = data.credits ?? 1800;
      this.systemId = data.systemId || "sol";
      this.shipId = data.shipId || "scout";
      this.upgrades = Object.assign({ drive: 1, shields: 1, lasers: 1, cargo: 1, scoop: 1, radar: 1 }, data.upgrades || {});
      this.crew = Array.isArray(data.crew) ? data.crew : [];
      this.missiles = data.missiles ?? 2;
      this.storyStep = data.storyStep ?? 0;
      if (Array.isArray(data.rivals)) this.rivals = data.rivals;
      this.hull = data.hull ?? this.maxHull;
      this.shields = data.shields ?? this.maxShields;
      this.fuel = data.fuel ?? this.maxFuel;
      this.cargo = Object.assign(this.cargo, data.cargo || {});
      this.reputation = Object.assign(this.reputation, data.reputation || {});
      this.stations = Array.isArray(data.stations) ? data.stations : [];
      this.missions = Array.isArray(data.missions) ? data.missions : [];
      const sc = new Set(data.scanned || []);
      Object.values(this.systems).forEach((s) => (s.scanned = sc.has(s.id)));
      this.combat = null;
      this._refreshMarkets();
      return true;
    }
  }

  const api = { COMMODITIES, SHIPS, STATIONS, UPGRADE_KEYS, OFFICERS, STORY_CHAPTERS, GalaxyEngine };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.SF_ENGINE = api;
})(typeof window !== "undefined" ? window : globalThis);
