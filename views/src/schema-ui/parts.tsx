import type { ComponentChildren } from "preact";
import { useEffect, useLayoutEffect, useRef, useState } from "preact/hooks";

import { type Field, type FieldType, type Json, type Schema, type Side, TYPES, isObject, nameOf } from "./fields.ts";
import { jsonText } from "./json_text.ts";
import type { Tag } from "./tags.ts";
import * as words from "./words.ts";

export type Tone = "info" | "success" | "plain";

const NEAREST_WORD: Record<string, string> = {
  string: "Text",
  integer: "Whole number",
  number: "Decimal number",
  boolean: "Yes/No",
  array: "List",
  object: "Group",
};

export function nearestWord(property: Json | undefined): string {
  const type = isObject(property) && typeof property.type === "string" ? property.type : "";
  return NEAREST_WORD[type] ?? "Other";
}

export function Icon({ shape, small }: { shape: string; small?: boolean }) {
  return <span class={`icon icon-${shape}${small ? " small" : ""}`} aria-hidden="true" />;
}

export function Badge({ tone, children }: { tone: Tone; children: ComponentChildren }) {
  return <span class={`badge ${tone}`}>{children}</span>;
}

export function Switch(props: { on: boolean; label: string; disabled?: boolean; onChange: (on: boolean) => void }) {
  return (
    <button
      type="button"
      class="switch"
      role="switch"
      aria-checked={props.on}
      aria-label={props.label}
      disabled={props.disabled}
      onClick={() => props.onChange(!props.on)}
    >
      <span class="knob" />
    </button>
  );
}

export function SmallButton(props: { icon?: string; disabled?: boolean; onClick: () => void; children: ComponentChildren }) {
  return (
    <button type="button" class="small-button" disabled={props.disabled} onClick={props.onClick}>
      {props.icon && <Icon shape={props.icon} />}
      {props.children}
    </button>
  );
}

export function Summary(props: { kind: string; name: string; description: string; badge: string }) {
  return (
    <div class="summary">
      <div class="summary-top">
        <p class="kind">{props.kind}</p>
        <Badge tone="info">{props.badge}</Badge>
        <p class="service-name">{props.name}</p>
      </div>
      {props.description !== "" && <p class="description">{props.description}</p>}
    </div>
  );
}

export function JsonRow(props: { on: boolean; disabled: boolean; onChange: (on: boolean) => void }) {
  return (
    <div class="json-row">
      <div class="json-row-label">
        <span>{words.JSON_PREVIEW}</span>
        <span class="read-only">{words.READ_ONLY}</span>
      </div>
      <Switch on={props.on} label={words.JSON_PREVIEW} disabled={props.disabled} onChange={props.onChange} />
    </div>
  );
}

export function FieldRow(props: {
  field: Field;
  typeWord: string;
  tag: Tag | null;
  problem: string | null;
  open: boolean;
  short: boolean;
  frozen: boolean;
  onToggle: () => void;
}) {
  const { field } = props;
  const name = nameOf(field);
  const canOpen = field.type !== null;
  const details = !props.open && !props.short;
  return (
    <div class={`field${canOpen && !props.frozen ? " can-open" : ""}`} onClick={canOpen && !props.frozen ? props.onToggle : undefined}>
      <div class="field-name-column">
        <p class={`field-name${name === "" ? " unnamed" : ""}`}>{name === "" ? words.NEW_FIELD : name}</p>
        {props.tag && <span class="tag">{props.tag}</span>}
      </div>
      <div class="field-details">
        <div class="type-line">
          <span class="type">{props.typeWord}</span>
          {details && field.type === "Choice" && field.choices.map((choice) => <span class="chip">{choice}</span>)}
        </div>
        {details && field.description !== "" && <p class="field-description">{field.description}</p>}
        {field.type === null && <p class="field-note">{words.ASK_CLAUDE_TO_CHANGE_IT}</p>}
        {props.problem && (
          <p class="problem">
            <Icon shape="problem" small />
            <span>{props.problem}</span>
          </p>
        )}
      </div>
      <div class="field-meta">
        <span class="required">{field.required ? words.REQUIRED : words.OPTIONAL}</span>
        {canOpen && (
          <button
            type="button"
            class="open-control"
            aria-expanded={props.open}
            aria-label={`${props.open ? "Close" : "Open"} ${name === "" ? words.NEW_FIELD : name}`}
            disabled={props.frozen}
          >
            <Icon shape={props.open ? "caret-up" : "caret-down"} />
          </button>
        )}
      </div>
    </div>
  );
}

