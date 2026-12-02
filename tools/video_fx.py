"""Motion for the demo video: animated graphic scenes, and effects laid over the live app.

Used by make_video.py. Everything here runs in the page: CSS transitions and keyframes do the moving,
and small helpers (window.fx) zoom the app, move a cursor, ring what matters and light up the API in use.
"""
from __future__ import annotations

W, H = 1664, 936

# ------------------------------------------------------------------ helpers injected into every page
FX = r"""
(() => {
  if (window.fx) return;
  const css = document.createElement('style');
  css.textContent = `
  #fx-cursor{position:fixed;z-index:2147483646;width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;
    background:rgba(249,115,22,.9);border:3px solid #fff;box-shadow:0 4px 14px rgba(0,0,0,.35);left:50%;top:60%;opacity:0;
    transition:left .6s cubic-bezier(.3,.7,.2,1),top .6s cubic-bezier(.3,.7,.2,1),opacity .3s;pointer-events:none}
  #fx-cursor.tap{animation:fxtap .45s ease-out}
  @keyframes fxtap{0%{box-shadow:0 0 0 0 rgba(249,115,22,.7)}100%{box-shadow:0 0 0 34px rgba(249,115,22,0)}}
  .fx-ring{position:fixed;z-index:2147483645;border:3.5px solid #F97316;border-radius:14px;pointer-events:none;
    box-shadow:0 0 0 6px rgba(249,115,22,.18);opacity:0;transform:scale(1.06);animation:fxin .45s ease-out forwards,fxpulse 1.5s .45s ease-in-out infinite}
  .fx-ring.out{animation:fxout .4s ease-in forwards}
  @keyframes fxin{to{opacity:1;transform:scale(1)}} @keyframes fxout{to{opacity:0;transform:scale(1.04)}}
  @keyframes fxpulse{50%{box-shadow:0 0 0 12px rgba(249,115,22,.07)}}
  .fx-label{position:absolute;left:-3px;bottom:calc(100% + 8px);white-space:nowrap;background:#F97316;color:#fff;
    font:700 17px/1.2 Inter,Segoe UI,sans-serif;padding:7px 13px;border-radius:9px;box-shadow:0 6px 18px rgba(0,0,0,.25)}
  .fx-label.below{bottom:auto;top:calc(100% + 8px)}
  #fx-flow{position:fixed;z-index:2147483644;left:50%;bottom:14px;transform:translateX(-50%);display:flex;align-items:center;gap:7px;
    background:rgba(11,27,43,.94);padding:9px 14px;border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.35);
    font:600 14.5px/1 Inter,Segoe UI,sans-serif;white-space:nowrap;opacity:0;transition:opacity .4s}
  #fx-flow.on{opacity:1}
  #fx-flow b{font-weight:600;color:#64748B;padding:8px 11px;border-radius:9px;background:rgba(255,255,255,.06);transition:all .45s}
  #fx-flow b.lit{color:#0B1B2B;background:#34D399;box-shadow:0 0 0 4px rgba(52,211,153,.25)}
  #fx-flow b.now{animation:fxnow 1s ease-in-out infinite}
  #fx-flow b.bad{color:#fff;background:#DC2626;box-shadow:0 0 0 4px rgba(220,38,38,.25)}
  @keyframes fxnow{50%{box-shadow:0 0 0 9px rgba(52,211,153,.12)}}
  #fx-flow i{width:16px;height:2px;background:#334155;border-radius:2px}
  #fx-flow span{color:#94A3B8;font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;margin:0 4px 0 2px}`;
  document.head.appendChild(css);
  const host = () => document.querySelector('dialog[open]') || document.body;
  const find = (sel, text) => [...document.querySelectorAll(sel)].find(e => !text ||
    ((e.getAttribute('aria-label') || '') + ' ' + e.textContent).includes(text));
  const wait = ms => new Promise(r => setTimeout(r, ms));

  function zoom(sel, scale = 1.4, text) {            // zoom the app in on one element, or back out with no arguments
    const root = document.getElementById('root');
    if (!root) return;
    root.style.transition = 'transform 1s cubic-bezier(.3,.7,.2,1)';
    root.style.transformOrigin = '0 0';
    const el = sel && find(sel, text);
    if (!el) { root.style.transform = 'none'; return; }
    root.style.transform = 'none';
    const r = el.getBoundingClientRect();
    const tx = Math.min(0, Math.max(innerWidth * (1 - scale), innerWidth / 2 - (r.left + r.width / 2) * scale));
    const ty = Math.min(0, Math.max(innerHeight * (1 - scale), innerHeight / 2 - (r.top + r.height / 2) * scale));
    root.getBoundingClientRect();
    root.style.transform = `translate(${tx}px,${ty}px) scale(${scale})`;
  }
  function ring(sel, text, label, ms = 3200, below = false) {   // an orange outline, with an optional label
    const el = find(sel, text);
    if (!el) return false;
    const r = el.getBoundingClientRect();
    const d = document.createElement('div');
    d.className = 'fx-ring';
    Object.assign(d.style, {left: r.left - 7 + 'px', top: r.top - 7 + 'px', width: r.width + 14 + 'px', height: r.height + 14 + 'px'});
    if (label) { const l = document.createElement('span'); l.className = 'fx-label' + (below || r.top < 70 ? ' below' : ''); l.textContent = label; d.appendChild(l); }
    host().appendChild(d);
    setTimeout(() => d.classList.add('out'), ms);
    setTimeout(() => d.remove(), ms + 450);
    return true;
  }
  async function click(sel, text) {                    // move the cursor there, tap, then really click
    const el = find(sel, text);
    if (!el) return false;
    let c = document.getElementById('fx-cursor');
    if (!c || c.parentNode !== host()) { c?.remove(); c = document.createElement('div'); c.id = 'fx-cursor'; host().appendChild(c); await wait(30); }
    const r = el.getBoundingClientRect();
    c.style.opacity = 1; c.style.left = r.left + r.width / 2 + 'px'; c.style.top = r.top + r.height / 2 + 'px';
    await wait(680);
    c.classList.add('tap'); setTimeout(() => c.classList.remove('tap'), 460);
    setTimeout(() => { c.style.opacity = 0; }, 900);
    el.click();
    return true;
  }
  function flow(items, lit = [], now = -1, bad = -1) { // the strip that shows which signal is firing
    let f = document.getElementById('fx-flow');
    if (!f || f.parentNode !== host()) { f?.remove(); f = document.createElement('div'); f.id = 'fx-flow'; host().appendChild(f); }
    if (f.dataset.items !== items.join('|')) {
      f.dataset.items = items.join('|');
      f.innerHTML = '<span>Signals</span>' + items.map(t => `<b>${t}</b>`).join('<i></i>');
    }
    [...f.querySelectorAll('b')].forEach((b, i) => {
      b.className = (i === bad ? 'bad' : lit.includes(i) || i === now ? 'lit' : '') + (i === now ? ' now' : '');
    });
    requestAnimationFrame(() => f.classList.add('on'));
  }
  function count(id, to, ms = 1100, suffix = '', prefix = '') {
    const el = document.getElementById(id), start = performance.now();
    const tick = t => { const k = Math.min(1, (t - start) / ms), e = 1 - Math.pow(1 - k, 3);
      el.textContent = prefix + Math.round(to * e).toLocaleString('en-AU') + suffix; if (k < 1) requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  }
  const on = (sel, cls = 'on') => document.querySelectorAll(sel).forEach(e => e.classList.add(cls));
  const off = (sel, cls = 'on') => document.querySelectorAll(sel).forEach(e => e.classList.remove(cls));
  const scrollBy = (sel, y) => document.querySelector(sel)?.scrollBy({top: y, behavior: 'smooth'});
  window.fx = {zoom, ring, click, flow, count, on, off, scrollBy, find};
})();
"""

