'use strict';
const $ = id => document.getElementById(id);
let fixtures = {}, activeBundle = null;
const labels = {'blanket':'Blanket identity masking','per-arrival':'New identity for each arrival','aliases':'Relationship-preserving aliases'};
const statuses = {'dispatched':'Dispatched','duplicate_ignored':'Duplicate ignored','insufficient_stock':'Insufficient stock'};
function message(text) { $('message').textContent = text; }
function resetResults() { activeBundle = null; $('results').hidden = true; $('empty').hidden = false; $('result-status').textContent = 'AWAITING CAPTURE'; }
function loadFixture() { $('incident').value = JSON.stringify(fixtures[$('scenario').value], null, 2); resetResults(); message('Synthetic fixture loaded. Ready to sanitise.'); }
async function post(path, body) {
  const response = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Request failed.');
  return result;
}
function render(report) {
  if (report.status !== 'captured') { $('result-status').textContent = 'EXPORT REFUSED'; message(report.reason); return; }
  activeBundle = report.bundle;
  $('empty').hidden = true; $('results').hidden = false; $('result-status').textContent = 'CAPTURE VERIFIED';
  $('buggy-units').textContent = report.reference.buggy.dispatched_units;
  $('fixed-units').textContent = report.reference.fixed.dispatched_units;
  $('removed').textContent = report.excluded_field_count;
  $('comparison').replaceChildren();
  report.comparisons.forEach(row => {
    const tr = document.createElement('tr'), name = document.createElement('td'), result = document.createElement('td');
    name.textContent = labels[row.mode]; result.textContent = row.matches_reference ? 'MATCH' : 'MISMATCH';
    result.className = row.matches_reference ? 'pass' : 'fail'; tr.append(name, result); $('comparison').append(tr);
  });
  $('timeline').replaceChildren();
  report.reference.fixed.trace.forEach(row => {
    const item = document.createElement('div'); item.className = 'arrival';
    const seq = document.createElement('span'), status = document.createElement('span'), units = document.createElement('small');
    seq.textContent = String(row.arrival).padStart(2,'0'); status.textContent = statuses[row.status]; units.textContent = `${row.units} units sent`;
    item.append(seq,status,units); $('timeline').append(item);
  });
  $('bundle-preview').textContent = JSON.stringify(report.bundle,null,2);
  message('Captured in memory. Both declared handlers match the alias replay. Export contains no original identifiers.');
}
$('capture').addEventListener('click', async () => {
  resetResults(); $('capture').disabled = true;
  try { render(await post('/api/capture', JSON.parse($('incident').value))); }
  catch (error) { message(error instanceof SyntaxError ? 'Invalid input JSON. Check the editor.' : error.message); $('result-status').textContent = 'CAPTURE FAILED'; }
  finally { $('capture').disabled = false; }
});
$('incident').addEventListener('input', () => { resetResults(); message('Input changed. Capture again to verify.'); });
$('scenario').addEventListener('change', loadFixture); $('reset').addEventListener('click',loadFixture);
$('download').addEventListener('click', () => {
  if (!activeBundle) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(activeBundle,null,2)], {type:'application/json'}));
  const link = document.createElement('a'); link.href = url; link.download = 'replaysafe-winter-bundle.json'; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
$('upload').addEventListener('change', async event => {
  $('import-result').hidden = true;
  const file = event.target.files[0]; if (!file) return;
  if (file.size > 1024*1024) { $('import-message').textContent = 'Bundle is too large. Limit: 1 MB.'; return; }
  try {
    const result = await post('/api/replay', JSON.parse(await file.text()));
    $('import-message').textContent = `Replay complete: buggy ${result.buggy.dispatched_units} units; fixed ${result.fixed.dispatched_units} units. Fresh state used.`;
    $('import-result').textContent = JSON.stringify(result,null,2); $('import-result').hidden = false;
  } catch (error) { $('import-message').textContent = error instanceof SyntaxError ? 'Invalid bundle JSON.' : error.message; }
});
fetch('/api/examples').then(r => { if (!r.ok) throw new Error(); return r.json(); }).then(data => { fixtures = data; loadFixture(); }).catch(() => { message('Could not load fixtures. Start the local server and reload.'); $('capture').disabled = true; });
