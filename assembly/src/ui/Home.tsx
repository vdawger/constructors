import { type ReactElement, use } from "react";
import type { Kind } from "../format.ts";
import { loadIndex } from "../lib/load.ts";
import { guideHref, SITE } from "../route.ts";
import { Icon } from "./icons.tsx";

const SECTIONS: readonly { kind: Kind; title: string }[] = [
  { kind: "chassis", title: "1 · Controllable base" },
  { kind: "addon", title: "2 · Add-ons" },
];

export function Home(): ReactElement {
  const index = use(loadIndex());
  return (
    <main
      className="home"
      ref={() => {
        document.body.dataset["ready"] = "home";
      }}
    >
      <header className="home-head">
        <a className="btn brand" href={SITE}>
          <Icon name="house" /> Rocking Rigs
        </a>
        <h1>Assembly guides</h1>
      </header>
      {SECTIONS.map((s) => (
        <section key={s.kind}>
          <h2>{s.title}</h2>
          <div className="cards">
            {index.guides
              .filter((g) => g.kind === s.kind)
              .map((g) => (
                <a key={g.id} className={`card ${g.kind}`} href={guideHref(g.id)} data-guide={g.id}>
                  <Icon name={g.kind} size={44} />
                  <span className="card-title">{g.title}</span>
                  <span className="card-steps">
                    <Icon name="list" size={14} /> {g.steps}
                  </span>
                </a>
              ))}
          </div>
        </section>
      ))}
      <footer className="home-foot" title="CAD commit the content was generated from">
        CAD {index.source} · {index.generated.replace("T", " ")}
      </footer>
    </main>
  );
}
