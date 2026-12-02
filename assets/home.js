(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const escapeHTML = s => String(s ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  const COVER = {
    'sands-of-time':'sands-of-time.jpg','warrior-within':'warrior-within.jpg',
    'two-thrones':'two-thrones.jpg','prince-2008':'prince-2008.jpg',
    'forgotten-sands':'forgotten-sands.jpg','classic':'classic.jpg',
    'classic-two-thrones':'two-thrones.jpg'
  };
  // Backgrounds and logos of the PoPRuns home page, loaded from the site that serves the shared navbar
  const SHARED_IMAGES = (() => {
    const script = document.querySelector('script[src*="/static/js/navbar.js"]');
    try { return new URL('../images/', script.src).href; } catch (e) { return 'https://popruns.github.io/static/images/'; }
  })();
  const CLASSIC_LOGO = 'pop_classic_logo.webp';
  const HAREM_LOGO = 'pop_harem_logo.webp';
  const T2T_LOGO = 'pop_t2t_logo.webp';
  const SHARED_ART = {
    'harem-adventures': {bg:'pop1_bg.webp', logo:HAREM_LOGO, logoClass:'logo-harem'},
    'classic': {bg:'pop_sot_bg.jpg', logo:CLASSIC_LOGO, logoClass:'logo-classic'},
    'sands-of-time': {bg:'pop_sot_bg.jpg', logo:'pop_sot_logo.webp', logoClass:'logo-sot'},
    'warrior-within': {bg:'pop_ww_bg.webp', logo:'pop_ww_logo.webp'},
    'two-thrones': {bg:'pop_t2t_bg.webp', logo:T2T_LOGO},
    'classic-two-thrones': {bg:'pop_t2t_bg.webp', logos:[CLASSIC_LOGO, '+', T2T_LOGO]},
    'prince-2008': {bg:'pop_2008_bg.webp', logo:'pop_2008.webp'},
    'forgotten-sands': {bg:'pop_tfs_bg.webp', logo:'pop_tfs_logo.webp'}
  };
  async function init() {
    try {
      const result = await fetch('data/catalogue.json');
      if (!result.ok) throw new Error(`HTTP ${result.status}`);
      const data = await result.json();
      const containers = data.games.filter(game=>!game.ungrouped);
      const other = data.games.filter(game=>game.ungrouped);
      const html = [...containers,...other].map(game => {
        const href = `catalogue.html?game=${encodeURIComponent(game.id)}`;
        const cover = COVER[game.id];
        const title = game.ungrouped ? 'Others' : game.title;
        const art = SHARED_ART[game.id] || {};
        const background = art.bg ? SHARED_IMAGES + art.bg : cover ? `assets/covers/${cover}` : '';
        // Games without a logo show their name instead
        const logoUrl = logo => SHARED_IMAGES + logo;
        const mark = art.logos
          ? `<div class="window-image-overlay logo-combo">${art.logos.map(logo => logo === '+'
              ? '<span class="logo-plus" aria-hidden="true">+</span>'
              : `<span class="combo-logo" style="background-image:url('${logoUrl(logo)}')"></span>`).join('')}</div>`
          : art.logo
            ? `<div class="window-image-overlay ${art.logoClass || ''}" style="background-image:url('${logoUrl(art.logo)}')"></div>`
            : `<h3 class="tile-title">${escapeHTML(title)}</h3>`;
        return `<a role="listitem" class="game-tile ${background?'has-cover':'art-abstract'}" href="${href}" aria-label="Browse ${escapeHTML(title)} — ${game.count} JAR records">
          <div class="tile-window">
            <div class="window-image-background" ${background?`style="background-image:url('${background}')"`:''}></div>
            ${mark}
          </div></a>`;
      }).join('');
      $('game-grid').innerHTML=html;
    } catch (error) {
      $('game-grid').innerHTML = `<p class="load-error">Could not load the catalogue: ${escapeHTML(error.message)}. Start <code>python3 server.py</code> and reload.</p>`;
    }
  }
  init();
})();
