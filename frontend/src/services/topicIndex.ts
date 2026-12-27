/** Public, display-only taxonomy. Never an authority for learning eligibility. */
export type TopicLabels = Readonly<Record<string, string>>;
const EMPTY: TopicLabels = Object.freeze(Object.create(null));
const URL = "/content/topics.json";
let pending: Promise<TopicLabels> | undefined;

export function parseTopicIndex(raw: unknown): TopicLabels {
  if (!raw || typeof raw !== "object") throw Error("Invalid topic index");
  const index = raw as {schema?: unknown; kind?: unknown; count?: unknown; labels?: unknown};
  if (index.schema !== 1 || index.kind !== "canonical-topic-labels"
      || !Number.isInteger(index.count) || !index.labels || typeof index.labels !== "object"
      || Array.isArray(index.labels)) throw Error("Invalid topic index schema");
  const entries = Object.entries(index.labels);
  if (entries.length !== index.count || entries.length > 20000) throw Error("Invalid topic count");
  const labels: Record<string, string> = Object.create(null);
  for (const [id, value] of entries) {
    if (!/^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$/.test(id)
        || typeof value !== "string" || !value.trim() || value.length > 240) {
      throw Error("Invalid canonical topic");
    }
    labels[id] = value;
  }
  return Object.freeze(labels);
}

export function loadTopicLabels(): Promise<TopicLabels> {
  if (!pending) {
    pending = fetch(URL, {credentials: "omit", cache: "default"})
      .then(response => {
        if (!response.ok || !response.headers.get("content-type")?.includes("application/json")) {
          throw Error("Topic index unavailable");
        }
        return response.json();
      })
      .then(parseTopicIndex)
      .catch(() => {
        pending = undefined;
        return EMPTY;
      });
  }
  return pending;
}

export function displayTopic(skillId: string | undefined, title: string, labels: TopicLabels = EMPTY): string {
  if (!skillId) return title;
  const label = labels[skillId];
  if (label) return label;
  const last = skillId.split(".").pop()?.replaceAll("_", " ").trim();
  return last ? last[0].toUpperCase() + last.slice(1) : title;
}
