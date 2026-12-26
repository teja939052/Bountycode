/// <reference types="vite/client" />

declare module "*.svg" {
  const content: string;
  export default content;
}

declare module "html2canvas" {
  export interface Html2CanvasOptions {
    backgroundColor?: string;
    scale?: number;
    useCORS?: boolean;
    [key: string]: any;
  }
  function html2canvas(element: HTMLElement, options?: Html2CanvasOptions): Promise<HTMLCanvasElement>;
  export default html2canvas;
}

interface Window {
  gtag?: (...args: any[]) => void;
  USER_COLLEGE?: string;
}

interface ImportMetaEnv {
  readonly VITE_BUILD_SHA?: string;
  readonly VITE_BROWSER_COMPILER_ENABLED?: string;
  readonly VITE_BROWSER_COMPILER_ORIGIN?: string;
  readonly VITE_BROWSER_COMPILER_FULL_ORIGIN?: string;
}
