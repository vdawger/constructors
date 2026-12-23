import { useEffect, useRef, useState, useSyncExternalStore } from "react";

export function useWindowEvent<K extends keyof WindowEventMap>(type: K, handler: (e: WindowEventMap[K]) => void): void {
  const ref = useRef(handler);
  ref.current = handler;
  useEffect(() => {
    const fn = (e: WindowEventMap[K]): void => ref.current(e);
    window.addEventListener(type, fn);
    return () => window.removeEventListener(type, fn);
  }, [type]);
}

function onHash(cb: () => void): () => void {
  window.addEventListener("hashchange", cb);
  return () => window.removeEventListener("hashchange", cb);
}

export function useHash(): string {
  return useSyncExternalStore(onHash, () => window.location.hash);
}

export function useDisposable<T extends { dispose(): void }>(make: () => T, deps: readonly unknown[]): T | null {
  const [value, setValue] = useState<T | null>(null);
  const makeRef = useRef(make);
  makeRef.current = make;
  useEffect(() => {
    const v = makeRef.current();
    setValue(v);
    return () => {
      v.dispose();
      setValue(null);
    };
    // biome-ignore lint/correctness/useExhaustiveDependencies: deps are passed through by the caller
  }, deps);
  return value;
}