FONTS = """
@font-face{font-family:Inter;src:url(BASE/assets/inter-latin-wght-normal-C2S99t-D.woff2) format('woff2');font-weight:100 900}
@font-face{font-family:ISerif;src:url(BASE/assets/instrument-serif-latin-400-normal-DnYpCC2O.woff2) format('woff2')}
@font-face{font-family:ISerif;font-style:italic;src:url(BASE/assets/instrument-serif-latin-400-italic-DKMiL14s.woff2) format('woff2')}
"""

CSS = """
*{box-sizing:border-box;margin:0}
body{width:1664px;height:936px;overflow:hidden;font-family:Inter,Segoe UI,sans-serif;color:#0B1B2B;
 background:radial-gradient(1000px 560px at 92% -8%,#D1FAE5 0,rgba(209,250,229,0) 70%),#F7F7F4;display:flex;align-items:center}
.wrap{zoom:1.38;width:1206px;padding:0 58px}
h1{font-family:ISerif,Georgia,serif;font-weight:400;font-size:88px;line-height:1.02;letter-spacing:-.01em}
h2{font-family:ISerif,Georgia,serif;font-weight:400;font-size:64px;line-height:1.06}
em{color:#047857}
.k{font-size:18px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#047857}
.card{background:#fff;border-radius:26px;padding:30px 34px;border:1px solid #E2E8F0;box-shadow:0 1px 2px rgba(11,27,43,.05),0 8px 28px rgba(11,27,43,.07)}
.ink{background:#0B1B2B;color:#fff;border-color:#0B1B2B}
.n{font-size:104px;font-weight:650;letter-spacing:-.035em;line-height:1;font-variant-numeric:tabular-nums}
.t{margin-top:12px;font-size:25px;line-height:1.3;color:#334155}
.s{margin-top:10px;font-size:15px;color:#94A3B8}
.pop{opacity:0;transform:translateY(26px) scale(.97);transition:opacity .6s ease,transform .7s cubic-bezier(.2,.9,.2,1)}
.pop.on{opacity:1;transform:none}
.grid{display:grid;gap:24px}
"""


