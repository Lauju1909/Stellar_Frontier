/* Stellar Frontier - Android TalkBack-Optimized Controller */
(function () {
  const { t, resolveLang } = window.SF_I18N;
  const { COMMODITIES, SHIPS, STATIONS, UPGRADE_KEYS, OFFICERS, GalaxyEngine } = window.SF_ENGINE;
  const SAVE_KEY = "stellar_frontier_save_v1";

  let langPref = "auto";
  let lang = resolveLang("auto");
  let activeTab = "cockpit";
  let audioCtx = null;
  let radarTimer = null;
  const engine = new GalaxyEngine();

  try {
    const saved = localStorage.getItem(SAVE_KEY);
    if (saved) {
      const obj = JSON.parse(saved);
      if (obj.langPref) langPref = obj.langPref;
      else if (obj.lang) langPref = obj.lang;
      lang = resolveLang(langPref);
      if (obj.game) engine.loadJSON(obj.game);
    }
  } catch (_) {}

  function saveState() {
    try {
      localStorage.setItem(SAVE_KEY, JSON.stringify({ langPref, lang, game: engine.toJSON() }));
    } catch (_) {}
  }

  function tone(freq, durMs = 100, type = "sine", pan = 0, vol = 0.25, freqEnd = null) {
    try {
      if (!audioCtx) {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (AC) audioCtx = new AC();
      }
      if (!audioCtx) return;
      if (audioCtx.state === "suspended") audioCtx.resume().catch(() => {});
      const osc = audioCtx.createOscillator();
      const g = audioCtx.createGain();
      const now = audioCtx.currentTime;
      const d = durMs / 1000;
      osc.type = type;
      osc.frequency.setValueAtTime(freq, now);
      if (freqEnd) osc.frequency.exponentialRampToValueAtTime(freqEnd, now + d);
      g.gain.setValueAtTime(0.001, now);
      g.gain.exponentialRampToValueAtTime(vol, now + 0.01);
      g.gain.exponentialRampToValueAtTime(0.001, now + d);
      osc.connect(g);
      if (typeof audioCtx.createStereoPanner === "function") {
        const p = audioCtx.createStereoPanner();
        p.pan.setValueAtTime(Math.max(-1, Math.min(1, pan)), now);
        g.connect(p);
        p.connect(audioCtx.destination);
      } else {
        g.connect(audioCtx.destination);
      }
      osc.start(now);
      osc.stop(now + d + 0.02);
    } catch (_) {}
  }

  function vibe(pat) {
    if (navigator.vibrate) try { navigator.vibrate(pat); } catch (_) {}
  }

  function say(text) {
    const el = document.getElementById("sr-announcer");
    if (el) {
      el.textContent = "";
      setTimeout(() => (el.textContent = text), 30);
    }
    const strip = document.getElementById("status-strip");
    if (strip) strip.textContent = text;
  }

  function updateHeaderAndTabs() {
    document.documentElement.lang = lang;
    document.getElementById("hdr-title").textContent = t("appTitle", lang);
    document.getElementById("hdr-sub").textContent = t("subtitle", lang);
    document.getElementById("btn-lang").textContent = lang === "de" ? "🇩🇪" : "🇬🇧";
    document.getElementById("btn-lang").setAttribute("aria-label", t("btnLang", lang));
    document.getElementById("btn-stereo").setAttribute("aria-label", t("btnStereo", lang));
    document.getElementById("btn-status").setAttribute("aria-label", t("btnStatus", lang));
    document.getElementById("btn-update").setAttribute("aria-label", t("btnUpdate", lang));

    const map = { cockpit: "tabCockpit", story: "tabStory", market: "tabMarket", nav: "tabNav", missions: "tabMissions", shipyard: "tabShipyard", crew: "tabCrew", empire: "tabEmpire" };
    for (const [k, tk] of Object.entries(map)) {
      const btn = document.getElementById("tab-" + k);
      btn.textContent = t(tk, lang);
      const isAct = activeTab === k;
      btn.classList.toggle("active", isAct);
      btn.setAttribute("aria-selected", String(isAct));
    }

    document.getElementById("btn-steer-l").textContent = t("btnSteerL", lang);
    document.getElementById("btn-fire").textContent = t("btnFire", lang);
    document.getElementById("btn-missile").textContent = t("btnMissile", lang, { count: engine.missiles });
    document.getElementById("btn-steer-r").textContent = t("btnSteerR", lang);
    document.getElementById("btn-shield").textContent = t("btnShield", lang);
    document.getElementById("btn-warp").textContent = t("btnWarp", lang);

    const status = t("statusLine", lang, {
      system: engine.currentSystem.name, cycle: engine.cycle, credits: engine.credits,
      fuel: engine.fuel, maxFuel: engine.maxFuel, cargo: engine.cargoUsed, maxCargo: engine.maxCargo,
      stations: engine.stations.length,
    });
    document.getElementById("status-strip").textContent = status;
  }

  function stopCombatLoop() {
    if (radarTimer) { clearInterval(radarTimer); radarTimer = null; }
  }

  function startCombatUI() {
    document.getElementById("panel-main").hidden = true;
    document.getElementById("panel-combat").hidden = false;
    stopCombatLoop();
    radarTimer = setInterval(() => {
      if (!engine.combat) {
        stopCombatLoop();
        render();
        return;
      }
      const ev = engine.combatTick(0.55);
      if (ev) {
        if (ev.key === "combatEnemyHit") {
          tone(180, 220, "sawtooth", 0, 0.3, 75);
          vibe([40, 30, 40]);
          say(t(ev.key, lang, ev.data));
        } else if (ev.key === "combatDestroyed") {
          tone(150, 420, "sawtooth", 0, 0.35, 45);
          say(t(ev.key, lang, ev.data));
          stopCombatLoop();
          render();
          return;
        }
      }
      if (engine.combat) {
        const ang = engine.combat.angle;
        const locked = Math.abs(ang) <= 0.24;
        tone(locked ? 1320 : 880, 90, "sine", ang, 0.24, locked ? 1760 : 820);
        drawRadar();
      }
    }, 550);
    drawRadar();
  }

  function drawRadar() {
    const c = engine.combat;
    if (!c) return;
    document.getElementById("combat-info").textContent =
      `${c.enemyName} (${c.enemyHull}/${c.enemyMaxHull}) | Shields ${engine.shields} | Hull ${engine.hull}`;
    const canvas = document.getElementById("radar-canvas");
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.fillStyle = "#0c1428";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    const cx = canvas.width / 2;
    ctx.strokeStyle = "#4ade80";
    ctx.beginPath(); ctx.moveTo(cx, 10); ctx.lineTo(cx, canvas.height - 10); ctx.stroke();
    const ex = cx + c.angle * (cx - 40);
    ctx.fillStyle = Math.abs(c.angle) <= 0.24 ? "#facc15" : "#ef4444";
    ctx.beginPath(); ctx.arc(ex, canvas.height / 2, 14, 0, Math.PI * 2); ctx.fill();
  }

  function makeCard(title, meta, buttons) {
    const card = document.createElement("div");
    card.className = "card";
    const tEl = document.createElement("div");
    tEl.className = "card-title";
    tEl.textContent = title;
    card.appendChild(tEl);
    if (meta) {
      const mEl = document.createElement("div");
      mEl.className = "card-meta";
      mEl.textContent = meta;
      card.appendChild(mEl);
    }
    if (buttons && buttons.length) {
      const row = document.createElement("div");
      row.className = "btn-row";
      buttons.forEach((b) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "act-btn " + (b.cls || "");
        btn.tabIndex = 0;
        btn.textContent = b.label;
        btn.setAttribute("aria-label", b.aria || b.label);
        btn.addEventListener("click", b.onClick);
        row.appendChild(btn);
      });
      card.appendChild(row);
    }
    return card;
  }

  function render() {
    updateHeaderAndTabs();
    if (engine.combat) { startCombatUI(); return; }
    stopCombatLoop();
    document.getElementById("panel-combat").hidden = true;
    const main = document.getElementById("panel-main");
    main.hidden = false;
    main.innerHTML = "";

    const sys = engine.currentSystem;
    if (activeTab === "cockpit") {
      const refCost = (engine.maxFuel - engine.fuel) * 4;
      const repCost = (engine.maxHull - engine.hull) * 6;
      const btns = [
        { label: t("btnBuyMissile", lang, { count: engine.missiles, max: engine.maxMissiles }), onClick: () => { const r = engine.buyMissile(); tone(r.ok ? 720 : 180, 110); say(t(r.key, lang, r.data)); saveState(); render(); } },
        { label: t("btnRefuel", lang, { cost: refCost }), cls: "primary", onClick: () => { const r = engine.refuel(); tone(r.ok ? 660 : 180, 120); say(t(r.key, lang, r.data)); saveState(); render(); } },
        { label: t("btnRepair", lang, { cost: repCost }), onClick: () => { const r = engine.repair(); tone(r.ok ? 660 : 180, 120); say(t(r.key, lang, r.data)); saveState(); render(); } },
        { label: t("btnCycle", lang), cls: "ok", onClick: () => { const c = engine.advanceCycle(); tone(880, 180, "sine", 0, 0.28, 1320); say(t("cycleDone", lang, c)); saveState(); render(); } },
      ];
      if (sys.gas) {
        btns.unshift({ label: t("btnScoop", lang), cls: "ok", onClick: () => { const r = engine.scoopFuel(); tone(320, 260, "triangle", 0, 0.25, 580); say(t(r.key, lang, r.data)); saveState(); render(); } });
      }
      main.appendChild(makeCard(`${sys.name} (${t("fac_" + sys.faction, lang)})`, `${t("econ_" + sys.econ, lang)} • ${Math.round(sys.sec * 100)}% • ${engine.ship.name}`, btns));
      main.appendChild(makeCard("System", "", [
        { label: t("btnSave", lang), onClick: () => { saveState(); tone(880, 90); say(t("saved", lang)); } },
        { label: t("btnNew", lang), onClick: () => { engine.newGame(); saveState(); tone(520, 150, "sine", 0, 0.25, 880); say(t("newGameOk", lang)); render(); } },
      ]));
    } else if (activeTab === "story") {
      const ch = engine.currentStory();
      if (ch) {
        main.appendChild(makeCard(lang === "de" ? ch.titleDe : ch.titleEn, lang === "de" ? ch.briefDe : ch.briefEn, [
          { label: t("btnStoryAction", lang), cls: "ok", onClick: () => { const r = engine.advanceStory(); tone(r.ok ? 880 : 180, 180); say(t(r.key, lang, r.data)); saveState(); render(); } },
        ]));
      } else {
        main.appendChild(makeCard(t("tabStory", lang), t("storyDone", lang), []));
      }
      main.appendChild(makeCard(`${sys.name} — Scanner`, sys.scanned ? t("scanDone", lang) : "Anomaly detected", sys.scanned ? [] : [
        { label: t("btnDeepScan", lang), cls: "primary", onClick: () => { const r = engine.runDeepScan(); tone(r.ok ? 1180 : 180, 220); say(t(r.key, lang, r.data)); saveState(); render(); } },
      ]));
      const rivText = engine.rivals.map((r) => `${r.name}: ${r.worth} Cr`).join(" • ");
      main.appendChild(makeCard(`Net Worth: ${engine.netWorth} Cr`, rivText, []));
    } else if (activeTab === "crew") {
      engine.crew.forEach((o, idx) => {
        main.appendChild(makeCard(`[AN BORD] ${o.name}`, `${o.role} • ${o.salary} Cr/cycle`, [
          { label: t("btnDismiss", lang), onClick: () => { const r = engine.dismissOfficer(idx); say(t(r.key, lang, r.data)); saveState(); render(); } },
        ]));
      });
      OFFICERS.filter((o) => !engine.crew.some((c) => c.id === o.id)).forEach((o) => {
        main.appendChild(makeCard(o.name, `${o.role} • ${o.salary} Cr/cycle`, [
          { label: t("btnHire", lang, { cost: o.cost }), cls: "primary", onClick: () => { const r = engine.hireOfficer(o.id); tone(r.ok ? 880 : 180, 140); say(t(r.key, lang, r.data)); saveState(); render(); } },
        ]));
      });
    } else if (activeTab === "market") {
      main.appendChild(makeCard(t("tabMarket", lang), sys.name, [
        { label: t("btnRoute", lang), cls: "primary", onClick: () => {
          const r = engine.bestTradeRoute();
          if (r) say(t("routeBest", lang, { good: t("good_" + r.goodId, lang), buy: r.buy, dest: r.dest, dist: r.dist, sell: r.sell, profit: r.profit }));
          else say(t("routeNone", lang));
        }},
      ]));
      for (const c of COMMODITIES) {
        const p = engine.prices[sys.id][c.id];
        const st = engine.stock[sys.id][c.id];
        const own = engine.cargo[c.id] || 0;
        const name = t("good_" + c.id, lang);
        main.appendChild(makeCard(name, `Buy ${p.buy} Cr | Sell ${p.sell} Cr | Hold ${own} | Stock ${st}`, [
          { label: `${t("btnBuy", lang)} (${p.buy})`, cls: "primary", aria: `${t("btnBuy", lang)} ${name}`, onClick: () => {
            const r = engine.buyCommodity(c.id, 1);
            tone(r.ok ? 660 : 180, 100);
            say(r.ok ? t(r.key, lang, { qty: 1, good: name, cost: r.data.cost }) : t(r.key, lang, r.data));
            saveState(); render();
          }},
          { label: `${t("btnSell", lang)} (${p.sell})`, cls: "ok", aria: `${t("btnSell", lang)} ${name}`, onClick: () => {
            const r = engine.sellCommodity(c.id, 1);
            tone(r.ok ? 880 : 180, 120);
            say(r.ok ? t(r.key, lang, { qty: 1, good: name, gain: r.data.gain }) : t(r.key, lang, r.data));
            saveState(); render();
          }},
        ]));
      }
    } else if (activeTab === "nav") {
      for (const item of engine.reachableSystems()) {
        const s = item.sys;
        main.appendChild(makeCard(`${s.name} (${item.dist} LY)`, `${t("fac_" + s.faction, lang)} • ${t("econ_" + s.econ, lang)} • ${Math.round(s.sec * 100)}%${s.gas ? " • Gas" : ""}`, [
          { label: t("btnJump", lang, { fuel: item.fuel }), cls: item.dist <= engine.jumpRange ? "primary" : "", onClick: () => {
            const r = engine.jumpTo(s.id);
            tone(r.ok ? 240 : 160, 260, "sawtooth", 0, 0.25, r.ok ? 980 : 110);
            say(t(r.key, lang, r.data));
            saveState(); render();
          }},
        ]));
      }
    } else if (activeTab === "missions") {
      engine.missions.forEach((m, idx) => {
        const title = lang === "de" ? m.titleDe : m.titleEn;
        const canDone = m.active && m.destId === engine.systemId && m.kind !== "bounty";
        main.appendChild(makeCard((m.active ? "[AKTIV] " : "") + title, `${m.reward} Cr • ${engine.systems[m.destId].name}`, [
          { label: canDone ? t("btnComplete", lang) : t("btnAccept", lang), cls: canDone ? "ok" : "primary", onClick: () => {
            const r = engine.interactMission(idx);
            tone(r.ok ? 780 : 180, 140);
            say(t(r.key, lang, Object.assign({ title }, r.data || {})));
            saveState(); render();
          }},
        ]));
      });
    } else if (activeTab === "shipyard") {
      for (const sh of SHIPS) {
        const owned = sh.id === engine.shipId;
        main.appendChild(makeCard(`${sh.name}${owned ? " [AKTIV]" : ""}`, `${sh.price} Cr • Cargo ${sh.cargo} • Hull ${sh.hull} • Range ${sh.range} LY`, owned ? [] : [
          { label: `${t("btnBuy", lang)} (${sh.price} Cr)`, cls: "primary", onClick: () => {
            const r = engine.buyShip(sh.id);
            tone(r.ok ? 880 : 180, 180);
            say(t(r.key, lang, r.data));
            saveState(); render();
          }},
        ]));
      }
      for (const k of UPGRADE_KEYS) {
        const lvl = engine.upgrades[k];
        const cost = engine.upgradeCost(k);
        const name = t("up_" + k, lang);
        main.appendChild(makeCard(`${name} Lv.${lvl}/5`, lvl >= 5 ? "MAX" : `${cost} Cr`, lvl >= 5 ? [] : [
          { label: `${t("btnBuy", lang)} (${cost} Cr)`, cls: "ok", onClick: () => {
            const r = engine.buyUpgrade(k);
            tone(r.ok ? 920 : 180, 140);
            say(r.ok ? t(r.key, lang, { name, lvl: r.data.lvl }) : t(r.key, lang, r.data));
            saveState(); render();
          }},
        ]));
      }
    } else if (activeTab === "empire") {
      engine.stations.forEach((st, idx) => {
        const def = STATIONS.find((d) => d.id === st.stationId);
        const name = t("st_" + st.stationId, lang);
        main.appendChild(makeCard(`${name} (${engine.systems[st.systemId].name})`, `Income: ${engine.stationIncome(st)} Cr/cycle • Freighters: ${st.freighters} • Drones: ${st.drones}`, [
          { label: t("btnFreighter", lang, { cost: def.fCost }), cls: "primary", onClick: () => {
            const r = engine.buyFreighter(idx); tone(r.ok ? 880 : 180, 120); say(t(r.key, lang, r.data)); saveState(); render();
          }},
          { label: t("btnDrone", lang, { cost: def.dCost }), cls: "ok", onClick: () => {
            const r = engine.buyDrone(idx); tone(r.ok ? 880 : 180, 120); say(t(r.key, lang, r.data)); saveState(); render();
          }},
        ]));
      });
      for (const def of STATIONS) {
        const name = t("st_" + def.id, lang);
        main.appendChild(makeCard(`${name} (${sys.name})`, `+${def.baseIncome} Cr/cycle`, [
          { label: t("btnBuild", lang, { cost: def.cost }), cls: "primary", onClick: () => {
            const r = engine.buildStation(def.id);
            tone(r.ok ? 784 : 180, 180, "sine", 0, 0.28, r.ok ? 1568 : 110);
            say(r.ok ? t(r.key, lang, { name, system: sys.name }) : t(r.key, lang, r.data));
            saveState(); render();
          }},
        ]));
      }
    }
  }

  ["cockpit", "story", "market", "nav", "missions", "shipyard", "crew", "empire"].forEach((tab) => {
    document.getElementById("tab-" + tab).addEventListener("click", () => {
      activeTab = tab;
      tone(720, 45);
      vibe(12);
      render();
    });
  });

  document.getElementById("btn-lang").addEventListener("click", () => {
    lang = lang === "de" ? "en" : "de";
    langPref = lang;
    saveState();
    render();
    say(t("langSwitched", lang));
  });
  window.addEventListener("languagechange", () => {
    if (langPref === "auto") {
      lang = resolveLang("auto");
      render();
    }
  });
  document.getElementById("btn-status").addEventListener("click", () => {
    say(document.getElementById("status-strip").textContent);
  });
  document.getElementById("btn-stereo").addEventListener("click", () => {
    say(t("stereoTest", lang));
    tone(880, 260, "sine", -1, 0.3);
    setTimeout(() => tone(1320, 260, "sine", 0, 0.3, 1760), 700);
    setTimeout(() => tone(880, 260, "sine", 1, 0.3), 1400);
  });
  document.getElementById("btn-update").addEventListener("click", async () => {
    tone(720, 60);
    say(t("updChecking", lang));
    const res = await window.APP_UPDATER.checkForUpdate();
    if (res.error) {
      say(t("updError", lang));
    } else if (res.updateAvailable) {
      const msg = t("updAvailable", lang, { version: res.version });
      say(msg);
      const main = document.getElementById("panel-main");
      if (main) {
        main.prepend(makeCard(`Update v${res.version}`, msg, [
          { label: "APK Download", cls: "ok", onClick: () => window.open(res.downloadUrl, "_blank") },
        ]));
      }
    } else {
      say(t("updUpToDate", lang, { version: window.APP_UPDATER.CURRENT_APP_VERSION }));
    }
  });

  document.getElementById("btn-steer-l").addEventListener("click", () => {
    const r = engine.combatSteer(-0.24);
    tone(r.locked ? 1320 : 880, 90, "sine", r.angle, 0.28);
    if (r.locked) say(t("combatLock", lang));
    drawRadar();
  });
  document.getElementById("btn-steer-r").addEventListener("click", () => {
    const r = engine.combatSteer(0.24);
    tone(r.locked ? 1320 : 880, 90, "sine", r.angle, 0.28);
    if (r.locked) say(t("combatLock", lang));
    drawRadar();
  });
  document.getElementById("btn-fire").addEventListener("click", () => {
    tone(1420, 140, "sawtooth", engine.combat ? engine.combat.angle : 0, 0.28, 260);
    const r = engine.combatFire();
    if (r.key !== "none") say(t(r.key, lang, r.data));
    saveState();
    render();
  });
  document.getElementById("btn-missile").addEventListener("click", () => {
    tone(420, 260, "sawtooth", 0, 0.32, 130);
    const r = engine.combatFireMissile();
    if (r.key !== "none") say(t(r.key, lang, r.data));
    saveState();
    render();
  });
  document.getElementById("btn-shield").addEventListener("click", () => {
    const r = engine.combatShieldBoost();
    tone(r.ok ? 440 : 170, 200, "sine", 0, 0.25, r.ok ? 980 : 120);
    say(t(r.key, lang, r.data));
    drawRadar();
  });
  document.getElementById("btn-warp").addEventListener("click", () => {
    const r = engine.combatEscape();
    tone(r.ok ? 200 : 160, 300, "sawtooth", 0, 0.26, r.ok ? 1100 : 100);
    say(t(r.key, lang, r.data));
    saveState();
    render();
  });

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
  }

  render();
})();
