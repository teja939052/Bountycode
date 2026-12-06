import React from 'react';

/**
 * ChartNoAxesCombined - A chart component that displays data without axes.
 * This is a placeholder component that can be expanded as needed.
 */
export function ChartNoAxesCombined({
  data,
  title,
  width = 400,
  height = 300,
  color = '#176B50',
}: {
  data: Array<{ label: string; value: number }>;
  title?: string;
  width?: number;
  height?: number;
  color?: string;
}) {
  if (!data || data.length === 0) {
    return (
      <div className="chart-no-axes-combined" style={{ width, height, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#4A5A54' }}>
        No data available
      </div>
    );
  }

  const maxValue = Math.max(...data.map(d => d.value));
  const barHeight = (val: number) => (val / maxValue) * (height - 60);

  return (
    <div className="chart-no-axes-combined" style={{ width, height, fontFamily: 'system-ui, sans-serif' }}>
      {title && <h3 style={{ margin: '0 0 12px 0', color: '#182820', fontSize: '18px' }}>{title}</span>}
      <div className="chart-container" style={{ width: '100%', height: height - 60, display: 'flex', alignItems: 'flex-end', gap: '8px', paddingBottom: '20px', position: 'relative' }}>
        {data.map((item, idx) => {
          const barHeightVal = barHeight(item.value);
          return (
            <div
              key={idx}
              className="chart-bar"
              style={{
                width: `${Math.max(30, (width - (data.length + 1) * 8)) / data.length}px`,
                height: `${barHeightVal}px`,
                backgroundColor: color,
                borderRadius: '4px 4px 0 0',
              }}
            >
              <div style={{ position: 'absolute', bottom: -20, left: 0, right: 0, textAlign: 'center', fontSize: '11px', color: '#4A5A54' }}>
                {item.label}
              </div>
              <div className="value-label" style={{ position: 'absolute', bottom: barHeightVal + 5, left: 0, right: 0, textAlign: 'center', fontSize: '10px', fontWeight: '600', color: '#182820' }}>
                {item.value}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default ChartNoAxesCombined;