def page_html(base: str, body: str, extra_css: str = "") -> str:
    return (f"<!doctype html><meta charset=utf-8><style>{FONTS.replace('BASE', base)}{CSS}{extra_css}</style>"
            f"<div class=wrap>{body}</div>")


# ------------------------------------------------------------------ the animated graphic scenes
HOOK_CSS = """
.hook{display:grid;grid-template-columns:1.05fr 1fr;gap:60px;align-items:center}
.town{position:relative;background:#fff;border-radius:30px;padding:34px 34px 30px;border:1px solid #E2E8F0;box-shadow:0 10px 40px rgba(11,27,43,.08);transition:background .8s}
.dots{display:grid;grid-template-columns:repeat(9,1fr);gap:15px;margin-top:26px}
.dot{aspect-ratio:1;border-radius:50%;background:#10B981;transition:background .6s,transform .6s,box-shadow .6s}
.down .dot{background:#CBD5E1;transform:scale(.82)}
.back .dot.stuck{background:#DC2626;transform:scale(1.12);animation:stuck 1.1s ease-in-out infinite}
@keyframes stuck{50%{box-shadow:0 0 0 12px rgba(220,38,38,.14)}}
.tower{display:flex;align-items:center;gap:18px}
.mast{width:14px;height:74px;background:#0B1B2B;border-radius:4px;position:relative}
.mast:before,.mast:after{content:"";position:absolute;left:50%;top:6px;border:5px solid #10B981;border-color:#10B981 transparent transparent;border-radius:50%;
 width:64px;height:64px;margin-left:-37px;margin-top:-30px;animation:wave 1.6s ease-out infinite;transition:border-color .5s}
.mast:after{width:110px;height:110px;margin-left:-60px;margin-top:-52px;animation-delay:.5s}
@keyframes wave{0%{opacity:0;transform:scale(.6)}40%{opacity:1}100%{opacity:0;transform:scale(1.15)}}
.down .mast:before,.down .mast:after{animation:none;opacity:.25;border-color:#DC2626 transparent transparent}
.state{font-size:26px;font-weight:650;transition:color .5s}
.state small{display:block;font-size:17px;font-weight:500;color:#64748B;margin-top:3px}
.down .state{color:#B91C1C}.back .state{color:#065F46}
.chips{display:flex;flex-direction:column;gap:14px;margin-top:38px}
.chip{font-size:29px;padding:16px 24px;border-radius:18px;background:#fff;border:1px solid #E2E8F0;width:fit-content;box-shadow:0 4px 16px rgba(11,27,43,.06)}
.chip b{font-weight:650}
"""
HOOK = """<div class=hook>
 <div><div class=k>Team NovaSync · Telstra IoT Fest 2026</div>
  <h1 style="margin-top:22px"><span id=c1>0</span>+ Australians rely on a <em>personal alarm</em>.</h1>
  <div class=chips><div class="chip pop" id=h1><b>Mostly older people.</b> Many live alone.</div>
   <div class="chip pop" id=h2><b>A SIM inside each one.</b> No network, no alarm.</div></div>
  <div class=s style="margin-top:26px">Source: Personal Emergency Response Services Ltd, industry body: "more than 300,000 vulnerable Australians".</div></div>
 <div class=town id=town><div class=tower><div class=mast></div>
   <div class=state id=st>Mobile network up<small>every alarm can call for help</small></div></div>
  <div class=dots id=dots></div></div>
</div>"""

