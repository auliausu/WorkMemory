const API = "http://127.0.0.1:8765";
async function captureActiveTab() {
  try {
    const settingsResponse = await fetch(`${API}/api/settings`);
    if (!settingsResponse.ok) return;
    const settings = await settingsResponse.json();
    if (settings.browser_tracking_enabled !== "true" || settings.tracking_paused === "true") return;

    const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
    if (!tab?.url || !/^https?:\/\//i.test(tab.url)) return;
    await fetch(`${API}/api/browser-context`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        browser: "Chrome",
        title: tab.title || "",
        url: tab.url,
        captured_at: new Date().toISOString()
      })
    });
  } catch (_) {
    // WorkMemory may be stopped; retry on the next alarm or tab change.
  }
}

chrome.runtime.onInstalled.addListener(() => chrome.alarms.create("workmemory-active-tab", { periodInMinutes: 0.25 }));
chrome.alarms.onAlarm.addListener(captureActiveTab);
chrome.tabs.onActivated.addListener(captureActiveTab);
chrome.tabs.onUpdated.addListener((_tabId, changeInfo, tab) => {
  if (tab.active && (changeInfo.status === "complete" || changeInfo.title || changeInfo.url)) captureActiveTab();
});
