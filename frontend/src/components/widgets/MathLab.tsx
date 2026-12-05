import { useState, useCallback } from "react";
import EquationBalance from "@/components/visual-primitives/EquationBalance";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

interface MathLabProps {
  skillId?: string;
  onComplete?: (correct: boolean) => void;
}

export function MathLab({
  skillId = "aptitude.percentage_fundamentals",
  onComplete,
}: MathLabProps) {
  const [topic, setTopic] = useState<"percentages" | "successive" | "ratio">("percentages");
  const [leftValue, setLeftValue] = useState<number>(50);
  const [rightValue, setRightValue] = useState<number>(50);
  const [leftLabel, setLeftLabel] = useState<string>("Part");
  const [rightLabel, setRightLabel] = useState<string>("Whole");
  const [showBalance, setShowBalance] = useState<boolean>(true);

  const handleUpdate = useCallback(
    function (field: string, value: string) {
      var parsed = parseFloat(value);
      if (isNaN(parsed)) return;
      if (field === "left") setLeftValue(parsed);
      if (field === "right") setRightValue(parsed);
    },
    []
  );

  const handleLabelChange = useCallback(
    function (field: string, value: string) {
      if (field === "left") setLeftLabel(value);
      if (field === "right") setRightLabel(value);
    },
    []
  );

  const toggleBalance = useCallback(() => {
    setShowBalance(function (prev) { return !prev; });
  }, []);

  var diff = Math.abs(leftValue - rightValue);
  var balanced = diff < 1e-6;

  function getTopicConfig() {
    var configs: Record<string, { title: string; description: string }> = {
      percentages: {
        title: "Percentages",
        description: "Understand percentage as a proportion of a whole. Adjust left and right values to see the relationship.",
      },
      successive: {
        title: "Successive Percentage Changes",
        description: "Apply successive percentage changes. Each change compounds on the new value, not the original.",
      },
      ratio: {
        title: "Ratios & Proportions",
        description: "Compare two quantities using ratios. Balance the scale to find equivalent ratios.",
      },
    };
    return configs[topic] || configs.percentages;
  }

  var config = getTopicConfig();

  const topicButtons = ([ "percentages", "successive", "ratio" ] as const).map(function (t) {
    return (
      <Button
        key={t}
        variant={topic === t ? "primary" : "outline"}
        size="sm"
        onClick={function () { setTopic(t); }}
      >
        {t.charAt(0).toUpperCase() + t.slice(1)}
      </Button>
    );
  });

  return (
    <Card tone="bounty" interactive className="max-w-3xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">{config.title}</h3>
            <p className="text-xs text-text-muted">{config.description}</p>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-bold text-text-muted uppercase tracking-wider">
              Topic: {topic}
            </span>
          </div>
        </div>
      </div>

      <div className="p-6">
        {topicButtons}

        <div className="mb-6 flex flex-col items-center">
          <p className="text-xs text-text-muted mb-2">
            Adjust values to see the balance. The beam tilts toward the heavier side.
          </p>
          <div className="w-full max-w-md">
            <EquationBalance
              leftValue={leftValue}
              rightValue={rightValue}
              leftLabel={leftLabel}
              rightLabel={rightLabel}
              title={topic === "percentages" ? "Percentage Balance" : undefined}
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-4 rounded-lg border border-border bg-surface-2">
            <p className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-3">
              Left Value ({leftLabel})
            </p>
            <input
              className="px-2 py-1 rounded border border-border bg-white text-xs w-full"
              type="number"
              value={leftValue}
              onChange={(e: any) => handleUpdate("left", e.target.value)}
            />
            <div className="flex items-center gap-2 mt-2">
              <Button variant="outline" size="sm" onClick={function () { handleUpdate("left", String(leftValue - 1)); }}>
                −1
              </Button>
              <Button variant="outline" size="sm" onClick={function () { handleUpdate("left", String(leftValue + 1)); }}>
                +1
              </Button>
            </div>
          </div>

          <div className="p-4 rounded-lg border border-border bg-surface-2">
            <p className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-3">
              Right Value ({rightLabel})
            </p>
            <input
              className="px-2 py-1 rounded border border-border bg-white text-xs w-full"
              type="number"
              value={rightValue}
              onChange={(e: any) => handleUpdate("right", e.target.value)}
            />
            <div className="flex items-center gap-2 mt-2">
              <Button variant="outline" size="sm" onClick={function () { handleUpdate("right", String(rightValue - 1)); }}>
                −1
              </Button>
              <Button variant="outline" size="sm" onClick={function () { handleUpdate("right", String(rightValue + 1)); }}>
                +1
              </Button>
            </div>
          </div>

          <div className="p-4 rounded-lg border border-border bg-surface-2">
            <p className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-3">
              Labels
            </p>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <input
                  className="px-2 py-1 rounded border border-border bg-white text-xs w-full"
                  value={leftLabel}
                  onChange={(e: any) => handleLabelChange("left", e.target.value)}
                  placeholder="Left label"
                />
                <span className="text-xs text-text-muted">{leftValue}</span>
              </div>
              <div className="flex items-center gap-2">
                <input
                  className="px-2 py-1 rounded border border-border bg-white text-xs w-full"
                  value={rightLabel}
                  onChange={(e: any) => handleLabelChange("right", e.target.value)}
                  placeholder="Right label"
                />
                <span className="text-xs text-text-muted">{rightValue}</span>
              </div>
            </div>
          </div>

          <div className="p-4 rounded-lg border border-border bg-surface-2 flex flex-col items-center justify-center">
            <p className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-3">
              Balance
            </p>
            <Button
              variant={showBalance ? "primary" : "outline"}
              size="sm"
              onClick={toggleBalance}
            >
              {showBalance ? "Hide Balance" : "Show Balance"}
            </Button>
          </div>
        </div>

        <div className="mt-6 p-4 rounded-lg border border-border bg-surface-2">
          <p className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-3">
            Analysis
          </p>
          <div className="text-sm text-text-primary">
            <p>Left: {leftValue} &nbsp;|&nbsp; Right: {rightValue}</p>
            <p>Difference: {diff}</p>
            <p className={balanced ? "text-emerald-600 font-bold" : "text-text-primary"}>
              {balanced ? "✓ Values are balanced (equal)" : "Values differ by " + diff}
            </p>
          </div>
        </div>

        <div className="mt-6 flex gap-2">
          <p className="text-xs text-text-muted">Exploration only. Complete a separate knowledge check to demonstrate understanding.</p>
        </div>
      </div>
    </Card>
  );
}

export default MathLab;
