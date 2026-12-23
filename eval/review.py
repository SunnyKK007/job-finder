"""Build a local review page for checking the AI (silver) labels; only checked labels count as gold.

    python3 -m eval.review                 # test split, writes output/review/review_test.html
    python3 -m eval.review --split dev
    python3 -m eval.review --sample 60       # a fixed random sample of 60, to audit the AI labels
    python3 -m eval.review --blind --double   # the 50 double-label postings with no AI labels shown, for a classmate
Open the HTML file in a browser (it works offline and sends nothing anywhere). Each posting shows the text with every
quoted span highlighted and one row per stated field. Mark each field correct, fix it by editing the JSON, or delete it.
Progress is kept in the browser's local storage; "Export" downloads a .jsonl file. Then:
    python3 -m eval.apply_review ~/Downloads/review_test_<annotator>.jsonl
"""
import argparse
import html
import json
from pathlib import Path

import snapshot
from eval.schema import FIELDS

ROOT = Path(__file__).resolve().parent.parent

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Label review: __TITLE__</title>
<style>
body{font:14px/1.5 -apple-system,system-ui,sans-serif;margin:0;color:#1d2128;background:#f6f5f1}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:10px 18px;display:flex;gap:14px;align-items:center;z-index:2}
header b{font-size:15px} header input{width:120px}
main{display:grid;grid-template-columns:1fr 520px;gap:18px;padding:18px;max-width:1500px;margin:auto}
.text{background:#fff;border:1px solid #ddd;border-radius:6px;padding:16px;white-space:pre-wrap;max-height:80vh;overflow:auto}
mark{background:#ffe58a;border-radius:2px}
.side{background:#fff;border:1px solid #ddd;border-radius:6px;padding:14px;max-height:80vh;overflow:auto}
.f{border-top:1px solid #eee;padding:8px 0} .f:first-child{border:0}
.f .name{font-weight:600} .f .q{color:#555;font-style:italic}
.f.ok{background:#eef8ef} .f.bad{background:#fdeeee}
textarea{width:100%;font:12px ui-monospace,monospace;min-height:64px}
button{font:inherit;padding:4px 10px;border:1px solid #bbb;border-radius:4px;background:#fafafa;cursor:pointer}
button.primary{background:#1d2128;color:#fff;border-color:#1d2128}
.muted{color:#777;font-size:12px} .add select{font:inherit}
</style></head><body>
<header><b>__TITLE__</b><span id="pos"></span>
<button onclick="go(-1)">Prev</button><button class="primary" onclick="allOk()" title="Shortcut: A">All correct, next (A)</button><button onclick="done();go(1)" title="Shortcut: N">Save and next (N)</button>
<span class="muted">Annotator</span><input id="who" placeholder="your name">
<span id="count" class="muted"></span><button onclick="exportAll()">Export</button>
<span class="muted">Guideline: docs/labelling_guideline.md</span></header>
<main><div><h3 id="title"></h3><div class="text" id="text"></div></div>
<div class="side"><div id="fields"></div>
<div class="add f"><select id="newf"></select> <button onclick="addField()">Add field</button></div>
<div class="f"><span class="name">Notes</span><textarea id="notes"></textarea></div></div></main>
<script>
const DATA=__DATA__, FIELDS=__FIELDS__, KEY="review:__KEY__", BLIND=__BLIND__;
let i=0, saved=JSON.parse(localStorage.getItem(KEY)||"{}");
const who=document.getElementById("who"); who.value=localStorage.getItem("review:who")||"";
who.onchange=()=>localStorage.setItem("review:who",who.value);
document.getElementById("newf").innerHTML=FIELDS.map(f=>`<option>${f}</option>`).join("");
function esc(s){return s.replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]))}
function cur(){const d=DATA[i];return saved[d.id]||{fields:JSON.parse(JSON.stringify(d.fields)),notes:d.notes||"",marks:{}}}
function render(){const d=DATA[i],s=cur();
 document.getElementById("pos").textContent=`${i+1} / ${DATA.length}`;
 document.getElementById("count").textContent=`${Object.keys(saved).length} checked`;
 document.getElementById("title").textContent=d.title;
 let t=esc(d.text);for(const v of Object.values(s.fields)){if(v&&v.span){const e=esc(v.span);if(e.length>3)t=t.split(e).join(`<mark>${e}</mark>`)}}
 document.getElementById("text").innerHTML=t;
 document.getElementById("notes").value=s.notes||"";
 document.getElementById("fields").innerHTML=Object.entries(s.fields).filter(([k,v])=>v).map(([k,v])=>`
  <div class="f ${s.marks[k]||""}" id="f_${k}"><div class="name">${k}</div>
  <div class="q">"${esc(v.span||"")}"</div>
  <textarea data-k="${k}">${esc(JSON.stringify({value:v.value,strictness:v.strictness,span:v.span}))}</textarea>
  <button onclick="mark('${k}','ok')">Correct</button> <button onclick="mark('${k}','bad')">Wrong (edit above)</button>
  <button onclick="del('${k}')">Not stated</button></div>`).join("")||'<p class="muted">No requirements stated. Add any the posting does state.</p>'}
function collect(){const s=cur();for(const ta of document.querySelectorAll("textarea[data-k]")){try{s.fields[ta.dataset.k]=JSON.parse(ta.value)}catch(e){alert("Bad JSON in "+ta.dataset.k);throw e}}
 s.notes=document.getElementById("notes").value;return s}
function mark(k,m){const s=collect();s.marks[k]=m;saved[DATA[i].id]=s;store();render()}
function del(k){const s=collect();s.fields[k]=null;delete s.marks[k];saved[DATA[i].id]=s;store();render()}
function addField(){const k=document.getElementById("newf").value,s=collect();s.fields[k]={value:null,strictness:"required",span:""};saved[DATA[i].id]=s;store();render()}
function done(){saved[DATA[i].id]=collect();store()}
function allOk(){const s=collect();for(const [k,v] of Object.entries(s.fields)){if(v)s.marks[k]="ok"}saved[DATA[i].id]=s;store();go(1)}
document.addEventListener("keydown",e=>{if(/TEXTAREA|INPUT|SELECT/.test(e.target.tagName))return;
 const k=e.key.toLowerCase();if(k==="a"){e.preventDefault();allOk()}else if(k==="n"){e.preventDefault();done();go(1)}
 else if(k==="p"){e.preventDefault();go(-1)}})
function store(){localStorage.setItem(KEY,JSON.stringify(saved))}
function go(n){i=Math.max(0,Math.min(DATA.length-1,i+n));render();scrollTo(0,0)}
function exportAll(){if(!who.value){alert("Enter your name first");return}
 const lines=DATA.filter(d=>saved[d.id]).map(d=>JSON.stringify({id:d.id,fields:saved[d.id].fields,notes:saved[d.id].notes,
  annotator:"human:"+who.value,verified:true,blind:BLIND}));
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([lines.join("\\n")+"\\n"]));
 a.download=`review___KEY___${who.value}.jsonl`;a.click()}
render();
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test", choices=["test", "dev"])
    ap.add_argument("--labels", default="eval/goldset/silver_labels.jsonl")
    ap.add_argument("--blind", action="store_true", help="hide AI labels (independent second annotator)")
    ap.add_argument("--double", action="store_true", help="only the 50 double-label postings")
    ap.add_argument("--sample", type=int, default=0, help="a fixed random sample of N postings (seed 2027), for an audit")
    args = ap.parse_args()
    manifest = json.loads((ROOT / "eval/goldset/manifest.json").read_text())
    rows = manifest[args.split]
    if args.double:
        keep = set(manifest["double_ids"])
        rows = [r for r in rows if r["id"] in keep]
    if args.sample:
        import random
        rows = random.Random(2027).sample(rows, min(args.sample, len(rows)))
    silver = {}
    for line in (ROOT / args.labels).read_text().splitlines():
        if line.strip():
            lab = json.loads(line)
            silver[lab["id"]] = lab
    data = []
    for r in rows:
        lab = silver.get(r["id"], {})
        fields = {f: None for f in FIELDS} if args.blind else {f: (lab.get("fields") or {}).get(f) for f in FIELDS}
        data.append({"id": r["id"], "title": f"{r.get('company', '')}: {r['title']}",
                     "text": snapshot.text_of(r["text_hash"]) or "", "fields": fields,
                     "notes": "" if args.blind else lab.get("notes", "")})
    key = f"{args.split}{'_double' if args.double else ''}{f'_sample{args.sample}' if args.sample else ''}{'_blind' if args.blind else ''}"
    page = (PAGE.replace("__DATA__", json.dumps(data).replace("</", "<\\/"))
            .replace("__FIELDS__", json.dumps(FIELDS)).replace("__KEY__", key)
            .replace("__BLIND__", "true" if args.blind else "false")
            .replace("__TITLE__", html.escape(f"{len(data)} postings, {key}")))
    out = ROOT / "output/review" / f"review_{key}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    print(f"wrote {out} ({len(data)} postings)")


if __name__ == "__main__":
    main()
