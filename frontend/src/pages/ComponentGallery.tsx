import { Card } from "@/components/design-system/Card";
import { WIDGET_REGISTRY } from "@/components/widgets/widgetRegistry";

/** Developer-only inventory for the registered educational widgets. */
export default function ComponentGallery() {
  const widgets = Object.entries(WIDGET_REGISTRY);
  return (
    <main className="min-h-screen bg-canvas px-6 py-8">
      <div className="mx-auto max-w-6xl">
        <h1 className="text-2xl font-bold text-text-primary">Educational component gallery</h1>
        <p className="mt-2 text-sm text-text-secondary">
          Registered widgets only. This gallery is exploratory and does not award mastery.
        </p>
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {widgets.map(([id, widget]) => (
            <Card key={id} variant="outlined" padding="md">
              <div className="text-xs font-mono text-text-muted">{id}</div>
              <div className="mt-2 font-semibold text-text-primary">{widget.description}</div>
              <div className="mt-2 text-xs uppercase tracking-wide text-text-secondary">{widget.category}</div>
            </Card>
          ))}
        </div>
      </div>
    </main>
  );
}
