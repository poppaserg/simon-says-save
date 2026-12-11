(() => {
  const TAG = 'sergiosimon-20';
  const SALE_END = new Date('2026-12-01T03:00:00-05:00'); // Nov 30, 11:59 pm Pacific
  const state = { deals: [], type: 'all', cat: 'All', q: '', sort: 'default' };
  // Saved list: kept in a first party cookie when the browser allows it, otherwise for this visit only.
  const CK = 'sss_saved';
  const readSaved = () => { try { const m = document.cookie.match(new RegExp('(?:^|; )' + CK + '=([^;]*)')); return m ? decodeURIComponent(m[1]).split(',').filter(Boolean) : []; } catch(e) { return []; } };
  let saved = new Set(readSaved());
  const persist = () => { try { document.cookie = CK + '=' + encodeURIComponent([...saved].join(',')) + '; max-age=31536000; path=/; SameSite=Lax'; } catch(e) {} };
  const $ = id => document.getElementById(id);
  const grid = $('grid');
  grid.insertAdjacentHTML('beforebegin', '<div class="daybar" id="daybar"></div>');
  grid.innerHTML = '<div class="skel"></div>'.repeat(6);

  const link = asin => `https://www.amazon.com/dp/${asin}?tag=${TAG}&linkCode=ll1`;
  // A deal with an "ends" time drops off the site automatically once that time passes.
  const live = d => !d.ends || new Date(d.ends) > Date.now();
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const pct = d => { const m = String(d.offer||'').match(/(\d+)\s*%/); return m ? +m[1] : 0; };
  // Product photo: the deal's own image if it has one, otherwise Amazon's official Associates image link for the ASIN.
  // If the photo fails to load (or comes back as a tiny placeholder), the card falls back to the drawn category art.
  const amzImg = asin => `https://ws-na.amazon-adsystem.com/widgets/q?_encoding=UTF8&ASIN=${encodeURIComponent(asin)}&Format=_SL250_&ID=AsinImage&MarketPlace=US&ServiceVersion=20070822&WS=1&tag=${TAG}&language=en_US`;
  const media = d => `<div class="art photo"><img src="${esc(d.image || amzImg(d.asin))}" alt="" loading="lazy" width="400" height="400" data-asin="${esc(d.asin)}"></div>`;
  const toArt = img => { const d = state.deals.find(x => x.asin === img.dataset.asin); const box = img.closest('.art'); if (d && box) box.outerHTML = window.CAT_ART(d.category, d.title); };
  document.addEventListener('error', e => { if (e.target.tagName === 'IMG' && e.target.dataset.asin) toArt(e.target); }, true);
  document.addEventListener('load', e => { const i = e.target; if (i.tagName === 'IMG' && i.dataset.asin && i.naturalWidth < 20) toArt(i); }, true);
  // Price shown on Amazon when the deal was added, read from the note: "$34.99 (was $169.98)".
  const price = d => { const m = String(d.note||'').match(/\$([\d,]+(?:\.\d\d)?)\s*\(was \$([\d,]+(?:\.\d\d)?)\)/); return m ? {now:m[1], was:m[2]} : null; };
  const when = t => { const x = new Date(t); return isNaN(x) ? '' : x.toLocaleDateString('en-US',{month:'short',day:'numeric'}) + ', ' + x.toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'}); };
  const shareUrl = asin => location.origin + location.pathname + '?d=' + asin;
  const SHARE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12v7a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-7M12 3v12M7.5 7.5 12 3l4.5 4.5"/></svg>';
  const TYPES = [['all','All deals'],['saved','Saved'],['code','Promo codes'],['coupon','Clip coupons'],['deal','Price drops'],['best','Best sellers'],['fav',"Simon's picks"]];
  const ICON = {
    bolt: '<svg class="f-bolt" viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2 4 14h6l-1 8 9-12h-6z"/></svg>',
    star: '<svg class="f-star" viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/></svg>',
    check: '<svg class="f-check" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4.5 4.5L19 7"/></svg>',
    crown: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 8l4.5 4L12 5l4.5 7L21 8l-2 11H5z"/></svg>'
  };

  function toast(msg){ const t=$('toast'); t.textContent=msg; t.classList.add('show'); clearTimeout(toast.t); toast.t=setTimeout(()=>t.classList.remove('show'),1800); }

  function syncSaved(){
    const n = [...saved].filter(a=>state.deals.some(d=>d.asin===a)).length;
    $('savedN').textContent = n;
    document.querySelectorAll('.qchip[data-type]').forEach(b => b.setAttribute('aria-pressed', state.type===b.dataset.type));
    return n;
  }

  function chips(){
    const n = syncSaved();
    $('types').innerHTML = TYPES.filter(([k]) => !(k==='code' && state.noCodes)).map(([k,l]) => `<button type="button" class="chip" data-type="${k}" aria-pressed="${state.type===k}">${k==='saved' ? `<svg class="heart" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg>${l}${n ? ` <span class="n">${n}</span>` : ''}` : l}</button>`).join('');
    const cats = ['All', ...new Set(state.deals.map(d => d.category))].sort((a,b)=> a==='All'?-1:b==='All'?1:a.localeCompare(b));
    $('cats').innerHTML = cats.map(c => `<button type="button" class="chip" data-cat="${esc(c)}" aria-pressed="${state.cat===c}">${esc(c)}</button>`).join('');
  }

  function tile(d){
    const p = pct(d);
    return `<a class="tile" href="${link(d.asin)}" target="_blank" rel="noopener noreferrer sponsored">${media(d)}<span class="pct">${p ? p+'% off' : esc(d.offer)}</span><span class="tt">${esc(d.title)}</span></a>`;
  }

  function panels(){
    const byDrop = [...state.deals].sort((a,b)=>pct(b)-pct(a));
    const fill = (list) => { const out=[...list]; for (const d of byDrop){ if(out.length>=4) break; if(!out.includes(d)) out.push(d); } return out.slice(0,4); };
    const picks = fill(state.deals.filter(d=>d.pick).sort((a,b)=>pct(b)-pct(a)));
    const gifts = fill(byDrop.filter(d=>['Christmas','Kids','Clothing','Beauty'].includes(d.category)).slice(0,4));
    const home = fill(byDrop.filter(d=>['Smart Home','Home','Kitchen'].includes(d.category)).slice(0,4));
    const P = [
      ['Holiday Top Picks','Deals Simon is most excited about',picks,''],
      ['Gift-Worthy Finds','Holiday gifts at sale prices',gifts,'alt'],
      ['Home and Kitchen Steals','Thermostats, vacuums, cookware and more',home,'red']
    ];
    $('panels').innerHTML = P.map(([h,s,list,cls]) => `<section class="panel ${cls}"><h2>${esc(h)} <span aria-hidden="true">›</span></h2><p class="sub">${esc(s)}</p><div class="tiles">${list.map(tile).join('')}</div></section>`).join('');
  }

  function rank(){
    const top = [...state.deals].filter(d=>pct(d)).sort((a,b)=>pct(b)-pct(a)).slice(0,10);
    $('rank').innerHTML = top.map((d,i)=>`<a class="rcard" href="${link(d.asin)}" target="_blank" rel="noopener noreferrer sponsored"><span class="crown ${i===0?'':i===1?'n2':i===2?'n3':'nx'}">${i<3?ICON.crown:''}No. ${i+1}</span>${media(d)}<div class="rb"><div class="pct">${pct(d)}% off</div><div class="tt">${esc(d.title)}</div></div></a>`).join('');
  }

  function card(d){
    const p = pct(d), pr = price(d);
    const tag = d.code ? '<span class="bftag code">Promo code</span>' : d.type==='coupon' ? '<span class="bftag coupon">Clip coupon</span>' : d.type==='best' ? '<span class="bftag best">Best seller</span>' : d.type==='fav' ? '<span class="bftag best">Simon\'s pick</span>' : '<span class="bftag">Holiday deal</span>';
    const flags = [];
    if (p >= 50) flags.push(`<li>${ICON.bolt}Huge price drop</li>`);
    if (d.pick) flags.push(`<li>${ICON.star}Top pick</li>`);
    if (d.type==='best') flags.push(`<li>${ICON.check}Popular on Amazon</li>`);
    if (d.code) flags.push(`<li>${ICON.bolt}Extra savings with code</li>`);
    const code = d.code ? `<div class="codebox"><code>${esc(d.code)}</code><button type="button" class="btn small" data-copy="${esc(d.code)}" aria-label="Copy code ${esc(d.code)}">Copy</button></div>` : '';
    const ends = d.code && d.ends ? `<p class="asof">Enter the code at checkout. Code ends ${esc(new Date(d.ends).toLocaleDateString('en-US',{month:'short',day:'numeric'}))} and can stop early.</p>` : '';
    const on = saved.has(d.asin);
    const fav = `<button type="button" class="fav" data-fav="${esc(d.asin)}" aria-pressed="${on}" aria-label="${on?'Remove from saved':'Save for later'}: ${esc(d.title)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg></button>`;
    const meta = [d.brand, d.category].filter(Boolean).join(' · ');
    return `<article class="card">
      ${tag}${fav}
      <a class="media" href="${link(d.asin)}" target="_blank" rel="noopener noreferrer sponsored" tabindex="-1" aria-hidden="true">${media(d)}</a>
      <div class="cb">
        <p class="off${p?'':' word'}">${esc(p ? p+'% off' : d.offer)}</p>
        <h3>${esc(d.title)}</h3>
        <p class="meta">${esc(meta)}</p>
        ${flags.length ? `<ul class="flags">${flags.join('')}</ul>` : ''}
        ${pr ? `<p class="price"><strong>$${esc(pr.now)}</strong> <s>$${esc(pr.was)}</s></p><p class="asof">Price as of ${esc(when(d._asof))}. Prices can change.</p>`
             : d.note ? `<p class="meta" title="${esc(d.note)}">${esc(d.note)}</p>` : ''}
        ${d.desc ? `<p class="desc">${esc(d.desc)}</p><button type="button" class="more" data-more>Details</button>` : ''}
        ${code}
        ${ends}
        <div class="actions"><a class="btn primary" href="${link(d.asin)}" target="_blank" rel="noopener noreferrer sponsored">Get deal</a><button type="button" class="btn ghost share" data-share="${esc(d.asin)}" aria-label="Share: ${esc(d.title)}">${SHARE}Share</button></div>
      </div>
    </article>`;
  }

  function render(){
    const q = state.q.trim().toLowerCase();
    // Match every word, ignoring plurals (thermostats -> thermostat) and extra punctuation.
    const stem = w => w.replace(/[^a-z0-9$%]/g,'').replace(/(ies)$/,'y').replace(/(es|s)$/,'');
    const words = q.replace(/wi[\s-]?fi/g,'wifi').split(/\s+/).map(stem).filter(Boolean);
    const hay = d => `${d.asin.toLowerCase()} ${d.title} ${d.brand} ${d.category} ${d.desc||''} ${d.note||''} ${d.code||''}`.toLowerCase().replace(/wi[\s-]?fi/g,'wifi').replace(/[^a-z0-9$% ]/g,' ');
    let list = state.deals.filter(d =>
      live(d) &&
      (state.type==='all' || (state.type==='saved' ? saved.has(d.asin) : state.type==='code' ? !!d.code : d.type===state.type && !d.code)) &&
      (state.cat==='All' || d.category===state.cat) &&
      (!words.length || (h => words.every(w => h.includes(w)))(hay(d))));
    if (state.sort==='drop') list = [...list].sort((a,b)=>pct(b)-pct(a));
    grid.innerHTML = list.map(card).join('');
    const day = new Date(state.updated || Date.now());
    $('daybar').innerHTML = `<strong>${day.toLocaleDateString('en-US',{month:'short',day:'numeric'})} Deals</strong><span class="today">Today</span><span class="picks">${list.length} ${list.length===1?'pick':'picks'}</span>`;
    $('empty').hidden = list.length>0;
    $('empty').querySelector('p').innerHTML = state.type==='saved' && !q && state.cat==='All'
      ? '<strong>Nothing saved yet.</strong> Tap the heart on any deal to keep it here for later.'
      : '<strong>No deals match that.</strong> Try a different word or clear the filters.';
    chips();
  }

  const go = id => document.getElementById(id).scrollIntoView({behavior:'smooth', block:'start'});
  function setTab(name){ document.querySelectorAll('.tabbar button').forEach(b => b.dataset.tab===name ? b.setAttribute('aria-current','page') : b.removeAttribute('aria-current')); }

  document.addEventListener('click', e => {
    const b = e.target.closest('button'); if(!b) return;
    if (b.dataset.fav){
      const a=b.dataset.fav; const was=saved.has(a);
      was ? saved.delete(a) : saved.add(a); persist();
      toast(was ? 'Removed from saved' : 'Saved for later');
      if (state.type==='saved') render(); else { b.setAttribute('aria-pressed', !was); b.setAttribute('aria-label', (was?'Save for later':'Remove from saved') + b.getAttribute('aria-label').replace(/^[^:]*/,'')); chips(); }
    }
    else if (b.dataset.share){
      const d = state.deals.find(x=>x.asin===b.dataset.share), url = shareUrl(b.dataset.share);
      const text = d ? `${d.title}: ${d.offer} on Simon Says Save` : 'Deal on Simon Says Save';
      if (navigator.share) navigator.share({title:'Simon Says Save', text, url}).catch(()=>{});
      else (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(()=>toast('Link copied')).catch(()=>toast(url));
    }
    else if (b.dataset.more !== undefined){ const c=b.closest('.card'); c.classList.toggle('open'); b.textContent = c.classList.contains('open') ? 'Less' : 'Details'; }
    else if (b.dataset.tab){
      const t=b.dataset.tab; setTab(t);
      if (t==='home'){ state.type='all'; state.cat='All'; state.q=''; state.sort='default'; $('q').value=''; render(); window.scrollTo({top:0,behavior:'smooth'}); }
      else if (t==='drops'){ go('drops'); }
      else { state.type = t==='bf' ? 'all' : t==='codes' ? 'code' : 'saved'; render(); go('filters'); }
    }
    else if (b.dataset.sort){ state.sort=b.dataset.sort; state.type='all'; state.cat='All'; render(); go('filters'); }
    else if (b.dataset.type){ state.type = (state.type===b.dataset.type && b.classList.contains('qchip')) ? 'all' : b.dataset.type; render(); if (!b.classList.contains('chip')) go('filters'); }
    else if (b.dataset.q){ state.q=b.dataset.q; $('q').value=b.dataset.q; state.type='all'; state.cat='All'; render(); go('filters'); }
    else if (b.dataset.cat){ state.cat=b.dataset.cat; render(); }
    else if (b.dataset.copy){
      const c=b.dataset.copy;
      (navigator.clipboard ? navigator.clipboard.writeText(c) : Promise.reject()).then(()=>toast(`Copied ${c}`)).catch(()=>{
        const r=document.createRange(); r.selectNodeContents(b.previousElementSibling); const s=getSelection(); s.removeAllRanges(); s.addRange(r); toast('Code selected, copy it manually');
      });
    } else if (b.id==='reset'){ state.type='all'; state.cat='All'; state.q=''; state.sort='default'; $('q').value=''; render(); }
  });
  $('q').addEventListener('input', e => { state.q=e.target.value; render(); });
  $('q').addEventListener('keydown', e => { if (e.key==='Enter') go('filters'); });

  function countUp(el, n){ let i=0; const step=()=>{ i=Math.min(n,i+Math.max(1,Math.ceil(n/20))); el.textContent=i; if(i<n) requestAnimationFrame(step); }; n?step():el.textContent='0'; }
  function tick(){
    const ms = SALE_END - Date.now(), el = $('countdown');
    if (ms <= 0){ const c = el.closest('.lb-cd'); if (c) c.style.display = 'none'; const t = document.querySelector('.lb-title'); if (t) t.textContent = 'Holiday Deals Are Live'; return; }
    const d = Math.floor(ms/864e5), h = Math.floor(ms%864e5/36e5), m = Math.floor(ms%36e5/6e4);
    el.textContent = d ? `${d}d ${h}h` : `${h}h ${m}m`;
  }
  tick(); setInterval(tick, 30000);

  const v = '?v=' + Date.now();
  const opt = f => fetch(f + v).then(r=>r.ok ? r.json() : {deals:[]}).catch(()=>({deals:[]}));
  Promise.all([
    fetch('./deals.json' + v).then(r=>r.json()),
    opt('./deals-bf.json'),
    opt('./deals-codes.json'),
    opt('./deals-holiday.json')
  ]).then(([data, bf, cd, hol]) => {
    // Promo codes come first, then the newest Holiday Deals batch, then the Black Friday batch, then the base list.
    // The first entry for an ASIN wins, and anything past its "ends" time is left out.
    const stamp = (src) => (src.deals || []).map(d=>({...d, _asof: src.updated}));
    const seen = new Set();
    state.deals = [...stamp(cd), ...stamp(hol), ...stamp(bf), ...stamp(data)].filter(d => live(d) && !seen.has(d.asin) && seen.add(d.asin));
    state.updated = [cd.updated, hol.updated, bf.updated, data.updated].filter(Boolean).sort((a,b)=>new Date(b)-new Date(a))[0];
    // A shared link (?d=ASIN) opens straight to that deal.
    const shared = new URLSearchParams(location.search).get('d');
    if (shared && /^[A-Z0-9]{10}$/i.test(shared) && state.deals.some(d=>d.asin===shared)) { state.q = shared; $('q').value = shared; setTimeout(()=>go('filters'), 300); }
    const dt = new Date(state.updated);
    $('updated').textContent = 'Updated ' + dt.toLocaleDateString('en-US',{month:'short',day:'numeric'}) + ', ' + dt.toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'});
    countUp($('count'), state.deals.length);
    const nCodes = state.deals.filter(d=>d.code).length;
    $('codes').textContent = nCodes;
    if (!nCodes) state.noCodes = true;
    $('coupons').textContent = state.deals.filter(d=>d.type==='coupon' && !d.code).length;
    panels(); rank(); render();
  }).catch(() => { grid.innerHTML=''; $('empty').hidden=false; $('empty').querySelector('p').textContent='Deals could not load right now. Please refresh the page.'; });
})();
