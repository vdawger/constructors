import { Component, type ErrorInfo, type ReactNode } from "react";
import { Icon } from "./icons.tsx";

type Props = {
  readonly children: ReactNode;
  readonly variant?: "page" | "slot";
  readonly onRetry?: () => void;
};

type State = { readonly error: Error | null };

export class Boundary extends Component<Props, State> {
  override state: State = { error: null };

  static getDerivedStateFromError(error: unknown): State {
    return { error: error instanceof Error ? error : new Error(String(error)) };
  }

  override componentDidCatch(error: Error, _info: ErrorInfo): void {
    document.body.dataset["error"] = error.message;
  }

  private readonly retry = (): void => {
    this.setState({ error: null });
    this.props.onRetry?.();
  };

  override render(): ReactNode {
    const { error } = this.state;
    if (!error) return this.props.children;
    const isSlot = this.props.variant === "slot";
    return (
      <div className={isSlot ? "failed failed-slot" : "failed"} role="alert">
        <Icon name="close" size={isSlot ? 32 : 40} />
        <p className="failed-msg">
          {isSlot
            ? "3D preview couldn't load right now. You can still follow the written steps and parts list."
            : "We couldn't load this guide right now. Check your connection and try again."}
        </p>
        <p className="failed-detail">{error.message}</p>
        <div className="failed-actions">
          <button type="button" className="btn" onClick={this.retry}>
            Try again
          </button>
          {isSlot ? null : (
            <a className="btn" href="#/">
              <Icon name="grid" /> All guides
            </a>
          )}
        </div>
      </div>
    );
  }
}
