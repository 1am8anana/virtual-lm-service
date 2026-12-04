import { type Report, acrossThePlot, downThePlot, finishedRounds, marksOnTheSide, roundToMark, roundToShow, roundsToLabel, theBaselineIsKept } from "./report.ts";
import * as words from "./words.ts";

const HEIGHT = 80;
const ABOVE_A_POINT = 26;
const ABOVE_THE_LINE = 21;

function across(round: number, roundLimit: number): string {
  return `calc(20px + (100% - 40px) * ${acrossThePlot(round, roundLimit)})`;
}

function down(passed: number, total: number): number {
  return downThePlot(passed, total) * HEIGHT;
}

export function Chart({ report }: { report: Report }) {
  const total = report.challenges;
  const limit = report.round_limit;
  const finished = finishedRounds(report);
  const shown = finished.find((round) => round.number === roundToShow(report));
  const baselineKept = theBaselineIsKept(report);
  const kind = report.state === "ended" ? "kept" : "best";
  const marked = roundToMark(report);
  const line = finished.map((round) => `${acrossThePlot(round.number, limit) * 1000},${down(round.passed, total)}`).join(" ");

  return (
    <div class="chart">
      <p class="chart-title">{words.CHALLENGES_PASSED}</p>
      <div class="plot-row" role="img" aria-label={words.chartInWords(report)}>
        <div class="side">
          {marksOnTheSide(total).map((mark) => (
            <span style={{ top: `${down(mark, total)}px` }}>{mark}</span>
          ))}
        </div>
        <div class="plot" style={{ "--gaps": Math.max(1, limit - 1) }}>
          {marksOnTheSide(total).map((mark) => (
            <div class={`grid${mark === 0 ? " zero" : ""}`} style={{ top: `${down(mark, total)}px` }} />
          ))}
          {report.baseline && !baselineKept && <div class="baseline" style={{ top: `${down(report.baseline.passed, total)}px` }} />}
          <svg class="line" viewBox={`0 0 1000 ${HEIGHT}`} preserveAspectRatio="none">
            <polyline points={line} />
          </svg>
          {finished.map((round) => (
            <div
              class={`point${round === shown ? ` shown ${kind}` : ""}`}
              style={{ left: across(round.number, limit), top: `${down(round.passed, total)}px` }}
            />
          ))}
          {report.baseline && baselineKept && (
            <div class="baseline kept" style={{ top: `${down(report.baseline.passed, total)}px` }} />
          )}
          {shown && (
            <span
              class={`value ${kind}`}
              style={{ left: across(shown.number, limit), top: `${down(shown.passed, total) - ABOVE_A_POINT}px` }}
            >
              {shown.passed}
            </span>
          )}
          {report.baseline && baselineKept && (
            <span class="value kept at-the-end" style={{ top: `${down(report.baseline.passed, total) - ABOVE_THE_LINE}px` }}>
              {report.baseline.passed}
            </span>
          )}
        </div>
      </div>
      <div class="across-row" aria-hidden="true">
        <span class="across-title">{words.ROUND}</span>
        <div class="across">
          {roundsToLabel(limit).map((round) => (
            <span class={round === marked ? "now" : ""} style={{ left: across(round, limit) }}>
              {round}
            </span>
          ))}
        </div>
      </div>
      <div class="legend">
        {report.baseline && !baselineKept && (
          <span class="legend-item">
            <span class="dash-sample" />
            {words.baselineOf(report.baseline)}
          </span>
        )}
        {report.baseline && baselineKept && (
          <span class="legend-item shown">
            <span class="dash-sample kept" />
            {words.keptTheBaseline(report.baseline)}
          </span>
        )}
        {shown && (
          <span class="legend-item shown">
            <span class={`dot-sample ${kind}`} />
            {kind === "kept" ? words.kept(shown.number, shown.passed, total) : words.bestSoFar(shown.number, shown.passed, total)}
          </span>
        )}
      </div>
    </div>
  );
}
