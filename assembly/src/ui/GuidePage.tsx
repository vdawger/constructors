import { type ReactElement, use, useState } from "react";
import { CATEGORY, stepActions } from "../actions.ts";
import { waysAt } from "../anim.ts";
import { type BomRow, bom, guideParts } from "../bom.ts";
import type { Guide } from "../format.ts";
import { useWindowEvent } from "../lib/events.ts";
import { loadGuide, loadIndex, loadModel } from "../lib/load.ts";
import { explodedHref, guideHref } from "../route.ts";
import { Arrow, Icon } from "./icons.tsx";
import { type Mode, Viewer } from "./Viewer.tsx";

type Tab = "step" | "all";

const MODES: readonly { mode: Mode; icon: "eye" | "ghost" | "hide"; label: string }[] = [
  { mode: "show", icon: "eye", label: "Show" },
  { mode: "ghost", icon: "ghost", label: "See through" },
  { mode: "hide", icon: "hide", label: "Hide" },
];

function stepsWith(g: Guide, name: string): number[] {
  return g.steps.flatMap((s, i) => (s.parts.includes(name) || s.carry.includes(name) ? [i] : []));
}

function ModeButtons(props: {
  readonly names: readonly string[];
  readonly modes: ReadonlyMap<string, Mode>;
  readonly set: (names: readonly string[], m: Mode) => void;
}): ReactElement {
  const cur = props.names.map((n) => props.modes.get(n) ?? "show");
  const same = cur.every((m) => m === cur[0]) ? cur[0] : null;
  return (
    <span className="modes">
      {MODES.map((m) => (
        <button
          key={m.mode}
          type="button"
          className={`mini${same === m.mode ? " on" : ""}`}
          title={m.label}
          aria-label={m.label}
          onClick={(e) => {
            e.stopPropagation();
            props.set(props.names, m.mode);
          }}
        >
          <Icon name={m.icon} size={16} />
        </button>
      ))}
    </span>
  );
}

function BomList(props: {
  readonly rows: readonly BomRow[];
  readonly modes: ReadonlyMap<string, Mode>;
  readonly selected: string | null;
  readonly setModes: (names: readonly string[], m: Mode) => void;
  readonly onHover: (names: readonly string[]) => void;
  readonly onSelect: (name: string) => void;
}): ReactElement {
  if (!props.rows.length) {
    return (
      <p className="empty">
        <Icon name="check" /> Nothing new
      </p>
    );
  }
  return (
    <ul className="bom">
      {props.rows.map((r) => (
        <li
          key={`${r.category}|${r.label}`}
          className={props.selected && r.names.includes(props.selected) ? "sel" : ""}
          onPointerEnter={() => props.onHover(r.names)}
          onPointerLeave={() => props.onHover([])}
        >
          <button type="button" className="bom-row" onClick={() => r.names[0] && props.onSelect(r.names[0])}>
            <i className="swatch" style={{ background: r.color }} />
            <span className="cat" title={CATEGORY[r.category].label}>
              <Icon name={CATEGORY[r.category].icon} size={16} title={CATEGORY[r.category].label} />
            </span>
            <span className="bom-label">{r.label}</span>
            <b className="qty">×{r.count}</b>
          </button>
          <ModeButtons names={r.names} modes={props.modes} set={props.setModes} />
        </li>
      ))}
    </ul>
  );
}

