<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SWI | Genesis 4 Interactive</title>
<style>
:root{
--bg:#080d19;--panel:#121d31;--card:#1c2b43;
--text:#edf3ff;--muted:#a9b8d0;
--orange:#ff9f43;--blue:#55b8ff;--green:#54d6a0;
}
body.light{
--bg:#f2f5fa;--panel:#fff;--card:#e7edf6;
--text:#17243a;--muted:#53647c;
--orange:#b85b00;--blue:#006bb6;--green:#087a52;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);
font:16px/1.65 Arial,sans-serif}
header{text-align:center;padding:45px 20px;
background:linear-gradient(130deg,#101b33,#23415a,#472e19);
border-bottom:4px solid var(--orange)}
header h1{font-size:clamp(26px,5vw,45px)}
header p{max-width:760px;margin:auto;color:#e1eaff}
.badge{display:inline-block;padding:5px 12px;margin:4px;
border-radius:20px;background:#193b59;color:#c6eaff;font-size:12px}
.layout{display:grid;grid-template-columns:245px 1fr;
gap:20px;max-width:1400px;margin:auto;padding:20px}
aside{position:sticky;top:12px;align-self:start;
max-height:90vh;overflow:auto;background:var(--panel);
padding:16px;border-radius:12px}
nav a{display:block;padding:8px;margin:3px 0;
color:var(--muted);text-decoration:none;border-radius:7px}
nav a:hover,nav a.active{background:var(--card);color:var(--orange)}
main{min-width:0}
.toolbar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:15px}
input,button{padding:11px;border:1px solid #53647c;
border-radius:8px;background:var(--panel);color:var(--text)}
input{flex:1;min-width:170px}
button{cursor:pointer}
button:hover{border-color:var(--orange)}
section,.record{background:var(--panel);padding:22px;
border-radius:13px;margin-bottom:16px;scroll-margin-top:15px}
h2{color:var(--orange)}
h3{color:var(--blue)}
.quote{padding:15px;border-left:4px solid var(--green);
background:var(--card);font-size:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}
.tile{padding:13px;background:var(--card);border-radius:9px}
.tile strong{display:block;color:var(--blue);font-size:12px}
.item{background:var(--card);padding:13px;margin:8px 0;border-radius:8px}
details{background:var(--card);padding:13px;border-radius:9px;margin:9px 0}
summary{cursor:pointer;color:var(--blue);font-weight:bold}
table{width:100%;border-collapse:collapse}
td,th{text-align:left;padding:10px;border-bottom:1px solid #52627c}
th{color:var(--blue)}
a{color:var(--blue);overflow-wrap:anywhere}
.sponsor{display:inline-block;padding:13px 22px;
background:#f4a62b;color:#171717;text-decoration:none;
font-weight:bold;border-radius:8px}
.hidden{display:none!important}
.progress{height:5px;background:var(--card);position:fixed;top:0;left:0;width:100%;z-index:10}
#progressBar{height:5px;width:0;background:var(--orange)}
footer{text-align:center;padding:30px;color:var(--muted)}
@media(max-width:800px){
.layout{grid-template-columns:1fr;padding:10px}
aside{position:relative;max-height:220px}
}
@media print{
aside,.toolbar,.progress{display:none}
.layout{display:block}
body{background:white;color:black}
section,.record{background:white;color:black}
}
</style>
</head>
<body>

<div class="progress"><div id="progressBar"></div></div>

<header>
<span class="badge">BOTSWANA</span>
<span class="badge">AI GOVERNANCE</span>
<span class="badge">PROOF BEFORE POWER</span>
<h1>STRUCTURED WORKFLOW INTELLIGENCE</h1>
<h2>GENESIS 4 — THE HUMAN FOUNDATION</h2>
<p>
<strong>TRUST IS A MOTION.</strong><br>
I trust you to trust me. But trust requires monitoring
and understanding. We are people. We learn from one another.
</p>
</header>

<div class="layout">

<aside>
<h3>Publication Navigator</h3>
<nav id="nav">
<a href="#record">Publication Record</a>
<a href="#genesis">Genesis 4</a>
<a href="#trust">Trust is a Motion</a>
<a href="#responsibility">Responsibility</a>
<a href="#principles">Governance Principles</a>
<a href="#workflow">Workflow</a>
<a href="#architecture">Architecture</a>
<a href="#authority">Human Authority</a>
<a href="#research">Research</a>
<a href="#commitment">Commitment</a>
<a href="#resources">Resources</a>
<a href="#sponsorship">Sponsorship</a>
</nav>
</aside>

<main>

<div class="toolbar">
<input id="search" placeholder="Search all SWI content...">
<button onclick="theme()">🌓 Theme</button>
<button onclick="window.print()">Print / PDF</button>
<button onclick="resetSearch()">Reset</button>
</div>

<div class="record searchable" id="record">
<h2>Publication Record</h2>
<div class="grid">
<div class="tile"><strong>PUBLISHER</strong>Trusts Motion</div>
<div class="tile"><strong>ORIGIN</strong>Botswana</div>
<div class="tile"><strong>YEAR</strong>2026</div>
<div class="tile"><strong>DATE</strong>24 December 2026</div>
<div class="tile"><strong>TIME</strong>Not recorded</div>
<div class="tile"><strong>TIMEZONE</strong>Africa/Gaborone UTC+02:00</div>
<div class="tile"><strong>VERSION</strong>0.1.0</div>
<div class="tile"><strong>STATUS</strong>Publication draft</div>
</div>
<h3>Reason for publication</h3>
<p class="quote">
To establish the human responsibility, accountability,
dignity, awareness and learning principles behind SWI,
using Genesis 4 as a philosophical reference.
</p>
</div>

<section class="searchable" id="genesis">
<h2>01. Genesis 4 — The Foundation</h2>
<div class="quote">"Am I my brother's keeper?"</div>
<p>
Genesis 4 presents Cain and Abel and raises the question
of responsibility for another person.
</p>
<p>
SWI uses this as a philosophical prompt about responsibility,
awareness, harm, accountability and human dignity.
It is an ethical interpretation, not a technical specification.
</p>
</section>

<section class="searchable" id="trust">
<h2>02. Trust is a Motion</h2>
<div class="quote">
I trust you to trust me. But trust requires monitoring
and understanding. We are people. We learn from one another.
</div>
<div class="grid">
<div class="tile"><strong>COMMUNICATION</strong>We share what matters.</div>
<div class="tile"><strong>UNDERSTANDING</strong>We listen before deciding.</div>
<div class="tile"><strong>MONITORING</strong>We pay attention to what changes.</div>
<div class="tile"><strong>VERIFICATION</strong>We examine claims and evidence.</div>
<div class="tile"><strong>ACCOUNTABILITY</strong>We take responsibility.</div>
<div class="tile"><strong>LEARNING</strong>We improve together.</div>
</div>
<p>Trust is not blind acceptance. Monitoring is not automatically distrust.</p>
</section>

<section class="searchable" id="responsibility">
<h2>03. Human Responsibility</h2>
<table>
<tr><th>Principle</th><th>Meaning</th></tr>
<tr><td>Responsibility</td><td>Accountable ownership of actions.</td></tr>
<tr><td>Awareness</td><td>Warning signs must not be ignored.</td></tr>
<tr><td>Dignity</td><td>People are not merely data points.</td></tr>
<tr><td>Truth</td><td>Evidence must not be misrepresented.</td></tr>
<tr><td>Protection</td><td>Prevent harm where possible.</td></tr>
<tr><td>Learning</td><td>Mistakes inform improvement.</td></tr>
</table>
</section>

<section class="searchable" id="principles">
<h2>04. Governance Principles</h2>
<div class="item">DATA != EVIDENCE</div>
<div class="item">EVIDENCE != ADMISSION</div>
<div class="item">ADMISSION != AUTHORIZATION</div>
<div class="item">AUTHORIZATION != ACTION</div>
<div class="item">MATCH != PERMIT</div>
<div class="item">TESTED != PROVEN</div>
<div class="item">PROVEN != SEALED</div>
<div class="item">SEALED != PRODUCTION_AUTHORIZED</div>
<div class="item">UNKNOWN != FALSE</div>
<div class="item">AVAILABLE != VERIFIED</div>
<h3>Priority</h3>
<div class="quote">FAIL &gt; UNKNOWN &gt; PENDING &gt; PASS</div>
</section>

<section class="searchable" id="workflow">
<h2>05. Interactive Workflow</h2>
<p>Select each stage to examine its responsibility.</p>

<details><summary>1. REQUEST</summary>
<p>Identify the request, initiator, purpose and intended outcome.</p></details>
<details><summary>2. STRUCTURE</summary>
<p>Define the scope, inputs, conditions and boundaries.</p></details>
<details><summary>3. ANALYSIS</summary>
<p>Evaluate available information without treating assumptions as facts.</p></details>
<details><summary>4. EVIDENCE</summary>
<p>Identify and examine evidence supporting the decision.</p></details>
<details><summary>5. GOVERNANCE DECISION</summary>
<p>Evaluate applicable policy, conditions, risk and authority.</p></details>
<details><summary>6. AUTHORIZATION</summary>
<p>Establish permission from the appropriate authority.</p></details>
<details><summary>7. EXECUTION</summary>
<p>Perform only the action admitted by the applicable controls.</p></details>
<details><summary>8. AUDIT</summary>
<p>Preserve a traceable record of what happened.</p></details>
<details><summary>9. RECOVERY / CONTINUITY</summary>
<p>Support responsible correction, restoration and learning.</p></details>
</section>

<section class="searchable" id="architecture">
<h2>06. SWI Architecture Navigator</h2>
<p>Expand each component to explore its role.</p>

<details><summary>🔵 KERNEL</summary>
<p>Workflow transitions and structural integrity.</p></details>
<details><summary>🟠 JOE</summary>
<p>Human authority, verification, escalation and governance interaction.</p></details>
<details><summary>🔴 ALITA</summary>
<p>Protective boundaries and safety preconditions.</p></details>
<details><summary>🟡 FIREFLY</summary>
<p>Alerts, evidence routing and operational visualization.</p></details>
<details><summary>🟣 CEK</summary>
<p>Reconciliation, integrity and proof visibility.</p></details>
<details><summary>🟢 COMMONSENSE</summary>
<p>Context, lessons and structured knowledge continuity.</p></details>
<details><summary>⚫ SENTINEL</summary>
<p>Monitoring and boundary verification.</p></details>
</section>

<section class="searchable" id="authority">
<h2>07. Human Authority</h2>
<p>Meaningful authorization must be:</p>
<ul>
<li>Identifiable.</li>
<li>Relevant to the exact action.</li>
<li>Supported by evidence.</li>
<li>Limited to its approved scope.</li>
<li>Traceable and reviewable.</li>
</ul>
<div class="quote">
Safety does not mean pretending to know.
It means making uncertainty visible and responding responsibly.
</div>
</section>

<section class="searchable" id="research">
<h2>08. Research and Verification</h2>
<div class="quote">
IMPLEMENTED → TESTED → PROVEN → SEALED → PRODUCTION_AUTHORIZED
</div>
<p>
These are separate states. A passing test does not establish
production authorization.
</p>
<p>
This publication describes a research direction and does not
claim every described control is independently proven.
</p>
</section>

<section class="searchable" id="commitment">
<h2>09. Our Commitment</h2>
<p>We monitor without assuming guilt.</p>
<p>We investigate without manufacturing conclusions.</p>
<p>We protect without taking away human dignity.</p>
<p>We verify without confusing suspicion with proof.</p>
<p>We escalate when evidence or authority is insufficient.</p>
<p>We learn rather than repeat preventable failures.</p>
<div class="quote">
Question it. Test it. Challenge it. Verify it. Improve it.
</div>
</section>

<section class="searchable" id="resources">
<h2>10. Public Resources</h2>
<a class="item resource" href="https://trustsmotion.com/" target="_blank">Official Trusts Motion Website ↗</a>
<a class="item resource" href="https://github.com/Kelronmos/SWI-HANDOVER-VERIFICATION" target="_blank">SWI Verification Repository ↗</a>
<a class="item resource" href="https://github.com/Kelronmos/Structured-Workflow-Intelligence" target="_blank">Main SWI Research Repository ↗</a>
<a class="item resource" href="https://github.com/Kelronmos/SWI-V1-Module-1-10" target="_blank">SWI V1 Modules ↗</a>
<a class="item resource" href="https://github.com/Kelronmos/SWI-V2-Modules-11-22" target="_blank">SWI V2 Modules ↗</a>
<a class="item resource" href="https://www.ta14exchange.com/governance-showcase/TA-14-AIGR-000048" target="_blank">Governance Showcase ↗</a>
<a class="item resource" href="https://www.linkedin.com/company/trusts-motion/" target="_blank">Trusts Motion LinkedIn ↗</a>
<a class="item resource" href="https://www.linkedin.com/in/keletso-ronald-mosidila-b9226424a/" target="_blank">Research Publications ↗</a>
<a class="item resource" href="https://www.linkedin.com/pulse/structured-workflow-intelligence-daily-research-update-mosidila-ppqvf" target="_blank">SWI Research Updates ↗</a>
<p>A dedicated newsletter subscription address has not been verified.</p>
</section>

<section class="searchable" id="sponsorship">
<h2>11. Support SWI Research</h2>
<p>Support can help advance:</p>
<ul>
<li>Open research and documentation.</li>
<li>Engineering and verification infrastructure.</li>
<li>Security testing and independent evaluation.</li>
<li>Governance development.</li>
<li>Accessibility and education.</li>
<li>Responsible technology.</li>
</ul>
<a class="sponsor"
href="https://www.paypal.com/ncp/payment/U7XQSNU8G5U32"
target="_blank" rel="noopener">
SUPPORT SWI — PAYPAL
</a>
<p>
Sponsorship does not purchase governance authority,
control over verification outcomes or influence over
research conclusions.
</p>
</section>

</main>
</div>

<footer>
<h2>TRUSTS MOTION</h2>
<p><strong>TRUST IS A MOTION.</strong></p>
<p>Built with purpose. Governed with evidence. Improved together.</p>
<p>BOTSWANA 🇧🇼</p>
</footer>

<script>
// Search across publication sections
const searchInput=document.getElementById("search");
const searchable=document.querySelectorAll(".searchable");

searchInput.addEventListener("input",function(){
 const q=this.value.toLowerCase().trim();
 let count=0;
 searchable.forEach(section=>{
  const match=section.innerText.toLowerCase().includes(q);
  section.classList.toggle("hidden",!!q&&!match);
  if(match) count++;
 });
 document.getElementById("noResults")?.remove();
});

// Reset search and restore sections
function resetSearch(){
 searchInput.value="";
 searchable.forEach(s=>s.classList.remove("hidden"));
}

// Theme control
function theme(){
 document.body.classList.toggle("light");
}

// Reading progress
window.addEventListener("scroll",()=>{
 const height=document.documentElement.scrollHeight-innerHeight;
 const percent=height>0?(scrollY/height)*100:0;
 document.getElementById("progressBar").style.width=percent+"%";
});

// Active navigator
const observer=new IntersectionObserver(entries=>{
 entries.forEach(entry=>{
  if(entry.isIntersecting){
   document.querySelectorAll("#nav a").forEach(a=>{
    a.classList.toggle("active",
     a.getAttribute("href")==="#"+entry.target.id);
   });
  }
 });
},{rootMargin:"-15% 0px -70% 0px"});

document.querySelectorAll("main section,main .record").forEach(s=>{
 observer.observe(s);
});
</script>

</body>
</html>
