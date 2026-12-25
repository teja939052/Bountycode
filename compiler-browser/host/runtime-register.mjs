if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/runtime-service-worker.js", {scope: "/"}).catch(() => {});
}
try {
  if (navigator.storage?.persist) void navigator.storage.persist();
} catch { /* private browsing and denied persistence are valid */ }
