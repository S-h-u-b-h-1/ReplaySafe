"use strict";
const fields = ["event_id","parcel_id","shelter_id","units"];
const modes = {"blanket":"One placeholder","per-arrival":"New ID per arrival",aliases:"Stable aliases"};
const keysAre = (x,names) => x && Object.getPrototypeOf(x)===Object.prototype && Object.keys(x).sort().join("|")===names.slice().sort().join("|") && names.every(k=>Object.hasOwn(x,k));
const numberOK = (n,min,max)=>Number.isInteger(n)&&n>=min&&n<=max;
function valid(b) {
  if (!keysAre(b,["sha256","payload"]) || typeof b.sha256!=="string" || !/^[a-f0-9]{64}$/.test(b.sha256)) return false;
  const p=b.payload;
  if(!keysAre(p,["version","contract","boundary","stock","events"]) ||
     p.version!=="1.0" || p.contract!=="dispatch-v1" || p.boundary!=="synthetic-post-authentication" ||
     !numberOK(p.stock,0,100000) || !Array.isArray(p.events) || !numberOK(p.events.length,1,1000)) return false;
  return p.events.every(e=>keysAre(e,fields)&&numberOK(e.units,1,10000)&&
    fields.slice(0,3).every(k=>typeof e[k]==="string" && new RegExp("^"+k.split("_")[0]+"_[1-9][0-9]{0,5}$").test(e[k])));
}
function canonical(value){
  if(Array.isArray(value))return "["+value.map(canonical).join(",")+"]";
  if(value&&typeof value==="object")return "{"+Object.keys(value).sort().map(k=>JSON.stringify(k)+":"+canonical(value[k])).join(",")+"}";
  return JSON.stringify(value);
}
async function checked(b){
  if (!valid(b)) throw Error("Schema rejected. Check the allowed fields, aliases and contract.");
  const bytes = new TextEncoder().encode(canonical(b.payload));
  const sum = await crypto.subtle.digest("SHA-256",bytes);
  if([...new Uint8Array(sum)].map(n=>n.toString(16).padStart(2,"0")).join("")!==b.sha256)throw Error("Checksum mismatch. The bundle changed.");
  return b.payload;
}
function run(payload,fix=true,mode="aliases"){
  let stock=payload.stock, dispatches=0;
  const events=new Set(), parcels=new Set();
  const trace=payload.events.map((e,i)=>{
    const id = mode==="aliases"?e.event_id:mode==="blanket"?0:i;
    const parcel = mode==="aliases"?e.parcel_id:mode==="blanket"?0:i;
    let status="dispatched",units=0;
    if(fix&&(events.has(id)||parcels.has(parcel))) status="duplicate_ignored";
    else if(fix&&e.units>stock) status="insufficient_stock";
    else {units=e.units;stock-=units;dispatches++;events.add(id);parcels.add(parcel)}
    return {arrival:i+1,status,units};
  });
  return {trace,dispatches,dispatched_units:payload.stock-stock,remaining_stock:stock};
}
function verifyRecord(record) {
  const p=record.bundle.payload;
  if(!valid(record.bundle))throw Error("Invalid built-in bundle.");
  const fixed=run(p), buggy=run(p,false);
  for (const [k,x] of Object.entries({fixed,buggy})){
    if(canonical(x)!==canonical(record.reference[k]))throw Error("Browser and Python outcomes differ.");
  }
  for (const mode of Object.keys(modes)){
    const alt=run(p,true,mode), saved=record.comparisons[mode];
    const first=alt.trace.findIndex((a,i)=>canonical(a)!==canonical(fixed.trace[i]));
    if(canonical(alt)!==canonical(saved.fixed)||saved.first_change!==(first<0?null:first+1)||saved.matches_reference!==(first<0))throw Error("Transformation result changed.");
  }
}

