document.addEventListener('DOMContentLoaded', () => {
    // Djangoテンプレートから埋め込まれたJSONデータを取得
    let rawData = [];
    try {
        rawData = JSON.parse(document.getElementById('sleep-data').textContent || '[]');
    } catch (e) {
        console.error('sleep-data JSON parse error', e);
        rawData = [];
    }

    // rawData: [[time_seconds, 'deep'|'light'], ...]
    const points = rawData.map(d => ({ x: Number(d[0]), y: d[1] === 'deep' ? 2 : 1 }));

    const xs = points.map(p => p.x);
    const minX = xs.length ? Math.min(...xs) : 0;
    const maxX = xs.length ? Math.max(...xs) : 0;
    const duration = Math.max(0, maxX - minX);

    // 表示範囲を決める。データが短い（duration<=0）なら最低1分を表示する
    let displayMin = minX;
    let displayMax = maxX;
    if (duration <= 0) {
        displayMin = 0;
        displayMax = 60; // 1分表示
    }

    // 目盛り間隔（おおよそ6区切りになるように）
    const approxTicks = 6;
    let tickStep = Math.ceil((displayMax - displayMin) / approxTicks);
    if (tickStep <= 0) tickStep = 1;

    function formatTimeLabel(value) {
        const s = Math.floor(value);
        if (s >= 60) {
            const mm = Math.floor(s / 60);
            const ss = s % 60;
            return `${String(mm).padStart(2, '0')}:${String(ss).padStart(2, '0')}`;
        }
        return `${s}s`;
    }

    const ctx = document.getElementById('sleepChart').getContext('2d');

    // Custom plugin: when there is no data, draw a centered hint text
    const placeholderPlugin = {
        id: 'placeholderPlugin',
        afterDraw: (chart) => {
            const dataset = chart.data && chart.data.datasets && chart.data.datasets[0];
            const hasData = dataset && dataset.data && dataset.data.length > 0;
            if (!hasData) {
                const {ctx, chartArea: {left, right, top, bottom}} = chart;
                ctx.save();
                ctx.fillStyle = 'rgba(255,255,255,0.9)';
                ctx.font = '16px sans-serif';
                ctx.textAlign = 'center';
                ctx.textBaseline = 'middle';
                const x = (left + right) / 2;
                const y = (top + bottom) / 2;
                ctx.fillText('録音後にここに解析結果が表示されます', x, y);
                ctx.restore();
            }
        }
    };

    // Build dataset: when points empty, supply empty data so axes still render
    const dataset = {
        label: '睡眠深度',
        data: points,
        borderColor: points.length ? 'blue' : 'transparent',
        backgroundColor: points.length ? 'rgba(0, 0, 255, 0.1)' : 'transparent',
        fill: !!points.length,
        tension: 0.3,
        pointRadius: 0
    };

    new Chart(ctx, {
        type: 'line',
        data: { datasets: [dataset] },
        options: {
            scales: {
                x: {
                    type: 'linear',
                    position: 'bottom',
                    title: { display: true, text: '時間' },
                    min: displayMin,
                    max: displayMax,
                    ticks: {
                        stepSize: tickStep,
                        callback: function(value) { return formatTimeLabel(value); }
                    },
                    grid: { color: 'rgba(255,255,255,0.06)' }
                },
                y: {
                    ticks: {
                        callback: value => value === 2 ? '深い' : (value === 1 ? '浅い' : value)
                    },
                    title: { display: true, text: '睡眠レベル' },
                    min: 0,
                    max: 3,
                    grid: { color: 'rgba(255,255,255,0.04)' }
                }
            },
            plugins: {
                legend: { display: false }
            }
        },
        plugins: [placeholderPlugin]
    });
});