NUMBERS_CSS = """
.phones{display:grid;grid-template-columns:repeat(18,1fr);gap:7px;margin-top:16px}
.ph{height:20px;border-radius:6px;background:#FDE68A;opacity:.25;transform:scale(.6);transition:all .25s}
.ph.on{opacity:1;transform:none;background:#D97706}
.quote{display:flex;align-items:center;gap:34px;margin-top:24px}
"""
NUMBERS = """<div class=k>How serious is it</div>
<h2 style="margin-top:12px">Outages happen. The response is a <em>phone list</em>.</h2>
<div class=grid style="grid-template-columns:1fr 1fr 1.25fr;margin-top:34px">
 <div class="card pop" id=n1><div class=n><span id=v1>0</span> h</div><div class=t>one national mobile outage, September 2025</div><div class=s>Optus, 18 Sep 2025</div></div>
 <div class="card pop" id=n2><div class=n id=v2>0</div><div class=t>welfare checks in one day after a Telstra outage</div><div class=s>Telstra, 8 Jul 2026</div></div>
 <div class="card pop" id=n3 style="background:#FEF3C7;border-color:#FDE68A"><div class=n style="color:#92400E" id=v3>0</div>
  <div class=t>phone calls for one suburb</div><div class=phones id=phones></div></div>
</div>
<div class="card ink pop quote" id=n4><div style="font-family:ISerif;font-size:58px;line-height:1.05;flex:1">"Please switch it off and on."</div>
 <div class=t style="margin:0;flex:1;color:#CBD5E1">What a provider says when one alarm goes quiet on an ordinary day. Whatever is actually wrong.</div></div>"""

IDEA_CSS = """
.cause{position:relative;text-align:center;padding:30px 26px 28px}
.cause .ic{font-size:60px;line-height:1}
.cause .nm{font-size:31px;font-weight:650;margin-top:12px}
.try{display:inline-block;margin-top:18px;font-size:23px;font-weight:600;color:#64748B;padding:9px 18px;border-radius:12px;background:#F1F5F9;position:relative;transition:all .5s}
.try:after{content:"";position:absolute;left:8%;right:8%;top:50%;height:4px;background:#DC2626;border-radius:3px;transform:scaleX(0);transform-origin:left;transition:transform .5s}
.cause.no .try{color:#B91C1C;background:#FEE2E2}.cause.no .try:after{transform:scaleX(1)}
.fix{display:block;margin:14px auto 0;width:fit-content;font-size:24px;font-weight:650;color:#065F46;background:#D1FAE5;padding:10px 18px;border-radius:12px;
 opacity:0;transform:translateY(16px);transition:all .6s cubic-bezier(.2,.9,.2,1)}
.cause.yes .fix{opacity:1;transform:none}
.steps{display:grid;grid-template-columns:1fr 1fr 1fr;gap:18px;margin-top:28px}
.step{font-size:27px;font-weight:650;padding:22px 26px;border-radius:20px;background:#fff;border:2px solid #E2E8F0;color:#94A3B8;transition:all .5s}
.step small{display:block;font-size:14px;letter-spacing:.12em;text-transform:uppercase;margin-bottom:6px}
.step.on{background:#0B1B2B;border-color:#0B1B2B;color:#fff;transform:translateY(-6px);box-shadow:0 14px 34px rgba(11,27,43,.25)}
.step.on small{color:#6EE7B7}
"""
IDEA = """<div class=k>The idea</div>
<h2 style="margin-top:12px">One phone script. <em>Three different problems.</em></h2>
<div class=grid style="grid-template-columns:1fr 1fr 1fr;margin-top:30px">
 <div class="card cause pop on" id=c1><div class=ic>🚫</div><div class=nm>Suspended SIM</div><span class=try>Restart it?</span><span class=fix>Fix the SIM with Telstra</span></div>
 <div class="card cause pop on" id=c2><div class=ic>🪫</div><div class=nm>Flat battery</div><span class=try>Restart it?</span><span class=fix>Charge it</span></div>
 <div class="card cause pop on" id=c3><div class=ic>🔁</div><div class=nm>Stale connection</div><span class=try>Restart it?</span><span class=fix>The network clears it</span></div>
</div>
<div class=steps><div class=step id=s1><small>1</small>Ask the network first</div><div class=step id=s2><small>2</small>Take the step that can work</div>
 <div class=step id=s3><small>3</small>Make the alarm prove it is back</div></div>"""