const $=id=>document.getElementById(id);
function node(tag,cls="",text=""){const el=document.createElement(tag);el.className=cls;el.textContent=text;return el}
const scenarioText={
 "winter-rush":"The same webhook arrives twice. A different parcel arrives next. Which ones should the team pack?",
 "two-claims":"Two claims have different event IDs but refer to the same parcel. A second shelter needs the remaining three blankets.",
 "scarce-stock":"Two shelters request different quantities. Reverse the order to see what happens when only one request fits."
};
const defaults={"winter-rush":20,"two-claims":7,"scarce-stock":5};
let data,record,reversed=false,timer=0,importId=0;
function showStep(n){
  const p=record.bundle.payload,part={...p,events:p.events.slice(0,n)},fixed=run(part),buggy=run(part,false);
  const done=n===p.events.length;
  $("phase").textContent=n+" / "+p.events.length+" arrivals";
  $("bad").textContent=buggy.dispatched_units;
  $("good").textContent=fixed.dispatched_units;
  $("stockline").textContent=fixed.remaining_stock+" of "+p.stock+" blankets left after the corrected run.";
  const rows=$("rows");rows.replaceChildren();
  const held=[],short=[],sent=[];
  p.events.forEach((e,i)=>{
    const t=fixed.trace[i];
    const hold=t&&t.status!=="dispatched";
    const row=node("div","arrival"+(hold?" hold":!t?" waiting":""));
    const icon=node("div","symbol");
    for(let j=0;j<e.units;j++)icon.append(node("i"));
    const title=node("div");
    title.append(node("strong","","Parcel "+e.parcel_id.split("_")[1]+" · "+e.units+" blankets"),
      node("span","trace","Event "+e.event_id.split("_")[1]+" / Shelter "+e.shelter_id.split("_")[1]));
    let label="Waiting";
    if(t){
      if(t.status==="dispatched"){label="Pack "+t.units;sent.push(i+1)}
      else if(t.status==="duplicate_ignored"){label="Hold retry";held.push(i+1)}
      else {label="Low stock";short.push(i+1)}
    }
    row.append(node("span","num",String(i+1).padStart(2,"0")),icon,title,node("span","action",label));
    rows.append(row);
  });
  const notice=[];
  if(sent.length)notice.push("Pack "+sent.map(x=>"#"+x).join(" and ")+".");
  if(held.length)notice.push("Hold "+held.map(x=>"#"+x).join(", ")+" as a duplicate.");
  if(short.length)notice.push("Review "+short.map(x=>"#"+x).join(", ")+" for a stock shortage.");
  $("action").textContent=notice.join(" ")||"Replaying in observed order…";
  $("comparisons").replaceChildren();
  for(const [id,label] of Object.entries(modes)){
    const row=node("div","compare"),other=run(part,true,id);
    const idx=other.trace.findIndex((v,j)=>canonical(v)!==canonical(fixed.trace[j]));
    row.append(node("span","",label),node("b","",String(other.dispatched_units)),node("span","diff"+(idx<0?" ok":""),idx<0?"Match":"Diff at #"+(idx+1)));
    $("comparisons").append(row);
  }
  $("delta").textContent=done?"First changed arrival shown against the original trace.":"Comparing the arrivals seen so far…";
  $("play").textContent=done?"▶  Replay arrivals":"Skip to end";
  $("inspect").disabled=$("save").disabled=!done;
  $("packTitle").textContent=done?"Verified replay bundle":"Replay in progress";
  $("summary").textContent=done?record.metrics.excluded_field_count+" private fields removed. Both handlers match all original decisions.":"Export unlocks after the final arrival.";
}
function reset(){
  clearInterval(timer);timer=0;
  $("inspect").textContent="Inspect JSON";$("bundle").hidden=true;$("bundle").textContent="";
  $("loaded").hidden=true;$("loaded").textContent="";$("upload").value="";importId++;
  const k=$("scenario").value;
  const denied=k==="unsupported-contact";
  record=denied?null:data.records[k][$("stock").value+"-"+(reversed?"reverse":"forward")];
  $("case").hidden=denied;$("refusal").hidden=!denied;
  $("stock").disabled=$("reverse").disabled=$("play").disabled=denied;
  $("reverse").setAttribute("aria-pressed",String(reversed));
  $("reverse").textContent=reversed?"↶  Original order":"⇄  Reverse order";
  $("play").textContent="▶  Replay arrivals";
  if(denied)return;
  $("explain").textContent=reversed?"Order experiment. This is a separate reversed sequence. Select Original order to restore the recorded one.":scenarioText[k];
  showStep(record.bundle.payload.events.length);
}
function changeCase(){
  $("stock").value=String(defaults[$("scenario").value]||20);
  reversed=false;reset();
}
$("scenario").onchange=changeCase;
$("stock").onchange=reset;
$("reverse").onclick=()=>{reversed=!reversed;reset()};
$("back").onclick=()=>{$("scenario").value="winter-rush";changeCase()};
$("play").onclick=()=>{
  if(!record)return;
  if(timer){clearInterval(timer);timer=0;showStep(record.bundle.payload.events.length);return}
  $("bundle").hidden=true;$("inspect").textContent="Inspect JSON";
  let current=0;
  showStep(0);
  timer=setInterval(()=>{
    showStep(++current);
    if(current===record.bundle.payload.events.length){clearInterval(timer);timer=0}
  },1050);
};
$("inspect").onclick=()=>{
  if(!record)return;
  $("bundle").hidden=!$("bundle").hidden;
  $("inspect").textContent=$("bundle").hidden?"Inspect JSON":"Close JSON";
  $("bundle").textContent=JSON.stringify(record.bundle,null,2);
};
$("save").onclick=()=>{
  if(!record||timer)return;
  const a=node("a");
  a.download="replaysafe-"+$("scenario").value+".json";
  a.href=URL.createObjectURL(new Blob([JSON.stringify(record.bundle,null,2)],{type:"application/json"}));
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
$("upload").onchange=async e=>{
  const file=e.target.files[0],seq=++importId,out=$("loaded");
  out.textContent="";out.hidden=!file;
  if(!file)return;
  try{
    if(file.size>1048576)throw Error("The file exceeds 1 MiB.");
    const raw=await file.text();
    if(/(?:^|:)\s*-?\d+[eE.]/.test(raw))throw Error("Use integer quantities.");
    const p=await checked(JSON.parse(raw));
    if(seq!==importId)return;
    const good=run(p),bad=run(p,false);
    out.textContent="Imported "+p.events.length+" arrivals. Faulty dispatch "+bad.dispatched_units+" blankets. Corrected dispatch "+good.dispatched_units+". "+good.remaining_stock+" remaining. This import verifies the replay only.";
  }catch(err){
    if(seq!==importId)return;
    out.textContent="Import refused. "+(err instanceof SyntaxError?"Choose a valid JSON file.":err.message);
  }
};
async function boot(){
  const response=await fetch("/fixtures.json",{cache:"no-store"});
  if(!response.ok)throw Error("Fixtures unavailable.");
  data=await response.json();
  const unsupported=data.records["unsupported-contact"];
  if(unsupported.status!=="unsupported"||"bundle" in unsupported)throw Error("Refusal check failed.");
  for(const k of Object.keys(defaults)){
    for(const rec of Object.values(data.records[k])){await checked(rec.bundle);verifyRecord(rec)}
  }
  for (const [k,label] of Object.entries(modes)){
    const item=node("div","stat",label);
    item.append(node("b","",data.evaluation.matches[k]+" / "+data.evaluation.cases));
    $("bench").append(item);
  }
  $("aws").textContent="At build time, AWS Powertools "+data.aws+" erases the private fields of every synthetic event in Python. Logger records counts. Original identifiers are replaced with aliases before publication.";
  changeCase();$("desk").hidden=false;$("loading").hidden=true;
}
boot().catch(()=>{$("desk").hidden=true;$("loading").textContent="The replay checks could not finish. Open on HTTPS or localhost and reload. Export is disabled."});
