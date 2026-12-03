{
  const macro = document.getElementById('viewport');
  const dashboard = document.createElement('iframe');
  const {at, transition} = song.dashboardOutro;
  const lyricLines = lines.slice(1);
  const drawMacro = window.macroFrame;

  macro.style.zIndex = '1';
  macro.style.transformOrigin = '0 0';
  dashboard.title = 'Dashboard sinkronisasi lirik';
  dashboard.style.cssText = 'position:absolute;inset:0;width:var(--w);height:var(--h);border:0;visibility:hidden';
  window.outroReady = new Promise((resolve, reject) => {
    dashboard.addEventListener('load', async () => {
      try {
        if (typeof dashboard.contentWindow.dashboardFrame !== 'function') {
          throw Error('Dashboard penutup gagal dimuat');
        }
        await dashboard.contentDocument.fonts.ready;
        resolve();
      } catch (error) {
        reject(error);
      }
    }, {once:true});
    dashboard.srcdoc = /* DASHBOARD_HTML */ '';
    macro.before(dashboard);
  });

  const smooth = value => {
    const x = Math.max(0, Math.min(1, value));
    return x ** 3 * (10 + x * (-15 + 6 * x));
  };

  window.macroFrame = seconds => {
    const progress = Math.max(0, Math.min(1, (seconds - at) / transition));
    const pullback = smooth(progress);
    const blend = smooth((progress - .16) / .84);
    dashboard.style.visibility = progress > 0 ? 'visible' : 'hidden';
    dashboard.style.opacity = String(smooth(progress * 1.3));
    macro.style.visibility = progress < 1 ? 'visible' : 'hidden';
    macro.style.opacity = String(1 - blend);
    const edge = 1 - smooth((progress - .12) / .6);
    macro.style.maskImage = progress > 0
      ? `radial-gradient(ellipse 72% 48% at 52% 53%, black 26%, rgb(0 0 0 / ${edge}) 100%)`
      : '';
    macro.style.transform = progress
      ? `translate3d(${134 * pullback}px, ${315 * pullback}px, 0) scale(${1 - .42 * pullback})`
      : '';

    if (progress < 1) drawMacro(seconds);
    if (progress > 0) dashboard.contentWindow.dashboardFrame?.(seconds, lyricLines);
  };
}