ARCH_CSS = """
.flowgrid{display:grid;grid-template-columns:1.25fr 90px 1fr 90px 1fr 90px .95fr;align-items:center;margin-top:30px}
.api{font-size:20px;padding:12px 16px;border-radius:14px;background:#fff;border:2px solid #E2E8F0;color:#94A3B8;margin:9px 0;transition:all .45s;display:flex;justify-content:space-between;gap:10px}
.api b{font-weight:650;color:inherit}.api span{font-size:14.5px}
.api.on{border-color:#10B981;color:#0B1B2B;box-shadow:0 6px 20px rgba(16,185,129,.18);transform:translateX(8px)}
.api.on span{color:#047857}
.pipe{height:8px;border-radius:5px;background:#E2E8F0;position:relative;overflow:hidden}
.pipe.on{background:repeating-linear-gradient(90deg,#10B981 0 14px,#A7F3D0 14px 28px);background-size:28px 8px;animation:run .5s linear infinite}
@keyframes run{to{background-position:28px 0}}
.box{border-radius:24px;padding:26px 24px;background:#fff;border:2px solid #E2E8F0;color:#94A3B8;transition:all .5s;min-height:290px}
.box .hd{font-size:15px;font-weight:700;letter-spacing:.12em;text-transform:uppercase}
.box .big{font-size:33px;font-weight:650;line-height:1.12;margin-top:10px}
.box .li{font-size:19px;line-height:1.5;margin-top:12px}
.box.on{color:#0B1B2B;border-color:#10B981;box-shadow:0 14px 40px rgba(16,185,129,.2);transform:translateY(-6px)}
.box.on .hd{color:#047857}
.box.dark.on{background:#0B1B2B;color:#fff;border-color:#0B1B2B}.box.dark.on .hd{color:#6EE7B7}
.priv{margin-top:26px;font-size:23px;display:flex;gap:16px;align-items:center}
.lock{font-size:36px}
"""
ARCH = """<div class=k>The logic we built</div>
<h2 style="margin-top:10px">Signal → <em>Diagnosis</em> → Action → <em>Proof</em></h2>
<div class=flowgrid>
 <div><div class=api id=a1><b>Network Availability</b><span>outage here?</span></div>
  <div class=api id=a2><b>Loss of Connectivity</b><span>which SIM dropped</span></div>
  <div class=api id=a3><b>Location Verification</b><span>in the outage?</span></div>
  <div class=api id=a4><b>Location Retrieval</b><span>roughly where</span></div>
  <div class=api id=a5><b>IoT Connectivity Service</b><span>SIM active?</span></div>
  <div class=api id=a6><b>Control Center session</b><span>stale session?</span></div></div>
 <div class=pipe id=p1></div>
 <div class=box id=b1><div class=hd>Diagnosis</div><div class=big>Whose problem is it?</div><div class=li>network · SIM · stale session · device · power</div></div>
 <div class=pipe id=p2></div>
 <div class=box id=b2><div class=hd>Action</div><div class=big>The one step that can work</div><div class=li>reconnect · command · charge · SIM fix · technician</div></div>
 <div class=pipe id=p3></div>
 <div class="box dark" id=b3><div class=hd>Proof</div><div class=big>A fresh test that reached a person</div></div>
</div>
<div class="card pop priv" id=pv><span class=lock>🔒</span><span><b>Telstra only sees SIM numbers and areas.</b> Names, addresses and risk flags stay with the alarm provider.</span></div>"""

