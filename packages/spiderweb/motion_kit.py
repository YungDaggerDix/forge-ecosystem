"""SpiderWeb <4KB Zero-Dependency CSS/JS Motion, Theme, Header, Mobile Dock & AI Receptionist Runtime."""

from __future__ import annotations


def render_spiderweb_runtime_css() -> str:
    return """
:root{
  --sw-radius:14px;
  --sw-ease:cubic-bezier(.22,1,.36,1);
  --sw-font-display:'Newsreader',Georgia,serif;
  --sw-font-body:'Plus Jakarta Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
  --sw-font-mono:'JetBrains Mono',ui-monospace,monospace;
}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{
  background:var(--bg);color:var(--ink);
  font-family:var(--sw-font-body);line-height:1.58;
  -webkit-font-smoothing:antialiased;overflow-x:hidden;
  transition:background .28s var(--sw-ease),color .28s var(--sw-ease);
}
[data-sw-theme="dark"]{
  --bg:var(--d-bg);--bg-2:var(--d-bg-2);--surface:var(--d-surface);--elevated:var(--d-elevated);
  --ink:var(--d-ink);--muted:var(--d-muted);--border:rgba(255,255,255,.09);--border-strong:rgba(255,255,255,.18);
  --glass:color-mix(in srgb,var(--d-bg) 82%,transparent);
  --shadow:0 22px 54px rgba(0,0,0,.46);
  --spec:inset 0 1px 0 rgba(255,255,255,.07);
}
[data-sw-theme="light"]{
  --bg:var(--l-bg);--bg-2:var(--l-bg-2);--surface:var(--l-surface);--elevated:var(--l-elevated);
  --ink:var(--l-ink);--muted:var(--l-muted);--border:rgba(15,23,42,.10);--border-strong:rgba(15,23,42,.20);
  --glass:color-mix(in srgb,var(--l-bg) 86%,transparent);
  --shadow:0 16px 40px rgba(15,23,42,.08);
  --spec:inset 0 1px 0 rgba(255,255,255,.75);
}
.sw-wrap{max-width:1200px;margin:0 auto;padding:0 24px}
.sw-mono{font-family:var(--sw-font-mono);font-variant-numeric:tabular-nums}
.sw-display{font-family:var(--sw-font-display);letter-spacing:-.028em;line-height:1.06}
#sw-progress{position:fixed;top:0;left:0;height:2.5px;width:0;background:var(--accent);z-index:95;transition:width .08s linear}
.sw-proof-bar{
  background:var(--d-surface);color:#f1f5f9;border-bottom:1px solid rgba(255,255,255,.10);
  font-size:12px;padding:7px 14px;display:flex;align-items:center;justify-content:center;gap:10px;flex-wrap:wrap;z-index:70;position:relative;
}
.sw-proof-bar a,.sw-proof-bar button{
  color:#e2e8f0;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.14);
  padding:3px 9px;border-radius:999px;text-decoration:none;font-size:11.5px;font-weight:600;cursor:pointer;font-family:inherit;
}
.sw-proof-bar a.active{background:var(--accent);color:#06110d;border-color:transparent}
.sw-header{
  position:sticky;top:0;z-index:60;background:var(--glass);backdrop-filter:blur(14px);
  border-bottom:1px solid var(--border);transition:padding .22s var(--sw-ease),box-shadow .22s var(--sw-ease),border-color .22s var(--sw-ease);
}
.sw-header.sw-scrolled{box-shadow:0 10px 30px rgba(0,0,0,.16);border-bottom-color:var(--border-strong)}
.sw-nav-inner{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:15px 0;transition:padding .22s var(--sw-ease)}
.sw-header.sw-scrolled .sw-nav-inner{padding:10px 0}
.sw-brand{display:inline-flex;align-items:center;gap:11px;color:var(--ink);text-decoration:none;font-weight:800;font-size:16px;letter-spacing:-.02em}
.sw-nav-links{display:flex;align-items:center;gap:22px;font-size:13.5px;font-weight:600;color:var(--muted)}
.sw-nav-links a{color:inherit;text-decoration:none;transition:color .16s ease}
.sw-nav-links a:hover{color:var(--ink)}
.sw-nav-actions{display:flex;align-items:center;gap:9px}
.sw-nav-toggle{display:none;background:var(--surface);border:1px solid var(--border-strong);color:var(--ink);border-radius:9px;padding:8px 11px;font-size:16px;cursor:pointer}
.sw-btn{
  display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:42px;
  padding:10px 18px;border-radius:9px;font-size:13.5px;font-weight:700;text-decoration:none;
  border:1px solid var(--border-strong);background:var(--surface);color:var(--ink);cursor:pointer;
  transition:transform .16s var(--sw-ease),background .16s var(--sw-ease),border-color .16s var(--sw-ease);white-space:nowrap;
}
.sw-btn:hover{transform:translateY(-1.5px);background:var(--elevated)}
.sw-btn-primary{background:var(--accent);color:var(--accent-fg);border-color:transparent}
.sw-btn-primary:hover{filter:brightness(1.06);background:var(--accent)}
.sw-theme-btn{width:38px;height:38px;min-height:38px;padding:0;border-radius:9px;font-size:15px}
.sw-card{
  position:relative;background:var(--surface);border:1px solid var(--border);border-radius:var(--sw-radius);
  padding:24px;box-shadow:var(--spec),var(--shadow);overflow:hidden;
  transition:transform .22s var(--sw-ease),border-color .22s var(--sw-ease);
}
.sw-card::before{
  content:"";position:absolute;inset:0;pointer-events:none;opacity:0;transition:opacity .25s ease;
  background:radial-gradient(280px circle at var(--mx,50%) var(--my,50%),color-mix(in srgb,var(--accent) 13%,transparent),transparent 70%);
}
.sw-card:hover{border-color:var(--border-strong);transform:translateY(-2px)}
.sw-card:hover::before{opacity:1}
.sw-card-flat{background:var(--bg-2);border:1px solid var(--border);border-radius:12px;padding:18px}
.sw-kicker{font-family:var(--sw-font-mono);font-size:11.5px;font-weight:700;text-transform:uppercase;letter-spacing:.1em;color:var(--accent);margin-bottom:10px}
.sw-h1{font-size:clamp(34px,4.8vw,58px);font-weight:700;letter-spacing:-.035em;line-height:1.04}
.sw-h2{font-size:clamp(26px,3.2vw,38px);font-weight:700;letter-spacing:-.028em;line-height:1.12}
.sw-sub{color:var(--muted);font-size:clamp(15px,1.25vw,17.5px);line-height:1.62;margin-top:16px;max-width:60ch}
.sw-section{padding:72px 0;border-top:1px solid var(--border)}
.sw-metrics-band{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--border);border-radius:var(--sw-radius);overflow:hidden;background:var(--surface);box-shadow:var(--spec)}
.sw-metric{padding:24px 22px;border-right:1px solid var(--border)}
.sw-metric:last-child{border-right:none}
.sw-metric-val{font-family:var(--sw-font-mono);font-size:clamp(24px,2.5vw,32px);font-weight:800;font-variant-numeric:tabular-nums;color:var(--ink)}
.sw-metric-lbl{font-size:12.5px;color:var(--muted);margin-top:4px}
.sw-grid-2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
.sw-grid-3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.sw-bento{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:18px}
.sw-span-7{grid-column:span 7}.sw-span-5{grid-column:span 5}.sw-span-4{grid-column:span 4}.sw-span-6{grid-column:span 6}.sw-span-8{grid-column:span 8}
.sw-hero-split{padding:64px 0 54px;display:grid;grid-template-columns:1.14fr .86fr;gap:42px;align-items:center}
.sw-hero-centered{padding:72px 0 50px;text-align:center;max-width:860px;margin:0 auto}
.sw-hero-centered .sw-sub{margin-left:auto;margin-right:auto}
.sw-atelier-grid{display:grid;grid-template-columns:.36fr .64fr;gap:38px;align-items:start}
.sw-atelier-sticky{position:sticky;top:92px}
.sw-ticker{overflow:hidden;border-bottom:1px solid var(--border);background:var(--surface);padding:9px 0;font-size:12px;font-family:var(--sw-font-mono);color:var(--muted)}
.sw-ticker-track{display:inline-flex;gap:38px;white-space:nowrap;animation:swTicker 26s linear infinite}
@keyframes swTicker{from{transform:translateX(0)}to{transform:translateX(-50%)}}
.sw-input,.sw-select,.sw-textarea{
  width:100%;background:var(--bg);color:var(--ink);border:1px solid var(--border-strong);
  border-radius:9px;padding:11px 13px;font-size:14px;font-family:inherit;outline:none;transition:border-color .16s ease;
}
.sw-input:focus,.sw-select:focus,.sw-textarea:focus{border-color:var(--accent)}
.sw-range{width:100%;accent-color:var(--accent);height:6px;cursor:pointer}
.sw-pill-group{display:flex;flex-wrap:wrap;gap:7px;margin-top:8px}
.sw-opt{
  background:var(--bg-2);border:1px solid var(--border-strong);color:var(--ink);border-radius:8px;
  padding:8px 12px;font-size:12.5px;font-weight:600;cursor:pointer;font-family:inherit;transition:all .14s ease;
}
.sw-opt.active{background:var(--accent);color:var(--accent-fg);border-color:transparent}
.sw-calc-out{
  margin-top:16px;padding:15px 16px;border-radius:10px;border:1px solid color-mix(in srgb,var(--accent) 35%,transparent);
  background:color-mix(in srgb,var(--accent) 10%,transparent);display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;
}
.sw-compare{width:100%;border-collapse:collapse;font-size:14px}
.sw-compare th,.sw-compare td{padding:14px 16px;border-bottom:1px solid var(--border);text-align:left}
.sw-compare th{font-size:11.5px;font-family:var(--sw-font-mono);text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}
.sw-timeline{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
.sw-faq details{background:var(--surface);border:1px solid var(--border);border-radius:11px;padding:16px 20px;margin-bottom:10px;transition:border-color .18s ease}
.sw-faq details[open]{border-color:var(--border-strong)}
.sw-faq summary{cursor:pointer;font-weight:700;font-size:15px;list-style:none;display:flex;justify-content:space-between;align-items:center;gap:12px}
.sw-faq summary::after{content:"+";font-family:var(--sw-font-mono);font-size:18px;color:var(--accent)}
.sw-faq details[open] summary::after{content:"−"}
.sw-faq p{margin-top:10px;font-size:14px;color:var(--muted)}
[data-sw-reveal]{opacity:0;transform:translateY(16px);transition:opacity .55s var(--sw-ease),transform .55s var(--sw-ease)}
[data-sw-reveal].sw-in{opacity:1;transform:translateY(0)}
.sw-mobile-dock{display:none;position:fixed;bottom:0;left:0;right:0;z-index:75;background:var(--surface);border-top:1px solid var(--border-strong);padding:10px 14px;gap:8px}
.sw-chat-fab{
  position:fixed;bottom:22px;right:22px;z-index:80;background:var(--accent);color:var(--accent-fg);
  border:none;border-radius:999px;padding:13px 20px;font-weight:800;font-size:13.5px;cursor:pointer;
  box-shadow:0 12px 30px rgba(0,0,0,.32);display:inline-flex;align-items:center;gap:8px;
}
.sw-ai-drawer{
  display:none;position:fixed;bottom:78px;right:22px;z-index:85;width:350px;max-width:calc(100vw - 28px);
  background:var(--surface);border:1px solid var(--border-strong);border-radius:14px;box-shadow:0 24px 60px rgba(0,0,0,.45);overflow:hidden;
}
.sw-chip{
  background:var(--bg-2);border:1px solid var(--border-strong);color:var(--ink);border-radius:999px;
  padding:5px 10px;font-size:11.5px;font-weight:600;cursor:pointer;font-family:inherit;
}
.sw-chip:hover{border-color:var(--accent);color:var(--accent)}
.sw-mobile-menu{display:none;padding:14px 0 18px;border-top:1px solid var(--border);flex-direction:column;gap:12px}
.sw-mobile-menu.open{display:flex}
.sw-mobile-menu a{color:var(--ink);text-decoration:none;font-weight:600;font-size:15px}
.sw-footer{border-top:1px solid var(--border);padding:38px 0 90px;font-size:13px;color:var(--muted)}
@media(max-width:960px){
  .sw-hero-split,.sw-grid-2,.sw-grid-3,.sw-atelier-grid,.sw-timeline,.sw-metrics-band{grid-template-columns:1fr}
  .sw-span-7,.sw-span-5,.sw-span-4,.sw-span-6,.sw-span-8{grid-column:span 12}
  .sw-metric{border-right:none;border-bottom:1px solid var(--border)}
  .sw-metric:last-child{border-bottom:none}
  .sw-atelier-sticky{position:static}
}
@media(max-width:620px){
  .sw-nav-links,.sw-nav-cta-desk{display:none}
  .sw-nav-toggle{display:inline-flex}
  .sw-mobile-dock{display:grid;grid-template-columns:1fr 1fr 1fr}
  .sw-chat-fab{display:none}
  .sw-ai-drawer{bottom:70px;right:14px}
}
@media(prefers-reduced-motion:reduce){
  [data-sw-reveal]{opacity:1;transform:none;transition:none}
  .sw-ticker-track{animation:none}
}
"""


