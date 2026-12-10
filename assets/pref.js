/* Floating "Add us on Google" preferred-source button. NetClicks by Ari. */
(function(){
  var D=document.currentScript&&document.currentScript.getAttribute('data-domain')||location.hostname;
  var css='.gpref{position:fixed;left:18px;bottom:18px;z-index:69;display:inline-flex;align-items:center;gap:10px;height:48px;padding:0 18px 0 8px;border-radius:999px;background:#fff;color:#1f1f1f;font:600 15px/1 Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;text-decoration:none;border:1px solid rgba(0,0,0,.08);box-shadow:0 14px 34px -12px rgba(0,0,0,.45),0 2px 6px rgba(0,0,0,.08);transition:transform .25s,box-shadow .25s,opacity .3s;-webkit-tap-highlight-color:transparent}'
  +'.gpref:hover{transform:translateY(-3px);box-shadow:0 20px 40px -12px rgba(0,0,0,.5)}'
  +'.gpref:focus-visible{outline:3px solid #4285F4;outline-offset:3px}'
  +'.gpref .g{flex:none;width:34px;height:34px;border-radius:50%;background:#fff;display:grid;place-items:center;box-shadow:inset 0 0 0 1px rgba(0,0,0,.08);position:relative}'
  +'.gpref .g svg{width:20px;height:20px}'
  +'.gpref .g:after{content:"";position:absolute;inset:-4px;border-radius:50%;border:2px solid #4285F4;opacity:0;animation:gpring 3.2s ease-out 1.5s infinite}'
  +'.gpref .t{display:flex;flex-direction:column;gap:3px;white-space:nowrap}'
  +'.gpref .t small{font-weight:500;font-size:11.5px;color:#5f6368;letter-spacing:.01em}'
  +'.gpref .star{color:#FBBC05;margin-right:2px}'
  +'.gcard{margin:26px auto 0;max-width:460px;display:flex;align-items:center;gap:14px;padding:16px 18px;border-radius:18px;background:#fff;color:#1f1f1f;border:1px solid rgba(0,0,0,.1);box-shadow:0 18px 40px -20px rgba(0,0,0,.35);text-align:left}'
  +'.gcard .g{flex:none;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;box-shadow:inset 0 0 0 1px rgba(0,0,0,.08)}.gcard .g svg{width:24px;height:24px}'
  +'.gcard b{display:block;font:700 16px/1.25 Inter,system-ui,sans-serif}.gcard span.s{display:block;font:400 13.5px/1.4 Inter,system-ui,sans-serif;color:#5f6368;margin-top:3px}'
  +'.gcard a{display:inline-flex;align-items:center;min-height:44px;margin-top:10px;padding:0 18px;border-radius:999px;background:#1a73e8;color:#fff!important;font:600 14.5px/1 Inter,system-ui,sans-serif;text-decoration:none}.gcard a:hover{background:#1765cc}'
  +'@media(max-width:480px){.gcard{align-items:flex-start;padding:14px}.gcard a{width:100%;justify-content:center}}'
  +'@keyframes gpring{0%{opacity:.7;transform:scale(.85)}70%,100%{opacity:0;transform:scale(1.35)}}'
  +'.menu-open .gpref,.gpref.hide{opacity:0;pointer-events:none}'
  +'@media(max-width:760px){.gpref{left:12px;bottom:14px;height:44px;padding:0 14px 0 6px;font-size:14px;gap:8px}.gpref .g{width:32px;height:32px}.gpref .t small{display:none}}'
  +'@media(prefers-reduced-motion:reduce){.gpref .g:after{animation:none}.gpref{transition:none}}';
  var s=document.createElement('style');s.textContent=css;document.head.appendChild(s);
  var a=document.createElement('a');a.className='gpref';a.target='_blank';a.rel='noopener';
  a.href='https://www.google.com/preferences/source?q='+encodeURIComponent(D);
  a.setAttribute('aria-label','Add us as a preferred source on Google');
  a.innerHTML='<span class="g" aria-hidden="true"><svg viewBox="0 0 48 48"><path fill="#4285F4" d="M45.1 24.5c0-1.6-.1-3.1-.4-4.5H24v8.5h11.8c-.5 2.7-2.1 5-4.4 6.6v5.5h7.1c4.2-3.8 6.6-9.5 6.6-16.1z"/><path fill="#34A853" d="M24 46c5.9 0 10.9-2 14.5-5.3l-7.1-5.5c-2 1.3-4.5 2.1-7.4 2.1-5.7 0-10.5-3.8-12.2-9H4.5v5.7C8.1 41.1 15.5 46 24 46z"/><path fill="#FBBC05" d="M11.8 28.3c-.4-1.3-.7-2.8-.7-4.3s.3-3 .7-4.3V14H4.5C3 17 2 20.4 2 24s1 7 2.5 10l7.3-5.7z"/><path fill="#EA4335" d="M24 10.7c3.2 0 6.1 1.1 8.4 3.3l6.3-6.3C34.9 4.2 29.9 2 24 2 15.5 2 8.1 6.9 4.5 14l7.3 5.7c1.7-5.2 6.5-9 12.2-9z"/></svg></span><span class="t"><span><span class="star">&#9733;</span>Add us on Google</span><small>Make us a preferred source</small></span>';
  document.body.appendChild(a);
  var GSVG=a.querySelector('.g').innerHTML;
  window.gprefCard=function(){return '<div class="gcard"><span class="g" aria-hidden="true">'+GSVG+'</span><div><b>One more thing: add us on Google</b><span class="s">Takes 5 seconds. Our tips and updates show up first when you search.</span><a href="'+a.href+'" target="_blank" rel="noopener">&#9733; Add us as a preferred source</a></div></div>'};

  function place(){
    var mob=innerWidth<=760, b=mob?14:18, st=document.querySelector('.sticky');
    if(st&&getComputedStyle(st).display!=='none'){var r=st.getBoundingClientRect();b=Math.max(b,innerHeight-r.top+10);}
    a.style.bottom=b+'px';
    if(mob){var pb=parseFloat(getComputedStyle(document.body).paddingBottom)||0;var need=a.offsetHeight+b+12-(st&&getComputedStyle(st).display!=='none'?0:0);if(pb<need&&!document.body.dataset.gpPad){document.body.dataset.gpPad=1;document.body.style.paddingBottom=need+'px';}}
    var cw=document.querySelector('.cw'); a.classList.toggle('hide',!!(cw&&cw.classList.contains('open')));
    if(cw){var cb=(cw.querySelector('.cw-btn')||cw).getBoundingClientRect(), ar=a.getBoundingClientRect();
      if(cb.width&&ar.right+8>cb.left&&ar.bottom>cb.top&&ar.top<cb.bottom){a.querySelector('.t').firstChild.lastChild.textContent='On Google';}}
    if(/prefdebug/.test(location.search)){var R=function(e){if(!e)return null;var q=e.getBoundingClientRect();return [Math.round(q.left),Math.round(q.top),Math.round(q.right),Math.round(q.bottom)]};
      document.documentElement.setAttribute('data-rects',JSON.stringify({vw:innerWidth,vh:innerHeight,pref:R(a),chat:R(document.querySelector('.cw-btn')),sticky:R(st),sw:document.documentElement.scrollWidth}));}
  }
  addEventListener('resize',place);setInterval(place,800);setTimeout(place,300);place();
})();
