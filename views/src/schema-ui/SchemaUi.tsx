import { useEffect, useMemo, useRef, useState } from "preact/hooks";

import { isStillBeingNamed, problemOf } from "./checks.ts";
import { type Field, type Schema, type Side, countFields, fieldsOf, inThisOrder, isObject, newField, propertiesOf, same, sameFields, schemaOf } from "./fields.ts";
import { Notice } from "../shared/parts.tsx";
import { type Refused, isRefused, reasonOf } from "../shared/refusal.ts";
import type { Host, Proposed, ProposalState, Synced } from "./host.ts";
import * as notes from "./notes.ts";
import { ClearChallenges, FieldRow, Footer, JsonPreview, JsonRow, OneLine, OpenField, Skeleton, SmallButton, Summary, nearestWord } from "./parts.tsx";
import { ASKS_EVERY_SECONDS_IF_NOT_TOLD } from "../shared/settings.ts";
import { MANY_FIELDS_FROM, TYPING_PAUSE_MS } from "./settings.ts";
import { tagOf } from "./tags.ts";
import * as words from "./words.ts";

type Edits = Record<Side, Field[]>;
type Stage = "loading" | "open" | "saving" | "saved" | "replaced";

const SIDES: Side[] = ["request", "response"];

function isField(value: unknown): value is Field {
  return isObject(value) && typeof value.id === "string" && typeof value.name === "string" && Array.isArray(value.choices);
}

function readEdits(kept: unknown): Edits | null {
  if (!isObject(kept)) return null;
  const { request, response } = kept as Record<string, unknown>;
  if (!Array.isArray(request) || !Array.isArray(response)) return null;
  return request.every(isField) && response.every(isField) ? { request, response } : null;
}

function asTheOrderSays(handed: Proposed): Proposed {
  const proposal = {
    ...handed.proposal,
    request_schema: inThisOrder(handed.proposal.request_schema, handed.request_order),
    response_schema: inThisOrder(handed.proposal.response_schema, handed.response_order),
  };
  return { ...handed, proposal };
}

