import { useEffect, useRef, useState } from "react";

type Props = { mode: number; paused: boolean };
const colors = ["#387b60", "#c28e3c", "#537ea3"];

/** A three-ribbon sculpture inspired by BountyCode's interlocking mark.
 * It is decorative: the accessible stage controls and captions live in the parent.
 */
export default function LearningOrbit({ mode, paused }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const selection = useRef(mode), freeze = useRef(paused);
  const [ready, setReady] = useState(false);
  useEffect(() => { selection.current = mode; }, [mode]);
  useEffect(() => { freeze.current = paused; }, [paused]);

  useEffect(() => {
    const el = host.current;
    if (!el || window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches) return;
    // The existing interactive SVG fallback is cheaper than WebGL on phones/low-memory devices.
    const memory = (navigator as Navigator & {deviceMemory?:number}).deviceMemory;
    if (window.matchMedia?.("(max-width: 767px)")?.matches || (memory !== undefined && memory <= 4)) return;
    let disposed = false;
    let cleanup = () => {};
    let startup: IntersectionObserver | undefined;

    async function start() {
      try {
        const T = await import("three");
        if (disposed) return;
        const renderer = new T.WebGLRenderer({ alpha: true, antialias: true, powerPreference: "low-power" });
        const scene = new T.Scene();
        const camera = new T.PerspectiveCamera(38, 1, 0.1, 60);
        camera.position.set(0, 0, 10.7);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1));
        renderer.setClearColor(0x000000, 0);
        el!.appendChild(renderer.domElement);
        const sculpture = new T.Group();
        scene.add(sculpture);
        const resources: { dispose(): void }[] = [];
        const petals: any[] = [];
        // Each ribbon forms a closed, tapered petal. Rotate copies by 120 degrees
        // and weave their central crossings through three depth levels.
        for (let i = 0; i < 3; i++) {
          const points = [];
          for (let j = 0; j < 72; j++) {
            const t = j / 72 * Math.PI * 2;
            const y = 0.71 + 1.48 * Math.cos(t);
            const x = 0.86 * Math.sin(t) * (0.78 - 0.22 * Math.cos(t));
            const z = 0.22 * Math.sin(t * 2 + i * Math.PI * 2 / 3);
            points.push(new T.Vector3(x, y, z));
          }
          const curve = new T.CatmullRomCurve3(points, true, "centripetal");
          const geometry = new T.TubeGeometry(curve, 80, 0.145, 10, true);
          const material = new T.MeshStandardMaterial({ color: colors[i], roughness: 0.34, metalness: 0.24 });
          resources.push(geometry, material);
          const petal = new T.Group();
          petal.rotation.z = i * Math.PI * 2 / 3;
          const ribbon = new T.Mesh(geometry, material);
          petal.add(ribbon);
          const markerGeo = new T.SphereGeometry(0.17, 16, 12);
          const markerMat = new T.MeshStandardMaterial({ color: colors[i], roughness: 0.28, metalness: 0.2 });
          const marker = new T.Mesh(markerGeo, markerMat);
          resources.push(markerGeo, markerMat);
          petal.add(marker);
          sculpture.add(petal);
          petals.push({ petal, material, marker, curve });
        }
        const guideGeo = new T.TorusGeometry(2.65, 0.008, 6, 96);
        const guideMat = new T.MeshBasicMaterial({ color: 0x9aaf9d, transparent: true, opacity: 0.5 });
        resources.push(guideGeo, guideMat);
        const guide = new T.Mesh(guideGeo, guideMat);
        guide.position.z = -0.55;
        scene.add(guide);
        scene.add(new T.HemisphereLight(0xfffdf0, 0x8da397, 2.3));
        const light = new T.DirectionalLight(0xffffff, 3.2);
        light.position.set(3, 5, 6);
        scene.add(light);
        const fill = new T.DirectionalLight(0xffd5a0, 1.3);
        fill.position.set(-4, -2, 1);
        scene.add(fill);

        let visible = true, lost = false, raf = 0, elapsed = 0, last = 0, lastPaint = 0, lastMode = -1;
        let px = 0, py = 0;
        const resize = () => {
          const w = el!.clientWidth, h = el!.clientHeight;
          if (!w || !h || lost) return;
          camera.aspect = w / h;
          camera.position.z = 10.7 * Math.max(1, 0.86 / camera.aspect);
          camera.updateProjectionMatrix();
          renderer.setSize(w, h, false);
          renderer.render(scene, camera);
        };
        const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(resize) : undefined;
        ro?.observe(el!);
        window.addEventListener("resize", resize);
        const io = typeof IntersectionObserver !== "undefined" ? new IntersectionObserver(entries => { visible = entries[0]?.isIntersecting ?? false; }) : undefined;
        io?.observe(el!);
        const pointer = (event: PointerEvent) => {
          const rect = el!.getBoundingClientRect();
          px = (event.clientX - rect.left) / Math.max(rect.width, 1) - 0.5;
          py = (event.clientY - rect.top) / Math.max(rect.height, 1) - 0.5;
        };
        const reset = () => { px = 0; py = 0; };
        const contextLost = (event: Event) => { event.preventDefault(); lost = true; setReady(false); cancelAnimationFrame(raf); };
        el!.addEventListener("pointermove", pointer);
        el!.addEventListener("pointerleave", reset);
        renderer.domElement.addEventListener("webglcontextlost", contextLost);

        const tick = (now: number) => {
          if (disposed || lost) return;
          raf = requestAnimationFrame(tick);
          if (!visible || document.hidden) { last=now;return; }
          // Render at 30fps; avoid needless GPU work when paused or offscreen.
          if(now-lastPaint<32)return;
          if(freeze.current && lastMode===selection.current){last=now;return;}
          const dt = Math.min(0.05, (now - (last || now)) / 1000);
          last = now;lastPaint=now;lastMode=selection.current;
          if (!freeze.current) {
            elapsed += dt;
            const assembly = Math.min(1, elapsed / 1.25);
            const ease = 1 - Math.pow(1 - assembly, 3);
            sculpture.rotation.x += (0.14 + py * 0.28 - sculpture.rotation.x) * 0.055;
            sculpture.rotation.y += (Math.sin(elapsed * 0.65) * 0.2 + px * 0.45 - sculpture.rotation.y) * 0.055;
            petals.forEach(({ petal, marker, curve }, i) => {
              const separation = (1 - ease) * 1.35;
              const angle = i * Math.PI * 2 / 3;
              petal.position.set(-Math.sin(angle) * separation, Math.cos(angle) * separation, 0);
              marker.position.copy(curve.getPointAt((elapsed * 0.12 + i / 3) % 1));
            });
          }
          petals.forEach(({ petal, material }, i) => {
            const selected = selection.current === i;
            material.emissive.set(colors[i]);
            material.emissiveIntensity = selected ? 0.18 : 0;
            const scale = selected ? 1.035 : 1;
            petal.scale.setScalar(scale);
          });
          renderer.render(scene, camera);
        };
        cleanup = () => {
          cancelAnimationFrame(raf);
          ro?.disconnect(); io?.disconnect();
          window.removeEventListener("resize", resize);
          el!.removeEventListener("pointermove", pointer);
          el!.removeEventListener("pointerleave", reset);
          renderer.domElement.removeEventListener("webglcontextlost", contextLost);
          resources.forEach(resource => resource.dispose());
          renderer.dispose();
          renderer.domElement.remove();
        };
        // Initialise a valid assembled sculpture even when motion was paused
        // before the lazy-loaded renderer arrived.
        petals.forEach(({ marker, curve }, i) => marker.position.copy(curve.getPointAt(i / 3)));
        resize();
        if (disposed) { cleanup(); return; }
        setReady(true);
        raf = requestAnimationFrame(tick);
      } catch {
        cleanup();
        if (!disposed) setReady(false);
      }
    }
    if (typeof IntersectionObserver !== "undefined") {
      startup = new IntersectionObserver(entries => {
        if (entries.some(e => e.isIntersecting)) { startup?.disconnect(); void start(); }
      }, { rootMargin: "120px" });
      startup.observe(el);
    } else {
      void start();
    }
    return () => { disposed = true; startup?.disconnect(); cleanup(); };
  }, []);

  return <div ref={host} className="lp-orbit-host" data-webgl={ready ? "ready" : "fallback"} aria-hidden="true">
    <svg className="lp-orbit-fallback" viewBox="0 0 420 360">
      <circle cx="210" cy="180" r="145" fill="none" stroke="#aebfaf" strokeDasharray="3 6"/>
      {[0,1,2].map(i => <g key={i} transform={`rotate(${i*120} 210 180)`}><path d="M210 54 C277 95 273 173 210 226 C147 173 143 95 210 54 Z" fill="none" stroke={colors[i]} strokeWidth={mode===i?15:11} strokeLinecap="round" strokeLinejoin="round"/><circle cx="210" cy="54" r="7" fill={colors[i]}/></g>)}
      <circle cx="210" cy="180" r="4" fill="#486d55"/>
    </svg>
  </div>;
}
