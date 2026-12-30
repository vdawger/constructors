import type { ReactElement } from "react";
import { CATEGORY } from "../actions.ts";
import type { Part } from "../format.ts";
import type { Thumbs } from "../lib/thumbs.ts";
import { CATEGORIES, type PartRow, sizeText } from "../parts.ts";
import { Icon } from "./icons.tsx";
import type { Mode } from "./Viewer.tsx";

const MODES: readonly { mode: Mode; icon: "eye" | "ghost" | "hide"; label: string }[] = [
  { mode: "show", icon: "eye", label: "Show" },
  { mode: "ghost", icon: "ghost", label: "See through" },
  { mode: "hide", icon: "hide", label: "Hide" },
];

export function ModeButtons(props: {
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
          onClick={() => props.set(props.names, m.mode)}
        >
          <Icon name={m.icon} size={16} />
        </button>
      ))}
    </span>
  );
}

type TileProps = {
  readonly thumbs: Thumbs;
  readonly href: (part: Part) => string;
  readonly current: Part | null;
  readonly onHover: (names: readonly string[]) => void;
};

function Tile({ row, thumbs, href, current, onHover }: TileProps & { readonly row: PartRow }): ReactElement {
  const { part, count } = row;
  return (
    <a
      className={`tile${current?.n === part.n ? " on" : ""}`}
      href={href(part)}
      data-part={part.n}
      title={`Part ${part.n}: ${part.label}`}
      onPointerEnter={() => onHover(part.pieces.flat())}
      onPointerLeave={() => onHover([])}
    >
      {(() => {
        const src = thumbs.get(part.n);
        return (
          <span className={src ? "tile-pic" : "tile-pic drawn"}>
            {src ? <img src={src} alt="" draggable={false} /> : <Icon name={CATEGORY[part.category].icon} size={36} />}
            <b className="tile-n">{part.n}</b>
            <b className="qty">×{count}</b>
          </span>
        );
      })()}
      <span className="tile-label">{part.label}</span>
      <span className="tile-size">{sizeText(part)}</span>
    </a>
  );
}

type BoxProps = TileProps & { readonly rows: readonly PartRow[]; readonly extras: readonly string[] };

function Extra({ name }: { readonly name: string }): ReactElement {
  return (
    <div className="tile">
      <span className="tile-pic drawn">
        <Icon name="band" size={64} />
        <b className="qty">×1</b>
      </span>
      <span className="tile-label">{name}</span>
    </div>
  );
}

export function PartStrip(props: BoxProps): ReactElement | null {
  if (!props.rows.length && !props.extras.length) return null;
  return (
    <section className="strip" aria-label="Parts for this step">
      {props.rows.map((row) => (
        <Tile key={row.part.n} {...props} row={row} />
      ))}
      {props.extras.map((name) => (
        <Extra key={name} name={name} />
      ))}
    </section>
  );
}

export function PartBox(props: BoxProps): ReactElement {
  if (!props.rows.length && !props.extras.length) {
    return (
      <p className="empty">
        <Icon name="check" /> No new parts
      </p>
    );
  }
  return (
    <>
      {CATEGORIES.map((c) => {
        const rows = props.rows.filter((r) => r.part.category === c);
        const extras = c === "hardware" ? props.extras : [];
        return rows.length || extras.length ? (
          <section key={c} className="box">
            <h2>
              <Icon name={CATEGORY[c].icon} size={16} /> {CATEGORY[c].label}
            </h2>
            <div className="tiles">
              {rows.map((row) => (
                <Tile key={row.part.n} {...props} row={row} />
              ))}
              {extras.map((name) => (
                <Extra key={name} name={name} />
              ))}
            </div>
          </section>
        ) : null;
      })}
    </>
  );
}
