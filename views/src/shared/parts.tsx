import type { ComponentChildren } from "preact";

export type Tone = "info" | "success" | "plain" | "warning" | "danger";

export function Icon({ shape, small }: { shape: string; small?: boolean }) {
  return <span class={`icon icon-${shape}${small ? " small" : ""}`} aria-hidden="true" />;
}

export function Badge({ tone, children }: { tone: Tone; children: ComponentChildren }) {
  return <span class={`badge ${tone}`}>{children}</span>;
}

export function Notice(props: { kind: "warning" | "refused" | "success"; icon: string; title: string; children?: ComponentChildren }) {
  return (
    <div class="notice-space">
      <div class={`notice ${props.kind}`} role={props.kind === "refused" ? "alert" : undefined}>
        <Icon shape={props.icon} />
        <div class="notice-text">
          <p class="notice-title">{props.title}</p>
          {props.children}
        </div>
      </div>
    </div>
  );
}
