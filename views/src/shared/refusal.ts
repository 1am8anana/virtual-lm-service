export type Refused = {
  refused: true;
  check: string;
  what: string;
  why: string;
  next_step: string;
};

export function isRefused(answer: object): answer is Refused {
  return "refused" in answer;
}

export function reasonOf(refused: Refused): string {
  return `${refused.what} ${refused.why} ${refused.next_step}`;
}
