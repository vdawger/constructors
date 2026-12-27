import { Component, type ErrorInfo, type ReactNode } from "react";
import { Icon } from "./icons.tsx";

type State = { readonly error: Error | null };

export class Boundary extends Component<{ readonly children: ReactNode }, State> {
  override state: State = { error: null };

  static getDerivedStateFromError(error: unknown): State {
    return { error: error instanceof Error ? error : new Error(String(error)) };
  }

  override componentDidCatch(error: Error, _info: ErrorInfo): void {
    document.body.dataset["error"] = error.message;
  }

  override render(): ReactNode {
    const { error } = this.state;
    if (!error) return this.props.children;
    return (
      <div className="failed" role="alert">
        <Icon name="close" size={40} />
        <p>{error.message}</p>
        <a className="btn" href="#/">
          <Icon name="grid" /> All guides
        </a>
      </div>
    );
  }
}
