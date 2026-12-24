const assert = require("assert");
const { TRANSLATIONS, t } = require("./www/i18n.js");
const { GalaxyEngine } = require("./www/galaxy_engine.js");

// 1. i18n parity
assert.deepStrictEqual(Object.keys(TRANSLATIONS.de).sort(), Object.keys(TRANSLATIONS.en).sort());
assert(t("tabEmpire", "de") === "Imperium");
assert(t("tabEmpire", "en") === "Empire");

// 2. Trade & Route
const g = new GalaxyEngine(() => 0.4);
assert(g.buyCommodity("water", 2).ok);
assert.strictEqual(g.cargo.water, 2);
assert(g.sellCommodity("water", 2).ok);
assert.strictEqual(g.cargo.water, 0);
assert(g.bestTradeRoute() !== null);

// 3. Jump & Scoop
assert(g.jumpTo("alpha", false).ok);
assert.strictEqual(g.systemId, "alpha");
assert.strictEqual(g.scoopFuel().ok, false);
assert(g.jumpTo("sol", false).ok);
assert(g.scoopFuel().ok);

// 4. Empire: Station + Freighter + Drone + Cycle
g.credits = 20000;
assert(g.buildStation("solar").ok);
const base = g.totalEmpireIncome();
assert(g.buyFreighter(0).ok);
assert(g.totalEmpireIncome() > base);
assert(g.buyDrone(0).ok);
const crBefore = g.credits;
const cyc = g.advanceCycle();
assert.strictEqual(g.credits, crBefore + cyc.income);

// 5. Stereo Combat
g.combat = g._spawnPirate("sol", null);
g.combat.angle = 0.5;
const steer = g.combatSteer(0.5);
assert(steer.locked);
g.combat.enemyHull = 10;
const fire = g.combatFire();
assert.strictEqual(fire.key, "combatWin");
assert.strictEqual(g.combat, null);

// 6. Save/Load JSON
const dump = g.toJSON();
const g2 = new GalaxyEngine(() => 0.4);
assert(g2.loadJSON(dump));
assert.strictEqual(g2.credits, g.credits);
assert.strictEqual(g2.stations.length, 1);

console.log("ALL STELLAR FRONTIER ANDROID TESTS PASSED!");

// Updater check
const upd = require('./www/updater.js');
assert(upd.isNewer('1.0.1', '1.0.0') === true);
assert(upd.isNewer('1.0.0', '1.0.0') === false);
assert(upd.extractApkAsset({ assets: [{ name: 'test.apk', browser_download_url: 'https://ex/a.apk' }] }) === 'https://ex/a.apk');

// v1.1 Story, Deep Scan, Crew, Missiles
const g3 = new GalaxyEngine(() => 0.4);
g3.credits = 15000;
assert(g3.hireOfficer("nav_kira").ok);
assert(g3.buyMissile().ok);
assert(g3.jumpTo("lave", false).ok);
assert(g3.runDeepScan().ok);
assert(g3.advanceStory().ok);
assert.strictEqual(g3.storyStep, 1);
console.log("STELLAR FRONTIER v1.1.0 ANDROID EXPANSION TESTS PASSED!");

// Auto system language detection check
const { detectSystemLang, resolveLang } = require('./www/i18n.js');
assert.strictEqual(detectSystemLang('de-DE'), 'de');
assert.strictEqual(detectSystemLang('de-AT'), 'de');
assert.strictEqual(detectSystemLang('en-US'), 'en');
assert.strictEqual(detectSystemLang('fr-FR'), 'en');
assert.strictEqual(resolveLang('auto', 'en-GB'), 'en');
assert.strictEqual(resolveLang('auto', 'de-CH'), 'de');
assert.strictEqual(resolveLang('de', 'en-US'), 'de');
