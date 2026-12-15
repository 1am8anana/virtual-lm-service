import { useEffect, useRef, useState } from "preact/hooks";

import { Badge, Icon, Notice, type Tone } from "../shared/parts.tsx";
import { type Refused, isRefused, reasonOf } from "../shared/refusal.ts";
import { ASKS_EVERY_SECONDS_IF_NOT_TOLD } from "../shared/settings.ts";
import { Chart } from "./Chart.tsx";
import type { Host } from "./host.ts";
import * as notes from "./notes.ts";
import { type Ending, type Report, STEPS_IN_A_ROUND, type WhyReplaced, hasAChart, isReplaced } from "./report.ts";
import * as words from "./words.ts";

const ENDING_TONE: Record<Ending, Tone> = {
  all_passed: "success",
  nothing_to_do: "success",
  round_limit_reached: "warning",
  no_improvement: "warning",
  stopped: "warning",
  failed: "danger",
};

const OUTCOME_BOX: Record<Ending, { kind: "success" | "warning" | "refused"; icon: string }> = {
  all_passed: { kind: "success", icon: "check-circle" },
  nothing_to_do: { kind: "success", icon: "check-circle" },
  round_limit_reached: { kind: "warning", icon: "warning" },
  no_improvement: { kind: "warning", icon: "warning" },
  stopped: { kind: "warning", icon: "warning" },
  failed: { kind: "refused", icon: "problem-large" },
};

function badgeOf(report: Report, replaced: boolean): { tone: Tone; word: string } {
  if (replaced) return { tone: "plain", word: words.REPLACED };
  if (report.ending !== null) return { tone: ENDING_TONE[report.ending], word: words.ENDING_BADGE[report.ending] };
  if (report.state === "waiting") return { tone: "plain", word: words.WAITING };
  return { tone: "info", word: words.RUNNING };
}

function Summary({ report, replaced }: { report: Report; replaced: boolean }) {
  const badge = badgeOf(report, replaced);
  return (
    <div class="summary">
      <div class="summary-top">
        <p class="kind">{words.PROMPT_STEERING}</p>
        <Badge tone={badge.tone}>{badge.word}</Badge>
        <p class="service-name">{report.name}</p>
      </div>
      <p class="description">{words.settings(report)}</p>
    </div>
  );
}

function Progress({ report }: { report: Report }) {
  const { phase, step, batches_total } = report.now;
  const judging = batches_total > 0 && <p class="small-line">{words.reviewers(report)}</p>;
  if (phase === "in_a_round" && step !== null) {
    return (
      <div class="progress">
        <h2>{words.roundOf(report)}</h2>
        <p>{words.stepOf(step)}</p>
        <div class="steps" role="img" aria-label={words.stepOf(step)}>
          {Array.from({ length: STEPS_IN_A_ROUND }, (_, index) => (
            <span class={index < step ? "done" : ""} />
          ))}
        </div>
        {step === 4 && judging}
      </div>
    );
  }
  if (phase === "waiting") {
    return (
      <div class="progress">
        <h2>{words.WAITING_FOR_THE_WORKER}</h2>
        <p>{words.THE_WORKER_IS_BUSY}</p>
      </div>
    );
  }
  return (
    <div class="progress">
      <h2>{words.BEFORE_ROUND_1}</h2>
      <p>{phase === "writing_the_review_standard" ? words.WRITING_THE_REVIEW_STANDARD : words.CHECKING_THE_CURRENT_INSTRUCTION}</p>
      {judging}
    </div>
  );
}

function Outcome({ report, ending }: { report: Report; ending: Ending }) {
  const outcome = words.outcome(report);
  return (
    <Notice kind={OUTCOME_BOX[ending].kind} icon={OUTCOME_BOX[ending].icon} title={outcome.title}>
      <p>{outcome.text}</p>
    </Notice>
  );
}

function resultsTitle(report: Report): string {
  if (report.ending === "failed" || report.ending === "stopped") return words.RESULTS_BEFORE_IT_STOPPED;
  return report.state === "ended" ? words.RESULTS : words.RESULTS_SO_FAR;
}

function Results({ report }: { report: Report }) {
  return (
    <section class="results">
      <h2>{resultsTitle(report)}</h2>
      {hasAChart(report) ? <Chart report={report} /> : <p class="results-sentence">{words.resultsInASentence(report)}</p>}
      {report.challenges_the_standard_did_not_cover > 0 && <p class="note">{words.notCovered(report)}</p>}
    </section>
  );
}