export function SchemaUi({ host }: { host: Host }) {
  const [proposed, setProposed] = useState<Proposed | null>(null);
  const [notProposed, setNotProposed] = useState<Refused | null>(null);
  const [stage, setStage] = useState<Stage>("loading");
  const [edits, setEdits] = useState<Edits>({ request: [], response: [] });
  const [openField, setOpenField] = useState<string | null>(null);
  const [jsonOn, setJsonOn] = useState(false);
  const [jsonSide, setJsonSide] = useState<Side>("request");
  const [agreed, setAgreed] = useState(false);
  const [nameBoxesLeft, setNameBoxesLeft] = useState<string[]>([]);
  const [refusal, setRefusal] = useState<string | null>(null);
  const [saved, setSaved] = useState("");
  const lastKept = useRef("");

  const proposal = proposed?.proposal;
  const asProposed = useMemo<Edits>(
    () => ({
      request: proposal ? fieldsOf(proposal.request_schema, "request") : [],
      response: proposal ? fieldsOf(proposal.response_schema, "response") : [],
    }),
    [proposal],
  );

  function schemasOf(now: Edits, from: Proposed): Record<Side, Schema> {
    return {
      request: schemaOf(now.request, from.proposal.request_schema, "request"),
      response: schemaOf(now.response, from.proposal.response_schema, "response"),
    };
  }

  function follow(state: ProposalState, now: Edits, from: Proposed) {
    if (state === "replaced") setStage("replaced");
    if (state === "saved") {
      const schemas = schemasOf(now, from);
      setSaved(words.savedLine("drafted", countFields(schemas.request), countFields(schemas.response)));
      setStage("saved");
    }
  }

  async function arrive(handed: Proposed | Refused) {
    if (isRefused(handed)) {
      setNotProposed(handed);
      return;
    }
    const answer = asTheOrderSays(handed);
    let state = answer.proposal.state;
    let kept = answer.proposal.unsaved_edits;
    try {
      const synced = await host.syncProposal(answer.proposal.id, null);
      if (!isRefused(synced)) {
        state = synced.state;
        kept = synced.unsaved_edits;
      }
    } catch {
      state = answer.proposal.state;
    }
    const restored = readEdits(kept);
    const start = restored ?? {
      request: fieldsOf(answer.proposal.request_schema, "request"),
      response: fieldsOf(answer.proposal.response_schema, "response"),
    };
    lastKept.current = JSON.stringify(start);
    setProposed(answer);
    setEdits(start);
    setNameBoxesLeft([...start.request, ...start.response].map((field) => field.id));
    setStage("open");
    follow(state, start, answer);
  }

  useEffect(() => host.whenWriteSpecAnswers(arrive), []);

  useEffect(() => {
    if (stage !== "open" || !proposed) return;
    const text = JSON.stringify(edits);
    if (text === lastKept.current) return;
    const timer = setTimeout(() => {
      lastKept.current = text;
      keep(edits, proposed);
    }, TYPING_PAUSE_MS);
    return () => clearTimeout(timer);
  }, [edits, stage, proposed]);

  useEffect(() => {
    if (stage !== "open" || !proposed) return;
    const seconds = proposed.ask_every_seconds ?? ASKS_EVERY_SECONDS_IF_NOT_TOLD;
    const timer = setInterval(() => ask(null, edits, proposed), seconds * 1000);
    return () => clearInterval(timer);
  }, [edits, stage, proposed]);

  async function ask(unsavedEdits: Edits | null, now: Edits, from: Proposed): Promise<Synced | null> {
    try {
      const synced = await host.syncProposal(from.proposal.id, unsavedEdits);
      if (isRefused(synced)) return null;
      follow(synced.state, now, from);
      return synced;
    } catch {
      return null;
    }
  }

  async function keep(now: Edits, from: Proposed) {
    const synced = await ask(now, now, from);
    if (synced === null || synced.state !== "open") return;
    const name = from.proposal.service_name;
    const untouched = sameFields(now.request, asProposed.request) && sameFields(now.response, asProposed.response);
    const schemas = schemasOf(now, from);
    const note = untouched ? notes.aboutNoUnsavedEdits(name) : notes.aboutUnsavedEdits(name, schemas.request, schemas.response);
    host.tellClaude(note).catch(() => undefined);
  }

  if (notProposed) {
    return (
      <Notice kind="refused" icon="problem-large" title={words.NOT_PROPOSED}>
        <p>{reasonOf(notProposed)}</p>
      </Notice>
    );
  }
  if (!proposed || !proposal || stage === "loading") return <Skeleton />;

  const name = proposal.service_name;
  if (stage === "saved") return <OneLine tone="success" badge={words.SAVED} name={name} rest={saved} />;
  if (stage === "replaced") {
    return <OneLine tone="plain" badge={words.REPLACED} name={name} rest={words.A_NEWER_PROPOSAL_IS_BELOW} />;
  }

  const savedSpec = proposed.saved_spec;
  const schemas = schemasOf(edits, proposed);
  const changesTheSpec =
    savedSpec !== null && (!same(schemas.request, savedSpec.request_schema) || !same(schemas.response, savedSpec.response_schema));
  const mustAgree = proposed.challenges > 0 && changesTheSpec;
  const frozen = stage === "saving";
  const manyFields = SIDES.some((side) => edits[side].length >= MANY_FIELDS_FROM);

  const everyField = SIDES.flatMap((side) => edits[side].map((field) => ({ side, field })));
  const beingNamed = everyField.filter(({ field }) => isStillBeingNamed(field, nameBoxesLeft));
  const problems = new Map<string, string>();
  for (const { side, field } of everyField) {
    const problem = problemOf(field, edits[side], side);
    if (problem !== null && !isStillBeingNamed(field, nameBoxesLeft)) problems.set(field.id, problem);
  }
  const cannotSave = problems.size > 0 || beingNamed.length > 0 || (mustAgree && !agreed);

  function hint(): string {
    if (jsonOn) return words.HINT_JSON;
    if (problems.size > 0) return words.HINT_FIX;
    if (beingNamed.length > 0) return words.HINT_NAME;
    return words.HINT_EDIT;
  }

  function change(side: Side, id: string, changes: Partial<Field>) {
    setEdits((now) => ({ ...now, [side]: now[side].map((field) => (field.id === id ? { ...field, ...changes } : field)) }));
  }

  function remove(side: Side, id: string) {
    setEdits((now) => ({ ...now, [side]: now[side].filter((field) => field.id !== id) }));
    setOpenField(null);
  }

  function add(side: Side) {
    const field = newField(`added-${Date.now().toString(36)}`);
    setEdits((now) => ({ ...now, [side]: [...now[side], field] }));
    setOpenField(field.id);
  }

  async function save(from: Proposed) {
    setStage("saving");
    setOpenField(null);
    setRefusal(null);
    try {
      const answer = await host.saveSchema({
        proposal_id: from.proposal.id,
        request_schema: schemas.request,
        response_schema: schemas.response,
        request_order: Object.keys(propertiesOf(schemas.request)),
        response_order: Object.keys(propertiesOf(schemas.response)),
        clear_challenges: mustAgree && agreed,
      });
      if (isRefused(answer)) {
        setRefusal(reasonOf(answer));
        setStage("open");
        host.tellClaude(notes.aboutTheRefusal(name, reasonOf(answer))).catch(() => undefined);
        ask(null, edits, from);
        return;
      }
      setSaved(words.savedLine(answer.status, answer.request_fields, answer.response_fields));
      setStage("saved");
      await host.tellClaude(notes.aboutTheSave(answer, schemas.request, schemas.response)).catch(() => undefined);
      await host.postIntoTheChat(words.iSaved(name)).catch(() => undefined);
    } catch {
      setRefusal(words.NOT_REACHED);
      setStage("open");
    }
  }

  function typeWord(side: Side, field: Field): string {
    if (field.type !== null) return field.type;
    const schema = side === "request" ? proposal!.request_schema : proposal!.response_schema;
    return nearestWord(field.origin === null ? undefined : propertiesOf(schema)[field.origin]);
  }

  function section(side: Side) {
    const fields = edits[side];
    const proposedSchema = side === "request" ? proposal!.request_schema : proposal!.response_schema;
    const savedSchema = savedSpec === null ? null : side === "request" ? savedSpec.request_schema : savedSpec.response_schema;
    return (
      <section class="section">
        <div class="section-header">
          <h2>{words.SECTION[side].title}</h2>
          <span>{words.SECTION[side].about}</span>
        </div>
        {fields.map((field) => [
          <FieldRow
            key={field.id}
            field={field}
            typeWord={typeWord(side, field)}
            tag={tagOf(field, asProposed[side], proposedSchema, savedSchema)}
            problem={problems.get(field.id) ?? null}
            open={openField === field.id}
            short={manyFields}
            frozen={frozen}
            onToggle={() => setOpenField(openField === field.id ? null : field.id)}
          />,
          openField === field.id && (
            <OpenField
              key={`${field.id}-open`}
              field={field}
              onChange={(changes) => change(side, field.id, changes)}
              onNameBoxLeft={() => setNameBoxesLeft((left) => [...left, field.id])}
              onRemove={() => remove(side, field.id)}
            />
          ),
        ])}
        <div class="add-field">
          <SmallButton icon="add" disabled={frozen} onClick={() => add(side)}>
            {words.ADD_FIELD}
          </SmallButton>
        </div>
      </section>
    );
  }

  return (
    <div class="schema-ui">
      <Summary
        kind={savedSpec === null ? words.NEW_SERVICE : words.CHANGE_TO_A_DRAFT}
        name={name}
        description={proposal.description}
        badge={frozen ? words.SAVING : words.NOT_SAVED_YET}
      />
      <JsonRow
        on={jsonOn}
        disabled={frozen}
        onChange={(on) => {
          setJsonOn(on);
          setOpenField(null);
        }}
      />
      {jsonOn ? <JsonPreview schemas={schemas} side={jsonSide} onSide={setJsonSide} /> : SIDES.map(section)}
      {mustAgree && <ClearChallenges challenges={proposed.challenges} agreed={agreed} disabled={frozen} onAgree={setAgreed} />}
      {refusal !== null && (
        <Notice kind="refused" icon="problem-large" title={words.NOT_SAVED}>
          <p>{refusal}</p>
        </Notice>
      )}
      <Footer
        hint={hint()}
        button={frozen ? words.SAVING : words.SAVE_SCHEMA}
        disabled={frozen || cannotSave}
        onSave={() => save(proposed)}
      />
    </div>
  );
}