MONEY_CSS = """
.bar{height:74px;border-radius:16px;display:flex;align-items:center;padding:0 24px;font-size:30px;font-weight:650;white-space:nowrap;width:0;overflow:hidden;transition:width 1.6s cubic-bezier(.2,.8,.2,1)}
.lab{font-size:22px;color:#475569;margin:20px 0 9px;font-weight:600}
.earn{display:flex;gap:14px;margin-top:22px}
.earn div{flex:1;font-size:22px;font-weight:600;padding:16px 20px;border-radius:16px;background:#0B1B2B;color:#fff}
"""
MONEY = """<div class=k>Who pays, and why Telstra</div>
<h2 style="margin-top:10px">A small add-on replaces <em>hundreds of staff hours</em>.</h2>
<div class=grid style="grid-template-columns:1.5fr 1fr;margin-top:26px;align-items:start">
 <div class=card><div class=lab style="margin-top:0">Phone every client after one outage · 2,000 clients</div>
  <div class=bar id=m1 style="background:#FDE68A;color:#92400E">about <span id=mh style="margin:0 8px">0</span> staff hours</div>
  <div class=lab>With CheckBack · only the alarms that need a person</div>
  <div class=bar id=m2 style="background:#A7F3D0;color:#065F46">a fraction</div>
  <div class=s>Estimate: about 6 minutes a call. In our demo outage 53 calls became 6 people.</div></div>
 <div class="card pop" id=m3 style="background:#D1FAE5;border-color:#A7F3D0;text-align:center"><div class=n style="color:#065F46;font-size:96px">50c–$1</div>
  <div class=t style="color:#065F46">per alarm, per month<br>on top of the Telstra IoT SIM</div><div class=s style="color:#047857">our estimate, to be tested in a pilot</div></div>
</div>
<div class=earn><div class=pop id=e1>Telstra earns the add-on</div><div class=pop id=e2>API calls on every silent alarm</div><div class=pop id=e3>Alarm fleets move onto Telstra</div></div>"""

CLOSE_CSS = """
.cmp{display:grid;grid-template-columns:1.15fr 1fr 1.1fr;font-size:26px;border-top:1px solid #E2E8F0}
.cmp>div{padding:17px 20px}.cmp.hd{border-top:0;font-size:15px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#64748B}
.cmp .no{color:#94A3B8}.cmp .yes{color:#065F46;font-weight:650;opacity:0;transform:translateX(-14px);transition:all .55s}
.cmp.on .yes{opacity:1;transform:none}
.three{display:grid;grid-template-columns:1fr 1fr 1.3fr;gap:20px;margin-top:22px}
.three div{font-size:25px;padding:22px 26px;border-radius:20px}
"""
CLOSE = """<div class=k>What is different</div>
<h2 style="margin-top:10px">Others notice the silence. CheckBack <em>names the cause</em>, fixes it, and <em>proves</em> it.</h2>
<div class=card style="margin-top:24px;padding:8px 14px">
 <div class="cmp hd"><div></div><div>Outage and heartbeat tools</div><div>CheckBack</div></div>
 <div class=cmp id=r1><div>Says why this alarm is silent</div><div class=no>No</div><div class=yes>✓ From network evidence</div></div>
 <div class=cmp id=r2><div>Picks the step that can work</div><div class=no>Same restart for all</div><div class=yes>✓ And skips the rest</div></div>
 <div class=cmp id=r3><div>Proves the alarm works again</div><div class=no>Reconnected is enough</div><div class=yes>✓ A fresh test that reached a person</div></div>
</div>
<div class=three><div class=pop id=t1 style="background:#D1FAE5;color:#065F46"><b>Providers</b><br>6 people instead of 53 calls</div>
 <div class=pop id=t2 style="background:#D1FAE5;color:#065F46"><b>Families</b><br>peace of mind, with proof</div>
 <div class="pop ink" id=t3><b>Our ask</b><br>a three-month pilot with one Victorian provider</div></div>
<div class=s style="margin-top:18px">Team NovaSync · Rashi Verma · Shivendra Prasad · Sonal Verma · github.com/Rashi101-sketch/CheckBack</div>"""

