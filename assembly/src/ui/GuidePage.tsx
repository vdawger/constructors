import { type ReactElement, Suspense, use, useRef, useState } from "react";
import { CATEGORY, GLUE, stepActions, stepGlue } from "../actions.ts";
import { waysAt } from "../anim.ts";
import type { Guide, Part } from "../format.ts";
import { useWindowEvent } from "../lib/events.ts";
import { clearThumbsSafe, loadGuide, loadModel, loadThumbsSafe } from "../lib/load.ts";
import type { Thumbs } from "../lib/thumbs.ts";
import { allExtras, allParts, sizeText, stepParts, stepsUsing } from "../parts.ts";
import { explodedHref, guideHref, partHref, SITE } from "../route.ts";
import { Boundary } from "./Boundary.tsx";
import { Arrow, Icon } from "./icons.tsx";
import { ModeButtons, PartBox, PartStrip } from "./Parts.tsx";
import { type Mode, Viewer } from "./Viewer.tsx";

type Tab = "step" | "all";

const EMPTY_THUMBS: Thumbs = new Map();

function WithThumbs(props: {
  readonly guideId: string;
  readonly render: (thumbs: Thumbs) => ReactElement | null;
}): ReactElement | null {
  const thumbs = use(loadThumbsSafe(props.guideId));
  return props.render(thumbs);
}

function ViewerSlot(props: {
  readonly guide: Guide;
  readonly step: number;
  readonly at: number | null;
  readonly exploded: boolean;
  readonly replay: number;
  readonly modes: ReadonlyMap<string, Mode>;
  readonly selected: string | null;
  readonly hovered: ReadonlySet<string>;
  readonly focus: Part | null;
  readonly wide: boolean;
  readonly onPick: (name: string | null) => void;
  readonly onHover: (name: string | null) => void;
  readonly onPart: (n: number) => void;
}): ReactElement {
  const model = use(loadModel(props.guide.model));
  return <Viewer {...props} model={model} />;
}