export function GuidePage(props: {
  readonly id: string;
  readonly step: number;
  readonly at: number | null;
  readonly exploded: boolean;
}): ReactElement {
  const guide = use(loadGuide(props.id));
  const model = use(loadModel(guide.model));
  const index = use(loadIndex());
  const n = guide.steps.length;
  const step = Math.min(Math.max(props.step, 1), n) - 1;
  const cur = guide.steps[step];
  const [replay, setReplay] = useState(0);
  const [modes, setModesState] = useState<ReadonlyMap<string, Mode>>(new Map());
  const [selected, setSelected] = useState<string | null>(null);
  const [hoverPick, setHoverPick] = useState<string | null>(null);
  const [hoverRows, setHoverRows] = useState<readonly string[]>([]);
  const [panel, setPanel] = useState(() => window.innerWidth > 900);
  const [tab, setTab] = useState<Tab>("step");
  const [toast, setToast] = useState(false);
  const [help, setHelp] = useState(false);

  const { exploded } = props;
  const pieces = bom(guide, guideParts(guide)).reduce((sum, r) => sum + r.count, 0);
  const toggleExploded = (): void => {
    window.location.hash = exploded ? guideHref(guide.id) : explodedHref(guide.id);
  };

  const go = (k: number): void => {
    const s = Math.min(Math.max(k, 1), n);
    if (s === step + 1 && props.at === null && !exploded) setReplay((r) => r + 1);
    else window.location.hash = guideHref(guide.id, s);
  };
  const setModes = (names: readonly string[], m: Mode): void =>
    setModesState((prev) => {
      const next = new Map(prev);
      for (const x of names) next.set(x, m);
      return next;
    });
  const copyLink = (): void => {
    const url =
      window.location.href.split("#")[0] +
      (exploded ? explodedHref(guide.id, props.at) : guideHref(guide.id, step + 1, props.at));
    void navigator.clipboard.writeText(url).then(
      () => setToast(true),
      () => setToast(true),
    );
  };

  useWindowEvent("keydown", (e) => {
    if (e.target instanceof HTMLInputElement || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === "ArrowRight" || e.key === " " || e.key === "PageDown") go(exploded ? 1 : step + 2);
    else if (e.key === "ArrowLeft" || e.key === "PageUp") go(step);
    else if (e.key === "Home") go(1);
    else if (e.key === "End") go(n);
    else if (e.key === "r") setReplay((r) => r + 1);
    else if (e.key === "x") toggleExploded();
    else if (e.key === "b") setPanel((p) => !p);
    else if (e.key === "?") setHelp((h) => !h);
    else if (e.key === "Escape") {
      setSelected(null);
      setHelp(false);
    } else return;
    e.preventDefault();
  });

  const pos = index.guides.findIndex((g) => g.id === guide.id);
  const nextGuide = index.guides[pos + 1];
  const actions = stepActions(guide, step);
  const rows = bom(
    guide,
    tab === "step" && !exploded ? [...(cur?.parts ?? []), ...(cur?.carry ?? [])] : guideParts(guide),
  );
  const hovered = new Set<string>([...hoverRows, ...(hoverPick ? [hoverPick] : [])]);
  const info = selected ? guide.bodies.get(selected) : undefined;
  const last = !exploded && step === n - 1;

  return (
    <div className={`guide${panel ? " with-panel" : ""}`} data-guide={guide.id} data-step={exploded ? "x" : step + 1}>
      <header className="bar">
        <a className="btn icon-btn" href="#/" title="All guides" aria-label="All guides">
          <Icon name="home" />
        </a>
        <h1 className="title">{guide.title}</h1>
        <span className="counter">
          {exploded ? (
            <b>×{pieces}</b>
          ) : (
            <>
              <b>{step + 1}</b>/{n}
            </>
          )}
        </span>
        <span className="spacer" />
        <button
          type="button"
          className={`btn icon-btn${exploded ? " on" : ""}`}
          title="Exploded view (X)"
          aria-pressed={exploded}
          onClick={toggleExploded}
        >
          <Icon name="explode" />
        </button>
        <button type="button" className="btn icon-btn" title="Copy link to this step" onClick={copyLink}>
          <Icon name="link" />
        </button>
        <button
          type="button"
          className={`btn icon-btn${panel ? " on" : ""}`}
          title="Parts (B)"
          aria-pressed={panel}
          onClick={() => setPanel((p) => !p)}
        >
          <Icon name="list" />
        </button>
        <button type="button" className="btn icon-btn" title="Keys (?)" onClick={() => setHelp((h) => !h)}>
          <Icon name="help" />
        </button>
      </header>

      <div className={`stage${hoverPick ? " pointing" : ""}`}>
        <Viewer
          guide={guide}
          model={model}
          step={step}
          at={props.at}
          exploded={exploded}
          replay={replay}
          modes={modes}
          selected={selected}
          hovered={hovered}
          onPick={setSelected}
          onHover={setHoverPick}
        />
        {info && selected ? (
          <div className="info" role="dialog" aria-label={info.label}>
            <div className="info-head">
              <i className="swatch" style={{ background: info.color }} />
              <div>
                <b>{info.label || "Lock nut insert"}</b>
                <div className="note">
                  <Icon name={CATEGORY[info.category].icon} size={14} /> {CATEGORY[info.category].label}
                </div>
              </div>
              <button type="button" className="mini" title="Close (Esc)" onClick={() => setSelected(null)}>
                <Icon name="close" size={16} />
              </button>
            </div>
            <div className="chips">
              {stepsWith(guide, selected).map((i) => (
                <a key={i} className={`chip${i === step ? " on" : ""}`} href={guideHref(guide.id, i + 1)}>
                  {i + 1}
                </a>
              ))}
            </div>
            <ModeButtons names={[selected]} modes={modes} set={setModes} />
            <code className="body-id">{selected}</code>
          </div>
        ) : null}
        {toast ? (
          <div className="toast" onAnimationEnd={() => setToast(false)}>
            <Icon name="check" size={16} /> Link copied
          </div>
        ) : null}
      </div>

      {panel ? (
        <aside className="panel" aria-label="Parts">
          <div className="tabs" role="tablist">
            {exploded ? null : (
              <button type="button" role="tab" aria-selected={tab === "step"} onClick={() => setTab("step")}>
                Step {step + 1}
              </button>
            )}
            <button type="button" role="tab" aria-selected={exploded || tab === "all"} onClick={() => setTab("all")}>
              All parts
            </button>
          </div>
          <BomList
            rows={rows}
            modes={modes}
            selected={selected}
            setModes={setModes}
            onHover={setHoverRows}
            onSelect={setSelected}
          />
        </aside>
      ) : null}

      <footer className="stepbar">
        <div className="step-main">
          <button
            type="button"
            className="btn round"
            disabled={exploded || step === 0}
            title="Back (←)"
            aria-label="Back"
            onClick={() => go(step)}
          >
            <Icon name="prev" size={24} />
          </button>
          <div className="step-text">
            <div className="step-icons">
              {exploded ? <Icon name="explode" size={22} /> : <span className="num">{step + 1}</span>}
              {(exploded ? [] : waysAt(guide, step)).map((w) => (
                <Arrow key={w.dir.join()} approach={w.dir} />
              ))}
              {(exploded ? [] : actions).map((a) => (
                <span key={a.icon} className="act" title={a.label}>
                  <Icon name={a.icon} size={22} title={a.label} />
                </span>
              ))}
            </div>
            <p className="caption">{exploded ? `All ${pieces} pieces` : cur?.caption}</p>
          </div>
          <button type="button" className="btn round ghost" title="Replay (R)" onClick={() => setReplay((r) => r + 1)}>
            <Icon name="replay" size={22} />
          </button>
          {last ? (
            <a
              className="btn round primary"
              href={nextGuide ? guideHref(nextGuide.id) : "#/"}
              title={nextGuide ? `Next: ${nextGuide.title}` : "All guides"}
            >
              <Icon name="check" size={24} />
            </a>
          ) : (
            <button
              type="button"
              className="btn round primary"
              title="Next (→)"
              aria-label="Next"
              onClick={() => go(exploded ? 1 : step + 2)}
            >
              <Icon name="next" size={24} />
            </button>
          )}
        </div>
        <nav className="ticks" aria-label="Steps">
          {guide.steps.map((s, i) => (
            <a
              key={s.caption + String(i)}
              href={guideHref(guide.id, i + 1)}
              className={exploded ? "" : i === step ? "on" : i < step ? "done" : ""}
              title={`${i + 1}. ${s.caption}`}
              aria-current={!exploded && i === step ? "step" : undefined}
            >
              <span />
            </a>
          ))}
        </nav>
        <input
          className="scrub"
          type="range"
          min={0}
          max={1}
          step={0.01}
          aria-label={exploded ? "How far apart" : "Position within the step"}
          value={props.at ?? 1}
          onChange={(e) => {
            const v = Number(e.currentTarget.valueAsNumber.toFixed(2));
            window.location.replace(exploded ? explodedHref(guide.id, v) : guideHref(guide.id, step + 1, v));
          }}
        />
      </footer>

      {help ? (
        <div className="help" role="dialog" aria-label="Keys">
          <button type="button" className="help-card" onClick={() => setHelp(false)}>
            <span>
              <kbd>←</kbd> <kbd>→</kbd> <kbd>Space</kbd> steps
            </span>
            <span>
              <kbd>R</kbd> replay · <kbd>X</kbd> exploded · <kbd>B</kbd> parts · <kbd>Esc</kbd> deselect
            </span>
            <span>Drag to orbit · scroll to zoom · right-drag to pan · click a part</span>
            <span>
              Links: <code>#/{guide.id}/3</code> step 3 · <code>#/{guide.id}/3@0.5</code> halfway
            </span>
          </button>
        </div>
      ) : null}
    </div>
  );
}