GRAPHICS = {"hook": (HOOK, HOOK_CSS), "numbers": (NUMBERS, NUMBERS_CSS), "idea": (IDEA, IDEA_CSS),
            "arch": (ARCH, ARCH_CSS), "money": (MONEY, MONEY_CSS), "close": (CLOSE, CLOSE_CSS)}

# What happens at which fraction of each scene's narration. Each entry is JavaScript run in the page.
GRAPHIC_CUES = {
    "hook": [
        (0.0, """const d=document.getElementById('dots');for(let i=0;i<54;i++){const e=document.createElement('div');e.className='dot'+([7,16,22,31,40,47].includes(i)?' stuck':'');e.style.transitionDelay=(Math.random()*.7)+'s';d.appendChild(e)}"""),
        (0.02, "fx.count('c1',300000,1500)"),
        (0.27, "fx.on('#h1')"), (0.44, "fx.on('#h2')"),
        (0.58, "document.getElementById('town').classList.add('down');document.getElementById('st').innerHTML='Mobile outage<small>every alarm here goes silent</small>'"),
        (0.80, "const t=document.getElementById('town');t.classList.remove('down');t.classList.add('back');document.getElementById('st').innerHTML='Network restored<small>but 6 alarms are still silent. Which ones?</small>'"),
    ],
    "numbers": [
        (0.0, "const p=document.getElementById('phones');for(let i=0;i<54;i++){const e=document.createElement('div');e.className='ph';p.appendChild(e)}document.querySelectorAll('.ph')[53].style.visibility='hidden'"),
        (0.04, "fx.on('#n1');fx.count('v1',13,900)"),
        (0.22, "fx.on('#n2');fx.count('v2',395,1200)"),
        (0.46, "fx.on('#n3');fx.count('v3',53,1500);document.querySelectorAll('.ph').forEach((e,i)=>setTimeout(()=>e.classList.add('on'),200+i*30))"),
        (0.70, "fx.on('#n4')"),
    ],
    "idea": [
        (0.06, "fx.on('#c1','no')"), (0.22, "fx.on('#c2','no')"), (0.30, "fx.on('#c3','no')"),
        (0.38, "['c1','c2','c3'].forEach((c,i)=>setTimeout(()=>fx.on('#'+c,'yes'),i*260))"),
        (0.55, "fx.on('#s1')"), (0.70, "fx.on('#s2')"), (0.85, "fx.on('#s3')"),
    ],
    "arch": [
        (0.03, "['a1','a2','a3','a4','a5','a6'].forEach((a,i)=>setTimeout(()=>fx.on('#'+a),i*330))"),
        (0.26, "fx.on('#p1')"), (0.40, "fx.on('#b1')"), (0.47, "fx.on('#p2');setTimeout(()=>fx.on('#b2'),350)"),
        (0.56, "fx.on('#p3');setTimeout(()=>fx.on('#b3'),350)"), (0.66, "fx.on('#pv')"),
    ],
    "money": [
        (0.12, "document.getElementById('m1').style.width='100%';fx.count('mh',200,1600)"),
        (0.38, "document.getElementById('m2').style.width='22%'"),
        (0.52, "fx.on('#m3')"), (0.80, "['e1','e2','e3'].forEach((e,i)=>setTimeout(()=>fx.on('#'+e),i*260))"),
    ],
    "close": [
        (0.15, "fx.on('#r1')"), (0.26, "fx.on('#r2')"), (0.38, "fx.on('#r3')"),
        (0.50, "fx.on('#t1')"), (0.62, "fx.on('#t2')"), (0.76, "fx.on('#t3')"),
    ],
}

# The strip of signals shown over the app, in the order they fire.
SIGNALS = ["Outage record", "Loss of Connectivity", "Location check", "SIM record", "Session", "Diagnosis", "Action", "Proof"]


def flow(lit: list[int], now: int = -1, bad: int = -1) -> str:
    return f"fx.flow({SIGNALS!r},{lit!r},{now},{bad})"