function hintOf(report: Report): string {
  if (report.ending === "nothing_to_do") return words.HINT_NOTHING_TO_DO;
  if (report.state === "ended") return words.HINT_ENDED;
  return report.state === "waiting" ? words.HINT_WAITING : words.HINT_RUNNING;
}

function Skeleton() {
  const bar = (width: string, height: number, shape = "") => <span class={`bar ${shape}`} style={{ width, height: `${height}px` }} />;
  return (
    <div class="skeleton" role="status" aria-label="Loading">
      <div class="skeleton-summary">
        <div class="skeleton-top">
          <span class="skeleton-identity">
            {bar("96px", 12)}
            {bar("240px", 18)}
          </span>
          {bar("72px", 20, "round")}
        </div>
        {bar("340px", 14)}
      </div>
      <div class="skeleton-progress">
        {bar("110px", 18)}
        {bar("300px", 14)}
        <div class="steps">{Array.from({ length: STEPS_IN_A_ROUND }, () => <span class="bar" />)}</div>
      </div>
      <div class="skeleton-results">
        {bar("96px", 14)}
        {bar("100%", 96, "button")}
        {bar("280px", 12)}
      </div>
      <div class="skeleton-footer">{bar("380px", 12)}</div>
    </div>
  );
}

export function SteeringProgress({ host }: { host: Host }) {
  const [report, setReport] = useState<Report | null>(null);
  const [replaced, setReplaced] = useState<WhyReplaced | null>(null);
  const [notStarted, setNotStarted] = useState<Refused | null>(null);
  const [tornDown, setTornDown] = useState(false);
  const told = useRef(false);
  const asksEvery = useRef(ASKS_EVERY_SECONDS_IF_NOT_TOLD);

  async function poll(runId: number, name: string) {
    try {
      const polled = await host.pollSteering(runId, name);
      if (isRefused(polled)) return;
      if (isReplaced(polled)) {
        setReplaced(polled.replaced_because);
        return;
      }
      setReport(polled);
      if (polled.state === "ended" && !told.current) {
        told.current = true;
        host.tellClaude(notes.aboutTheEnding(polled)).catch(() => undefined);
      }
    } catch {
      return;
    }
  }

  useEffect(() => {
    host.whenTornDown(() => setTornDown(true));
    host.whenSteeringAnswers((answer) => {
      if (isRefused(answer)) {
        setNotStarted(answer);
        return;
      }
      asksEvery.current = answer.ask_every_seconds ?? ASKS_EVERY_SECONDS_IF_NOT_TOLD;
      setReport(answer);
      poll(answer.run_id, answer.name);
    });
  }, []);

  const follows = report !== null && report.state !== "ended" && replaced === null && !tornDown;
  useEffect(() => {
    if (!follows || report === null) return;
    const timer = setInterval(() => poll(report.run_id, report.name), asksEvery.current * 1000);
    return () => clearInterval(timer);
  }, [follows, report?.run_id]);

  if (notStarted) {
    return (
      <Notice kind="refused" icon="problem-large" title={words.NOT_STARTED}>
        <p>{reasonOf(notStarted)}</p>
      </Notice>
    );
  }
  if (report === null) return <Skeleton />;

  const content = (
    <>
      <Summary report={report} replaced={replaced !== null} />
      {report.ending === null ? <Progress report={report} /> : <Outcome report={report} ending={report.ending} />}
      <Results report={report} />
    </>
  );

  if (replaced !== null) {
    return (
      <div class="steering-progress">
        <div class="replaced-notice">
          <Icon shape="info" />
          <p>{words.NO_LONGER_UPDATES[replaced]}</p>
        </div>
        <div class="dimmed">{content}</div>
        <div class="footer quiet">
          <p class="hint">{words.HINT_REPLACED[replaced]}</p>
        </div>
      </div>
    );
  }

  return (
    <div class="steering-progress">
      {content}
      <div class={`footer${report.state === "ended" ? "" : " quiet"}`}>
        <p class="hint">{hintOf(report)}</p>
        {report.state === "ended" && (
          <button type="button" class="explain" onClick={() => host.postIntoTheChat(words.explainThisResult(report.name)).catch(() => undefined)}>
            {words.EXPLAIN_THIS_RESULT}
          </button>
        )}
      </div>
    </div>
  );
}