export function OpenField(props: {
  field: Field;
  onChange: (changes: Partial<Field>) => void;
  onNameBoxLeft: () => void;
  onRemove: () => void;
}) {
  const { field, onChange } = props;
  const nameBox = useRef<HTMLInputElement>(null);
  const [choice, setChoice] = useState("");

  useEffect(() => {
    if (field.origin === null && field.name === "") nameBox.current?.focus();
  }, []);

  function addChoice() {
    const typed = choice.trim();
    if (typed !== "" && !field.choices.includes(typed)) onChange({ choices: [...field.choices, typed] });
    setChoice("");
  }

  return (
    <div class="edit-field">
      <div class="panel">
        <label class="line">
          <span class="label">{words.NAME}</span>
          <input
            ref={nameBox}
            class="box name-box"
            placeholder={words.FIELD_NAME}
            value={field.name}
            onInput={(event) => onChange({ name: event.currentTarget.value })}
            onBlur={() => {
              onChange({ name: field.name.trim() });
              props.onNameBoxLeft();
            }}
          />
        </label>
        <label class="line">
          <span class="label">{words.DESCRIPTION}</span>
          <input
            class="box"
            placeholder={words.WHAT_THIS_FIELD_HOLDS}
            value={field.description}
            onInput={(event) => onChange({ description: event.currentTarget.value })}
          />
        </label>
        <div class="line top">
          <span class="label" id={`type-of-${field.id}`}>
            {words.TYPE}
          </span>
          <div class="options" role="radiogroup" aria-labelledby={`type-of-${field.id}`}>
            {TYPES.map((type: FieldType) => (
              <button
                type="button"
                role="radio"
                class="option"
                aria-checked={field.type === type}
                onClick={() => onChange({ type })}
              >
                {type}
              </button>
            ))}
          </div>
        </div>
        {field.type === "Choice" && (
          <div class="line top">
            <span class="label choices-label">{words.CHOICES}</span>
            <div class="choices-editor">
              {field.choices.length > 0 && (
                <div class="choice-list">
                  {field.choices.map((item) => (
                    <span class="choice">
                      {item}
                      <button
                        type="button"
                        class="remove-choice"
                        aria-label={`Remove ${item}`}
                        onClick={() => onChange({ choices: field.choices.filter((other) => other !== item) })}
                      >
                        <Icon shape="x" />
                      </button>
                    </span>
                  ))}
                </div>
              )}
              <div class="add-a-choice">
                <input
                  class="box choice-box"
                  placeholder={words.TYPE_A_CHOICE}
                  aria-label={words.TYPE_A_CHOICE}
                  value={choice}
                  onInput={(event) => setChoice(event.currentTarget.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter") addChoice();
                  }}
                />
                <SmallButton onClick={addChoice}>{words.ADD}</SmallButton>
              </div>
            </div>
          </div>
        )}
        <div class="required-and-remove">
          <div class="required-line">
            <span class="label">{words.REQUIRED}</span>
            <Switch on={field.required} label={words.REQUIRED} onChange={(required) => onChange({ required })} />
          </div>
          <SmallButton icon="trash" onClick={props.onRemove}>
            {words.REMOVE_FIELD}
          </SmallButton>
        </div>
        <p class="panel-hint">{words.FOR_ANYTHING_ELSE}</p>
      </div>
    </div>
  );
}

