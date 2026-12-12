export function registerServiceWorker() {
  if (!('serviceWorker' in navigator)) return;

  if (import.meta.env.DEV) {
    void (async () => {
      try {
        const regs = await navigator.serviceWorker.getRegistrations();
        await Promise.all(regs.map(reg => reg.unregister()));

        if (window.caches) {
          const keys = await window.caches.keys();
          await Promise.all(keys.map(key => window.caches.delete(key)));
        }
      } catch {
        console.warn('Service worker cleanup unavailable');
      }
    })();
    return;
  }

  const register = async () => {
    try {
      const reg = await navigator.serviceWorker.register('/service-worker.js');

      if (reg?.scope) {
        console.log('SW registered:', reg.scope);
      } else {
        console.warn('Service worker registration unavailable');
      }
    } catch {
      console.warn('Service worker registration failed');
    }
  };

  if (document.readyState === 'complete') {
    void register();
  } else {
    window.addEventListener('load', register, { once: true });
  }
}

export function isPwaInstalled() {
  return window.matchMedia('(display-mode: standalone)').matches;
}
