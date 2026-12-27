import { type ReactElement, Suspense } from "react";
import { useHash } from "./lib/events.ts";
import { parseRoute } from "./route.ts";
import { Boundary } from "./ui/Boundary.tsx";
import { GuidePage } from "./ui/GuidePage.tsx";
import { Home } from "./ui/Home.tsx";

function Loading(): ReactElement {
  return (
    <div className="loading" role="status" aria-label="Loading">
      <span className="spinner" />
    </div>
  );
}

export function App(): ReactElement {
  const route = parseRoute(useHash());
  const key = route.page === "home" ? "home" : route.id;
  return (
    <Boundary key={key}>
      <Suspense fallback={<Loading />}>
        {route.page === "home" ? (
          <Home />
        ) : (
          <GuidePage id={route.id} step={route.step} at={route.at} exploded={route.exploded} part={route.part} />
        )}
      </Suspense>
    </Boundary>
  );
}
