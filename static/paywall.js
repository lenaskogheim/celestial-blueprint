/* The buy box after the free preview, shared by /reading, /love, /purpose and /shadow.
   1. "You told me": their quiz answer, and the chapters that answer it (fixed rules, no AI).
   2. The real cover of an example report.
   3. Every chapter with a plain line on what it gives them. */
(function () {
  var THEME = {
    love:    { main:'#F4A9C0', soft:'#F9D6E1', deep:'#AA3157', title:'Love Blueprint' },
    purpose: { main:'#F5B47A', soft:'#FBE3C6', deep:'#C04C2D', title:'Purpose Blueprint' },
    shadow:  { main:'#CDB6EC', soft:'#EAE0FA', deep:'#5B3FA8', title:'Shadow Blueprint' }
  };
  var CHAPTERS = {
    love: [
      ['Your Love Signature', 'the thread that runs through how you love'],
      ['How You Love: Venus', 'what draws you in, and what you give'],
      ['What You Desire: Mars', 'how you go after what you want, and what switches you on or off'],
      ['What You Need to Feel Safe: The Moon', 'the needs you may never have said out loud'],
      ['The 5th House: Romance, Play, and How You Date', 'how you flirt, date and let yourself enjoy it'],
      ['The Partner You Seek: 7th House', 'the kind of person who truly fits you'],
      ['The Pattern You Keep Repeating', 'why the same dynamic keeps showing up, and what it protects'],
      ['What Happens When Love Goes Deep: 8th House', 'what real closeness stirs up in you'],
      ['Your Love Language From the Chart', 'how you show love, and how you need to receive it'],
      ['A Message From Your Chart', 'a personal note, written for you'],
      ['Your First Three Steps', 'three concrete things to do next']
    ],
    purpose: [
      ["Your Soul's Signature", 'the core of who you are, in plain words'],
      ['Your IC: Where You Come From', 'the roots that still shape your choices'],
      ['Your Life Purpose', 'the direction your chart keeps pointing to'],
      ['Your Career Path & Calling', 'your vocation, daily work, money and reputation'],
      ['Careers That Fit Your Chart', 'specific kinds of work that suit you'],
      ['Your Unique Gifts', 'the strengths you tend to undervalue'],
      ['Your Greatest Challenges', 'the patterns that hold you back, and why'],
      ['Your Business & Personal Brand Blueprint', 'your style, your voice and the platforms that fit you'],
      ['A Message From Your Chart', 'a personal note, written for you'],
      ['Your First Three Steps', 'three concrete things to do next']
    ],
    shadow: [
      ['Your Shadow Signature', 'the hidden side of you, named without judgement'],
      ['The Wound: Chiron', 'where it hurts, and the gift inside it'],
      ['The Pattern: South Node & Saturn', 'where your reactions started, and why they once made sense'],
      ['The Hidden Room: The 12th House', 'what runs below your awareness'],
      ['The Transformer: Pluto', 'where your deepest power is waiting'],
      ['How Your Shadow Speaks', 'your triggers, named in everyday moments'],
      ['The Hidden Gift', 'what your shadow has been protecting'],
      ['A Message From Your Shadow', 'a personal note, written for you'],
      ['Your Integration Practices', 'three practices: for your mind, your body and your relationships']
    ]
  };
  /* quiz situation -> the chapters that speak to it most directly (positions in CHAPTERS) */
  var FOCUS = {
    love:    { 'same-relationship':[6,5,10], 'unavailable':[3,5,6], 'pull-away':[7,3,10], 'recognise-early':[5,4,10], 'in-relationship':[1,2,8], 'other':[0,6,10] },
    purpose: { 'is-this-it':[2,0,9], 'behind':[6,3,9], 'cant-name-it':[2,4,5], 'business':[7,4,9], 'safe-option':[6,1,9], 'other':[2,4,9] },
    shadow:  { 'same-reaction':[5,2,8], 'too-sensitive':[1,6,8], 'apologising':[2,5,8], 'inner-work':[3,4,8], 'look-away':[4,6,8], 'other':[0,6,8] }
  };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;' }[c]; }); }
  function css() {
    if (document.getElementById('pwStyle')) return;
    var st = document.createElement('style'); st.id = 'pwStyle';
    st.textContent =
      '.pw-you{margin:1.6rem 0 1.4rem;padding:1.3rem 1.4rem 1.1rem;border:2px solid #1E1416;border-radius:18px;background:var(--pw-soft);text-align:left}' +
      '.pw-label{display:inline-block;padding:.22rem .7rem;border:2px solid #1E1416;border-radius:999px;background:var(--pw-main);font-weight:800;font-size:.72rem;letter-spacing:.06em;text-transform:uppercase}' +
      '#paywallBlock .pw-quote{margin:.8rem 0 .7rem;font-family:"Playfair Display",Georgia,serif;font-style:italic;font-size:1.08rem;line-height:1.55}' +
      '#paywallBlock .pw-lead{margin:0 0 .5rem;font-size:.95rem;line-height:1.55}' +
      '.pw-ch{padding:.45rem 0;border-top:1px solid rgba(30,20,22,.15);font-size:.95rem;line-height:1.45}' +
      '.pw-ch:first-of-type{border-top:0}' +
      '.pw-ch b{display:block;font-weight:700}' +
      '.pw-ch span{color:#4A3A3D}' +
      '.pw-peek{display:flex;gap:1.1rem;align-items:center;margin:1.4rem 0 1.2rem;text-align:left}' +
      '.pw-peek a{flex:0 0 auto;display:block;width:118px;border:2px solid #1E1416;border-radius:10px;overflow:hidden;box-shadow:4px 4px 0 #1E1416;background:#fff}' +
      '.pw-peek img{display:block;width:100%;height:auto}' +
      '#paywallBlock .pw-peek p{margin:0;font-size:.95rem;line-height:1.55}' +
      '.pw-peek small{display:block;margin-top:.35rem;font-size:.8rem;color:#6A5A5D}' +
      '.pw-all{margin:0 0 1.5rem;text-align:left}' +
      '.pw-all summary{cursor:pointer;font-weight:700;padding:.4rem 0}' +
      '.pw-all .section-label{margin-top:.2rem}';
    document.head.appendChild(st);
  }
  function list(kind, idx) {
    return idx.map(function (i) { var c = CHAPTERS[kind][i]; return '<div class="pw-ch"><b>' + esc(c[0]) + '</b><span>' + esc(c[1]) + '</span></div>'; }).join('');
  }
  /* opts.quote: their own words or the situation they picked; opts.situation: the quiz id */
  window.paywallExtras = function (kind, opts) {
    var t = THEME[kind]; if (!t) return '';
    css(); opts = opts || {};
    var all = CHAPTERS[kind].map(function (_, i) { return i; });
    var html = '<div style="--pw-main:' + t.main + ';--pw-soft:' + t.soft + '">';
    var focus = (FOCUS[kind] || {})[opts.situation] || (opts.quote ? FOCUS[kind]['other'] : null);
    if (opts.quote && focus) {
      html += '<div class="pw-you"><span class="pw-label">You told me</span>' +
        '<p class="pw-quote">&ldquo;' + esc(opts.quote) + '&rdquo;</p>' +
        '<p class="pw-lead">Your full report is written with this in mind. These chapters speak to it most directly:</p>' +
        list(kind, focus) + '</div>';
    }
    html += '<div class="pw-peek"><a href="/static/sample/' + kind + '-cover.jpg" target="_blank" rel="noopener" aria-label="See the example cover bigger">' +
      '<img src="/static/sample/' + kind + '-cover.jpg" alt="Cover of an example ' + t.title + ', with the chart wheel and placements" loading="lazy" width="794" height="1123"></a>' +
      '<p><strong>' + CHAPTERS[kind].length + ' chapters, written for your chart</strong>, as a designed PDF you keep.<small>Example cover. Yours carries your own name, chart wheel and placements.</small></p></div>';
    var inner = '<div class="section-label">All ' + CHAPTERS[kind].length + ' chapters in your full report</div>' + list(kind, all);
    html += (opts.quote && focus)
      ? '<details class="pw-all"><summary>See all ' + CHAPTERS[kind].length + ' chapters</summary>' + inner + '</details>'
      : '<div class="pw-all">' + inner + '</div>';
    return html + '</div>';
  };
})();
