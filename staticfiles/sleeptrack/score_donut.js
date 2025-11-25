document.addEventListener('DOMContentLoaded', () => {
    // parse analysis summary and score embedded in template
    let summary = { deep: 0, light: 0 };
    let score = 88;
    try {
        const sEl = document.getElementById('analysis-summary');
        if (sEl && sEl.textContent) summary = JSON.parse(sEl.textContent || '{}');
    } catch (e) {
        console.error('parse analysis summary error', e);
        summary = { deep: 0, light: 0 };
    }
    try {
        const vEl = document.getElementById('sleep-score');
        if (vEl && vEl.textContent) score = Number(JSON.parse(vEl.textContent));
    } catch (e) {
        console.error('parse sleep score error', e);
    }

    const total = (summary.deep || 0) + (summary.light || 0);
    // When there's data, use actual counts. When no data, render a muted two-slice donut
    const data = total > 0 ? [summary.deep || 0, summary.light || 0] : [1, 1];
    const labels = ['深い睡眠', '浅い睡眠'];
    // Colors: use vibrant colors when data exists; otherwise use muted greys so appearance matches
    const colors = total > 0 ? ['#4CAF50', '#FFC107'] : ['rgba(255,255,255,0.12)', 'rgba(255,255,255,0.06)'];

    const canvas = document.getElementById('scoreDonut');
    const ctx = canvas.getContext('2d');

    // If a Chart instance already exists on this canvas, destroy it to avoid duplicate drawings
    try {
        const existing = Chart.getChart(canvas);
        if (existing) existing.destroy();
    } catch (e) {
        // ignore if Chart.getChart not supported
    }

    // plugin to draw center text
    const centerText = {
        id: 'centerText',
        afterDraw: function(chart) {
            const {ctx, chartArea: {left, right, top, bottom}} = chart;
            ctx.save();
            const cx = (left + right) / 2;
            const cy = (top + bottom) / 2;

            // Only draw center score and labels when there is real analysis data
            if (total > 0) {
                // score text (centered)
                ctx.fillStyle = '#ffffff';
                ctx.textAlign = 'center';
                ctx.textBaseline = 'middle';
                ctx.font = 'bold 22px sans-serif';
                ctx.fillText(String(score), cx, cy - 6);

                // unit placed below the score to avoid overlap
                ctx.font = '12px sans-serif';
                ctx.fillStyle = 'rgba(255,255,255,0.95)';
                ctx.fillText('点', cx, cy + 12);

                // percent label below unit
                ctx.font = '11px sans-serif';
                ctx.fillStyle = 'rgba(255,255,255,0.85)';
                ctx.fillText(`深い: ${Math.round((summary.deep/total)*100)}%`, cx, cy + 30);
            }

            ctx.restore();
        }
    };

    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors,
                borderColor: '#ffffff',
                borderWidth: 4,
                hoverOffset: 6
            }]
        },
        options: {
            cutout: '70%',
            plugins: {
                legend: { display: false },
                tooltip: { enabled: true }
            }
        },
        plugins: [centerText]
    });
});