export function GuidePage(props: {
  readonly id: string;
  readonly step: number;
  readonly at: number | null;
  readonly exploded: boolean;
  readonly part: number | null;
}): ReactElement {
  const guide = use(loadGuide(props.id));
  const [modelRetry, setModelRetry] = useState(0);
  const n = guide.steps.length;
  const { exploded } = props;
  const lastStep = useRef(0);
  if (!exploded) lastStep.current = Math.min(Math.max(props.step, 1), n) - 1;
  const step = lastStep.current;
  const focus = guide.parts.find((p) => p.n === props.part) ?? null;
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

  const [wide, setWide] = useState(false);

  const pieces = guide.parts.reduce((sum, p) => sum + p.pieces.length, 0);
  const toggleExploded = (): void => {
    window.location.hash = exploded ? guideHref(guide.id, step + 1) : explodedHref(guide.id);
  };
  const openPart = (k: number): void => {
    setSelected(null);
    window.location.hash = partHref(guide.id, step + 1, k);
  };
  const closePart = (): void => {
    setSelected(null);
    if (focus) window.location.hash = guideHref(guide.id, step + 1);
  };

  const go = (k: number): void => {
    const s = Math.min(Math.max(k, 1), n);
    setSelected(null);
    if (s === step + 1 && props.at === null && !exploded && !focus) setReplay((r) => r + 1);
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
      (exploded
        ? explodedHref(guide.id, props.at, focus?.n ?? null)
        : focus
          ? partHref(guide.id, step + 1, focus.n)
          : guideHref(guide.id, step + 1, props.at));
    void navigator.clipboard.writeText(url).then(
      () => setToast(true),
      () => setToast(true),
    );
  };

  useWindowEvent("keydown", (e) => {
    if (e.target instanceof HTMLInputElement || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === "ArrowRight" || e.key === " " || e.key === "PageDown") go(exploded ? step + 1 : step + 2);
    else if (e.key === "ArrowLeft" || e.key === "PageUp") go(step);
    else if (e.key === "Home") go(1);
    else if (e.key === "End") go(n);
    else if (e.key === "r") setReplay((r) => r + 1);
    else if (e.key === "x") toggleExploded();
    else if (e.key === "b") setPanel((p) => !p);
    else if (e.key === "?") setHelp((h) => !h);
    else if (e.key === "Escape") {
      closePart();
      setHelp(false);
    } else return;
    e.preventDefault();
  });

  const actions = stepActions(guide, step);
  const stepExtras = guide.steps[step]?.extra ?? [];
  const inStep = tab === "step" && !exploded;
  const rows = inStep ? stepParts(guide, step) : allParts(guide);
  const extras = inStep ? stepExtras : allExtras(guide);
  const hovered = new Set<string>([...hoverRows, ...(hoverPick ? [hoverPick] : [])]);
  const card = focus ?? (selected ? (guide.partOf.get(selected) ?? null) : null);
  const onBase = selected !== null && guide.base.includes(selected);
  const makeTiles = (thumbs: Thumbs) => ({
    thumbs,
    href: (p: Part) => partHref(guide.id, step + 1, p.n),
    current: card,
    onHover: setHoverRows,
  });
  const last = !exploded && step === n - 1;

  return (
    <div className={`guide${panel ? " with-panel" : ""}`} data-guide={guide.id} data-step={exploded ? "x" : step + 1}>
      <header className="bar">
        <a className="btn brand" href={SITE} title="Rocking Rigs home">
          <Icon name="house" /> <span>Rocking Rigs</span>
        </a>
        <a className="btn icon-btn" href="#/" title="All guides" aria-label="All guides">
          <Icon name="grid" />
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
        <button type="button" className="btn icon-btn keys" title="Keys (?)" onClick={() => setHelp((h) => !h)}>
          <Icon name="help" />
        </button>
      </header>

      <div className={`stage${hoverPick ? " pointing" : ""}`}>
        <Boundary
          key={`viewer-${guide.id}-${modelRetry}`}
          variant="slot"
          onRetry={() => {
            clearThumbsSafe(guide.id);
            setModelRetry((r) => r + 1);
          }}
        >
          <Suspense
            fallback={
              <div className="loading" role="status" aria-label="Loading 3D model">
                <span className="spinner" />
              </div>
            }
          >
            <ViewerSlot
              guide={guide}
              step={step}
              at={props.at}
              exploded={exploded}
              replay={replay}
              modes={modes}
              selected={selected}
              hovered={hovered}
              focus={focus}
              wide={wide}
              onPick={setSelected}
              onHover={setHoverPick}
              onPart={openPart}
            />
          </Suspense>
        </Boundary>
        {exploded || focus ? null : (
          <button
            type="button"
            className="btn icon-btn zoom"
            title={wide ? "Zoom in on this step" : "Show the whole model"}
            aria-label={wide ? "Zoom in on this step" : "Show the whole model"}
            onClick={() => setWide((w) => !w)}
          >
            <Icon name={wide ? "zoomIn" : "zoomOut"} />
          </button>
        )}
        {card ? (
          <Suspense
            fallback={
              <PartCard
                part={card}
                picture={undefined}
                view={exploded ? "kit" : focus ? "alone" : "step"}
                guideId={guide.id}
                step={step}
                uses={stepsUsing(guide, card)}
                modes={<ModeButtons names={card.pieces.flat()} modes={modes} set={setModes} />}
                onClose={closePart}
              />
            }
          >
            <WithThumbs
              key={`card-${guide.id}-${modelRetry}`}
              guideId={guide.id}
              render={(thumbs) => (
                <PartCard
                  part={card}
                  picture={thumbs.get(card.n)}
                  view={exploded ? "kit" : focus ? "alone" : "step"}
                  guideId={guide.id}
                  step={step}
                  uses={stepsUsing(guide, card)}
                  modes={<ModeButtons names={card.pieces.flat()} modes={modes} set={setModes} />}
                  onClose={closePart}
                />
              )}
            />
          </Suspense>
        ) : onBase ? (
          <div className="info" role="dialog" aria-label="Controllable base">
            <div className="info-head">
              <Icon name="chassis" size={28} />
              <div>
                <b>Controllable base</b>
              </div>
              <ModeButtons names={guide.base} modes={modes} set={setModes} />
              <button type="button" className="mini" title="Close (Esc)" aria-label="Close" onClick={closePart}>
                <Icon name="close" size={16} />
              </button>
            </div>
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
          <Suspense fallback={<PartBox {...makeTiles(EMPTY_THUMBS)} rows={rows} extras={extras} />}>
            <WithThumbs
              key={`box-${guide.id}-${modelRetry}`}
              guideId={guide.id}
              render={(thumbs) => <PartBox {...makeTiles(thumbs)} rows={rows} extras={extras} />}
            />
          </Suspense>
        </aside>
      ) : null}

      <footer className="stepbar">
        {panel || exploded ? null : (
          <Suspense
            fallback={<PartStrip {...makeTiles(EMPTY_THUMBS)} rows={stepParts(guide, step)} extras={stepExtras} />}
          >
            <WithThumbs
              key={`strip-${guide.id}-${modelRetry}`}
              guideId={guide.id}
              render={(thumbs) => (
                <PartStrip {...makeTiles(thumbs)} rows={stepParts(guide, step)} extras={stepExtras} />
              )}
            />
          </Suspense>
        )}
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
              {(exploded ? [] : stepGlue(guide, step)).map((k) => (
                <span key={k} className="glue" title={GLUE[k].hint} style={{ background: GLUE[k].color }}>
                  <Icon name="glue" size={18} /> {GLUE[k].label}
                </span>
              ))}
            </div>
            <p className="caption">{exploded ? `All ${pieces} pieces` : cur?.caption}</p>
          </div>
          <button type="button" className="btn round ghost" title="Replay (R)" onClick={() => setReplay((r) => r + 1)}>
            <Icon name="replay" size={22} />
          </button>
          {last ? (
            <a className="btn round primary" href="#/" title="Done: all guides" aria-label="Done: all guides">
              <Icon name="check" size={24} />
            </a>
          ) : (
            <button
              type="button"
              className="btn round primary"
              title="Next (→)"
              aria-label="Next"
              onClick={() => go(exploded ? step + 1 : step + 2)}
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
          disabled={focus !== null && !exploded}
          type="range"
          min={0}
          max={1}
          step={0.01}
          aria-label={exploded ? "How far apart" : "Position within the step"}
          value={props.at ?? 1}
          onChange={(e) => {
            const v = Number(e.currentTarget.valueAsNumber.toFixed(2));
            window.location.replace(
              exploded ? explodedHref(guide.id, v, focus?.n ?? null) : guideHref(guide.id, step + 1, v),
            );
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
            <span>Drag to orbit · scroll to zoom · right-drag to pan · click a part or its number to see it alone</span>
            <span>
              Links: <code>#/{guide.id}/3</code> step 3 · <code>#/{guide.id}/3/p2</code> part 2
            </span>
          </button>
        </div>
      ) : null}
    </div>
  );
}

type PartView = "step" | "alone" | "kit";

function PartCard(props: {
  readonly part: Part;
  readonly picture: string | undefined;
  readonly view: PartView;
  readonly guideId: string;
  readonly step: number;
  readonly uses: readonly number[];
  readonly modes: ReactElement;
  readonly onClose: () => void;
}): ReactElement {
  const { part, view, guideId, step, uses } = props;
  const home = uses.includes(step) ? step : (uses[0] ?? step);
  const views = [
    { id: "alone", icon: "zoomIn", label: "Part", href: partHref(guideId, step + 1, part.n) },
    { id: "kit", icon: "explode", label: "In the kit", href: explodedHref(guideId, null, part.n) },
    { id: "step", icon: "pin", label: `Step ${home + 1}`, href: guideHref(guideId, home + 1) },
  ] as const;
  return (
    <div className="info" role="dialog" aria-label={part.label}>
      <div className="info-head">
        {view === "alone" ? null : <img className="info-pic" src={props.picture} alt="" />}
        <div>
          <b>
            <span className="tile-n">{part.n}</span> {part.label}
          </b>
          <div className="note">
            <Icon name={CATEGORY[part.category].icon} size={14} /> {CATEGORY[part.category].label}
          </div>
          <div className="note">
            {sizeText(part)} <b>×{part.pieces.length}</b>
          </div>
          {part.pair ? <div className="note">One left, one right: the marked side faces out</div> : null}
        </div>
        <button type="button" className="mini" title="Close (Esc)" aria-label="Close" onClick={props.onClose}>
          <Icon name="close" size={16} />
        </button>
      </div>
      <nav className="views" aria-label="Look at this part">
        {views.map((v) => (
          <a key={v.id} href={v.href} aria-current={view === v.id ? "true" : undefined}>
            <Icon name={v.icon} size={18} /> {v.label}
          </a>
        ))}
      </nav>
      {uses.length > 1 || view !== "alone" ? (
        <div className="info-foot">
          <span className="chips">
            {(uses.length > 1 ? uses : []).map((i) => (
              <a
                key={i}
                className={`chip${i === step ? " on" : ""}`}
                href={guideHref(guideId, i + 1)}
                title={`Used in step ${i + 1}`}
              >
                {i + 1}
              </a>
            ))}
          </span>
          {view === "alone" ? null : props.modes}
        </div>
      ) : null}
    </div>
  );
}
