/* GitHub Releases Auto-Updater for Stellar Frontier (Android) */
(function (root) {
  const CURRENT_APP_VERSION = "1.1.2";
  const REPO_SLUG = "Lauju1909/Stellar_Frontier";

  function parseVersion(v) {
    const clean = String(v || "0.0.0").trim().replace(/^v/i, "").split("-")[0];
    const parts = clean.split(".").map((n) => parseInt(n, 10) || 0);
    while (parts.length < 3) parts.push(0);
    return parts.slice(0, 3);
  }

  function isNewer(remoteV, localV) {
    const r = parseVersion(remoteV);
    const l = parseVersion(localV);
    for (let i = 0; i < 3; i++) {
      if (r[i] > l[i]) return true;
      if (r[i] < l[i]) return false;
    }
    return false;
  }

  function extractApkAsset(release) {
    const assets = (release && release.assets) || [];
    const apk = assets.find((a) => String(a.name || "").toLowerCase().endsWith(".apk"));
    return apk ? apk.browser_download_url : (release && release.html_url) || `https://github.com/${REPO_SLUG}/releases`;
  }

  async function checkForUpdate(repoSlug = REPO_SLUG, localVersion = CURRENT_APP_VERSION) {
    try {
      const res = await fetch(`https://api.github.com/repos/${repoSlug}/releases/latest`, {
        headers: { Accept: "application/vnd.github+json" },
      });
      if (!res.ok) return { updateAvailable: false, version: localVersion, error: `HTTP ${res.status}` };
      const rel = await res.json();
      const remoteV = String(rel.tag_name || "0.0.0").replace(/^v/i, "");
      const newer = isNewer(remoteV, localVersion);
      return {
        updateAvailable: newer,
        version: remoteV,
        downloadUrl: extractApkAsset(rel),
        htmlUrl: rel.html_url || `https://github.com/${repoSlug}/releases`,
        changelog: String(rel.body || "").slice(0, 200),
        error: null,
      };
    } catch (err) {
      return { updateAvailable: false, version: localVersion, error: String(err) };
    }
  }

  const api = { CURRENT_APP_VERSION, REPO_SLUG, parseVersion, isNewer, extractApkAsset, checkForUpdate };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.APP_UPDATER = api;
})(typeof window !== "undefined" ? window : globalThis);
