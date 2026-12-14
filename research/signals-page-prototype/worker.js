import { scanVenue } from "./lib/venues.js";
let activeController = null;
self.onmessage = async event => {
  if (event.data?.type === "cancel") { activeController?.abort(); return; }
  if (event.data?.type !== "scan") return;
  activeController?.abort();
  activeController = new AbortController();
  const controller = activeController;
  try {
    const results = await scanVenue(event.data.venue, controller.signal, progress => self.postMessage({ type: "progress", ...progress }));
    if (controller === activeController) self.postMessage({ type: "complete", results, updatedAt: Date.now() });
  } catch (error) {
    if (controller === activeController && error.name !== "AbortError") self.postMessage({ type: "error", message: error.message, rateLimited: error.name === "RateLimitError" });
  }
};