def render_spiderweb_runtime_js() -> str:
    return """
(function(){
  var hdr=document.getElementById('sw-header'),prog=document.getElementById('sw-progress');
  function onScroll(){
    var y=window.scrollY||0;
    if(hdr) hdr.classList.toggle('sw-scrolled',y>22);
    if(prog){
      var h=Math.max(1,document.documentElement.scrollHeight-window.innerHeight);
      prog.style.width=Math.min(100,(y/h)*100).toFixed(1)+'%';
    }
  }
  window.addEventListener('scroll',onScroll,{passive:true});onScroll();

  var tBtn=document.getElementById('sw-theme-btn');
  function syncThemeIcon(){
    if(!tBtn)return;
    var cur=document.documentElement.getAttribute('data-sw-theme')||'dark';
    tBtn.textContent=cur==='dark'?'☀':'☾';
  }
  if(tBtn){
    tBtn.onclick=function(){
      var cur=document.documentElement.getAttribute('data-sw-theme')||'dark';
      var nxt=cur==='dark'?'light':'dark';
      document.documentElement.setAttribute('data-sw-theme',nxt);
      syncThemeIcon();
    };
    syncThemeIcon();
  }

  var mBtn=document.getElementById('sw-nav-toggle'),mMenu=document.getElementById('sw-mobile-menu');
  if(mBtn&&mMenu){mBtn.onclick=function(){mMenu.classList.toggle('open');};}

  var cards=document.querySelectorAll('.sw-card');
  cards.forEach(function(c){
    c.addEventListener('mousemove',function(e){
      var r=c.getBoundingClientRect();
      c.style.setProperty('--mx',(e.clientX-r.left)+'px');
      c.style.setProperty('--my',(e.clientY-r.top)+'px');
    });
  });

  function animateCount(el){
    if(el.dataset.counted)return;el.dataset.counted='1';
    var target=parseFloat(el.dataset.swCount||'0'),pre=el.dataset.pre||'',suf=el.dataset.suf||'',dec=parseInt(el.dataset.dec||'0',10);
    var t0=performance.now(),dur=780;
    function step(now){
      var p=Math.min(1,(now-t0)/dur),ease=1-Math.pow(1-p,3),val=target*ease;
      el.textContent=pre+(dec?val.toFixed(dec):Math.round(val).toLocaleString())+suf;
      if(p<1)requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(entries){
      entries.forEach(function(en){
        if(en.isIntersecting){
          en.target.classList.add('sw-in');
          en.target.querySelectorAll('[data-sw-count]').forEach(animateCount);
          if(en.target.hasAttribute('data-sw-count'))animateCount(en.target);
          io.unobserve(en.target);
        }
      });
    },{threshold:0.12});
    document.querySelectorAll('[data-sw-reveal],[data-sw-count]').forEach(function(el){io.observe(el);});
  } else {
    document.querySelectorAll('[data-sw-reveal]').forEach(function(el){el.classList.add('sw-in');});
    document.querySelectorAll('[data-sw-count]').forEach(animateCount);
  }

  window.swToggleAI=function(force){
    var d=document.getElementById('sw-ai-drawer');if(!d)return;
    d.style.display=(typeof force==='boolean'?force:d.style.display!=='block')?'block':'none';
  };
  window.swSendAI=function(msg){
    var inp=document.getElementById('sw-ai-q'),log=document.getElementById('sw-ai-log');
    var q=(msg||(inp?inp.value:'')).trim();if(!q||!log)return;
    if(inp)inp.value='';
    log.innerHTML+='<div style="text-align:right;margin:7px 0"><span style="display:inline-block;background:var(--accent);color:var(--accent-fg);padding:7px 11px;border-radius:10px;font-size:13px">'+q.replace(/</g,'&lt;')+'</span></div>';
    var ctx=window.__SW_AI_CTX||{name:'our team',phone:'',email:'',niche:''};
    var ans='Thanks for reaching out to '+ctx.name+'! Call '+ctx.phone+' or submit the instant quote form for a rapid response.';
    if(/price|cost|quote|usd|rate|financ/i.test(q))ans='We provide transparent upfront USD quotes tailored to your exact scope. Use the interactive estimator on this page or share your email for a firm estimate from '+ctx.name+'.';
    else if(/book|slot|today|schedule|appointment|emergenc/i.test(q))ans='Priority slots are open! Call '+ctx.phone+' directly or leave your preferred window in the form above — our team confirms in under 15 minutes.';
    else if(/warrant|insur|licen|review/i.test(q))ans=ctx.name+' stands behind every engagement with clear documentation, vetted specialists, and verified client outcomes. Ask for our full spec sheet at '+ctx.email+'.';
    setTimeout(function(){
      log.innerHTML+='<div style="background:var(--bg-2);border:1px solid var(--border);padding:8px 11px;border-radius:10px;margin-bottom:7px;font-size:13px">'+ans+'</div>';
      log.scrollTop=log.scrollHeight;
    },180);
  };
})();
"""