export function JsonPreview(props: { schemas: Record<Side, Schema>; side: Side; onSide: (side: Side) => void }) {
  const block = useRef<HTMLPreElement>(null);
  const ruler = useRef<HTMLSpanElement>(null);
  const [room, setRoom] = useState(0);

  useLayoutEffect(() => {
    function measure() {
      if (block.current === null || ruler.current === null) return;
      const style = getComputedStyle(block.current);
      const width = block.current.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
      const oneCharacter = ruler.current.getBoundingClientRect().width / 10;
      setRoom(oneCharacter > 0 ? Math.floor(width / oneCharacter) : 0);
    }
    measure();
    const observer = new ResizeObserver(measure);
    if (block.current !== null) observer.observe(block.current);
    return () => observer.disconnect();
  }, []);

  return (
    <div class="json">
      <div class="segments" role="radiogroup" aria-label={words.JSON_PREVIEW}>
        {(["request", "response"] as Side[]).map((side) => (
          <button type="button" role="radio" class="segment" aria-checked={props.side === side} onClick={() => props.onSide(side)}>
            {words.SECTION[side].title}
          </button>
        ))}
      </div>
      <pre class="code" ref={block}>
        <span class="ruler" ref={ruler} aria-hidden="true">
          0000000000
        </span>
        {jsonText(props.schemas[props.side], room)}
      </pre>
    </div>
  );
}

export function ClearChallenges(props: { challenges: number; agreed: boolean; disabled: boolean; onAgree: (agreed: boolean) => void }) {
  return (
    <div class="notice-space">
      <div class="notice warning">
        <Icon shape="warning" />
        <div class="notice-text">
          <p class="notice-title">{words.savingWillClear(props.challenges)}</p>
          <p>{words.writtenForTheOldRequest(props.challenges)}</p>
          <label class="agree">
            <input
              type="checkbox"
              checked={props.agreed}
              disabled={props.disabled}
              onChange={(event) => props.onAgree(event.currentTarget.checked)}
            />
            <span>{words.clearThem(props.challenges)}</span>
          </label>
        </div>
      </div>
    </div>
  );
}

export function Refusal({ title, reason }: { title: string; reason: string }) {
  return (
    <div class="notice-space">
      <div class="notice refused" role="alert">
        <Icon shape="problem-large" />
        <div class="notice-text">
          <p class="notice-title">{title}</p>
          <p>{reason}</p>
        </div>
      </div>
    </div>
  );
}

export function Footer(props: { hint: string; button: string; disabled: boolean; onSave: () => void }) {
  return (
    <div class="footer">
      <p class="hint">{props.hint}</p>
      <button type="button" class="save" disabled={props.disabled} onClick={props.onSave}>
        {props.button}
      </button>
    </div>
  );
}

export function OneLine(props: { tone: Tone; badge: string; name: string; rest: string }) {
  return (
    <div class="one-line">
      <Badge tone={props.tone}>{props.badge}</Badge>
      <span class="one-line-name">{props.name}</span>
      <span class="one-line-rest">{props.rest}</span>
    </div>
  );
}

function Bar({ width, height, shape }: { width: number; height: number; shape?: string }) {
  return <span class={`bar ${shape ?? ""}`} style={{ width: `${width}px`, height: `${height}px` }} />;
}

function SkeletonSection({ rows }: { rows: [number, number][] }) {
  return (
    <div class="skeleton-section">
      <div class="skeleton-header">
        <Bar width={72} height={14} />
      </div>
      {rows.map(([name, description]) => (
        <div class="skeleton-row">
          <div class="skeleton-left">
            <span class="skeleton-name">
              <Bar width={name} height={14} />
            </span>
            <span class="skeleton-details">
              <Bar width={64} height={14} />
              <Bar width={description} height={12} />
            </span>
          </div>
          <Bar width={56} height={12} />
        </div>
      ))}
    </div>
  );
}

export function Skeleton() {
  const rows: [number, number][] = [
    [84, 180],
    [107, 217],
  ];
  return (
    <div class="skeleton" role="status" aria-label="Loading">
      <div class="skeleton-summary">
        <div class="skeleton-top">
          <span class="skeleton-identity">
            <Bar width={72} height={12} />
            <Bar width={220} height={18} />
          </span>
          <Bar width={96} height={20} shape="round" />
        </div>
        <Bar width={620} height={14} />
        <Bar width={380} height={14} />
      </div>
      <div class="skeleton-json-row">
        <Bar width={96} height={14} />
      </div>
      <SkeletonSection rows={rows} />
      <SkeletonSection rows={rows} />
      <div class="skeleton-footer">
        <Bar width={260} height={12} />
        <Bar width={124} height={36} shape="button" />
      </div>
    </div>
  );
}
