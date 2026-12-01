from __future__ import annotations

import csv
import io
from datetime import date
from datetime import datetime
from urllib.parse import urlparse

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse

from . import database

database.initialize()
app = FastAPI(title="WorkMemory AI", version="0.1.0", docs_url="/api/docs", redoc_url=None)
app.add_middleware(CORSMiddleware, allow_origins=["chrome-extension://fcafpmeicgbbemifjpmleojebdeknpip"], allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "product": "WorkMemory AI", "version": "0.1.0"}


@app.get("/api/activities")
def activities(day: date | None = None, start: date | None = None, end: date | None = None, q: str = "", app_name: str = "", limit: int = Query(500, ge=1, le=2000)) -> list[dict]:
    return database.list_activities(day, start, end, q.strip(), app_name.strip(), limit)


@app.get("/api/browser-contexts")
def browser_contexts(day: date, hour: int | None = Query(None, ge=0, le=23), browser: str = "", q: str = "", limit: int = Query(500, ge=1, le=2000)) -> list[dict]:
    return database.list_browser_contexts(day, hour, browser, q.strip(), limit)


@app.post("/api/browser-context")
def add_browser_context(payload: dict[str, str]) -> dict:
    settings = database.get_settings()
    if settings.get("tracking_paused") == "true" or settings.get("browser_tracking_enabled") != "true":
        return {"saved": False, "reason": "tracking_disabled"}
    browser = payload.get("browser", "")[:40]
    title = payload.get("title", "")[:500]
    url = payload.get("url", "")[:2000]
    parsed = urlparse(url)
    if not browser or parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return {"saved": False, "reason": "invalid_context"}
    try:
        captured_at = datetime.fromisoformat(payload.get("captured_at", "")).astimezone().replace(tzinfo=None)
    except ValueError:
        captured_at = datetime.now()
    database.record_browser_context(browser, title, url, captured_at)
    return {"saved": True}


@app.get("/api/stats")
def stats(day: date = Query(default_factory=date.today)) -> dict:
    return database.statistics(day)


@app.get("/api/screen-contexts")
def screen_contexts(day: date, hour: int | None = Query(None, ge=0, le=23), process_name: str = "", limit: int = Query(500, ge=1, le=2000)) -> list[dict]:
    return database.list_screen_contexts(day, hour, process_name, limit)


@app.get("/api/daily-summary")
def get_daily_summary(day: date = Query(default_factory=date.today)) -> dict:
    return database.daily_summary(day)


@app.put("/api/daily-summary")
def put_daily_summary(payload: dict[str, str]) -> dict:
    try:
        day = date.fromisoformat(payload.get("day", ""))
    except ValueError:
        return {"error": "Tanggal harus berformat YYYY-MM-DD"}
    if "summary" not in payload:
        return {"error": "Field summary wajib diisi"}
    return database.save_daily_summary(day, payload["summary"])


@app.get("/api/settings")
def settings() -> dict:
    return database.get_settings()


@app.patch("/api/settings")
def update_settings(values: dict[str, str]) -> dict:
    if "tracking_paused" in values and values["tracking_paused"] not in {"true", "false"}:
        return {"error": "tracking_paused harus true atau false"}
    if "poll_interval_seconds" in values:
        try:
            value = int(values["poll_interval_seconds"])
            if not 1 <= value <= 30:
                raise ValueError
        except ValueError:
            return {"error": "Interval harus berupa bilangan bulat 1-30"}
    if "screen_context_interval_seconds" in values:
        try:
            value = int(values["screen_context_interval_seconds"])
            if not 30 <= value <= 600:
                raise ValueError
        except ValueError:
            return {"error": "Interval OCR harus berupa bilangan bulat 30-600"}
    return database.update_settings(values)


@app.delete("/api/activities")
def clear_activities(start: date | None = None, end: date | None = None) -> dict:
    return {"deleted": database.delete_activities(start, end)}


@app.delete("/api/activities/{activity_id}")
def delete_activity(activity_id: int) -> dict:
    with database.connect() as db:
        cursor = db.execute("DELETE FROM activities WHERE id=?", (activity_id,))
    return {"deleted": cursor.rowcount}


@app.get("/api/export.csv")
def export_csv(day: date | None = None, start: date | None = None, end: date | None = None):
    output = io.StringIO()
    fields = ["started_at", "ended_at", "app_name", "process_name", "window_title", "duration_seconds", "executable_path"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    writer.writerows(database.list_activities(day, start, end, limit=2000))
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": "attachment; filename=workmemory-activities.csv"})


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return DASHBOARD


DASHBOARD = r'''<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>WorkMemory AI</title>
<style>
:root{color-scheme:dark;--bg:#0b1020;--panel:#111a2d;--line:#24314b;--text:#e7ecf5;--muted:#91a0b9;--accent:#91b6ff;--green:#78ddb2}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 85% -10%,#203259 0,transparent 42%),var(--bg);color:var(--text);font:15px/1.5 system-ui,Segoe UI,sans-serif}main{max-width:1160px;margin:auto;padding:34px 24px 60px}.top{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}.eyebrow{color:var(--accent);font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase}h1{font-size:30px;margin:3px 0}.sub,.muted{color:var(--muted)}button,input,select{font:inherit;color:var(--text);background:#0c1425;border:1px solid var(--line);border-radius:10px;padding:10px 13px}button{cursor:pointer}button:hover{border-color:var(--accent)}.primary{background:#243c69;border-color:#385c97}.danger{color:#ffb4ad}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:25px 0}.card,.panel{background:linear-gradient(145deg,#151f34,#10182a);border:1px solid var(--line);border-radius:15px;padding:18px}.label{font-size:12px;color:var(--muted)}.value{font-size:26px;font-weight:700;margin-top:5px}.grid{display:grid;grid-template-columns:1fr 300px;gap:16px}.summary-head{display:flex;justify-content:space-between;gap:14px;align-items:flex-start}.summary-head h2{margin:0}.summary-actions{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}.summary-text{width:100%;resize:vertical;min-height:130px;margin-top:14px;color:var(--text);background:#0c1425;border:1px solid var(--line);border-radius:10px;padding:13px;font:14px/1.6 system-ui,Segoe UI,sans-serif}.summary-text:focus{outline:1px solid var(--accent)}.panel h2{font-size:17px;margin:0 0 15px}.filters{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:15px}.filters input[type=search]{flex:1;min-width:170px}.hour-list{border-top:1px solid var(--line)}.hour-row{display:grid;grid-template-columns:112px minmax(0,1fr);gap:14px;padding:14px 4px;border-bottom:1px solid var(--line)}.hour-label{font-variant-numeric:tabular-nums;color:var(--accent);font-weight:700;font-size:13px;padding-top:2px}.hour-items{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.app-chip{position:relative;width:40px;height:40px;padding:0;border:1px solid var(--line);border-radius:12px;background:#0c1425;display:grid;place-items:center;color:var(--text)}.app-chip:hover,.app-chip[aria-expanded="true"]{border-color:var(--accent);background:#1b2b48}.app-glyph{font-size:18px;font-weight:750}.app-count{position:absolute;right:-5px;top:-6px;min-width:17px;height:17px;padding:0 4px;border-radius:9px;background:#263c63;color:#dce8ff;font-size:10px;line-height:17px}.hour-empty{color:#64728a;font-size:13px}.hour-detail{flex-basis:100%;display:grid;gap:7px;margin:4px 0 2px 2px;padding:10px 12px;border-left:2px solid var(--accent);background:#0c1425;border-radius:0 9px 9px 0}.detail-item{font-size:13px;overflow-wrap:anywhere}.detail-time{color:var(--green);font-size:12px}.barrow{margin:13px 0}.barlabel{display:flex;justify-content:space-between;font-size:13px}.bar{height:6px;background:#222e45;border-radius:5px;margin-top:7px;overflow:hidden}.bar i{display:block;height:100%;background:linear-gradient(90deg,#759bff,#82dfbb);border-radius:5px}.status{display:flex;gap:8px;align-items:center}.dot{width:9px;height:9px;border-radius:50%;background:var(--green)}.dot.paused{background:#ffbb70}.settings{display:grid;gap:12px}.settings label{display:grid;gap:5px;font-size:13px;color:var(--muted)}.settings .check-setting span{display:flex;gap:8px;align-items:center}.settings .check-setting input{width:auto}.browser-detail a{color:var(--accent)}.empty{text-align:center;color:var(--muted);padding:36px 10px}.foot{font-size:12px;color:var(--muted);margin-top:16px}@media(max-width:760px){.cards{grid-template-columns:1fr}.grid{grid-template-columns:1fr}.hour-row{grid-template-columns:82px minmax(0,1fr);gap:8px;padding:12px 0}.app-chip{width:36px;height:36px}}
</style></head><body><main>
<header class="top"><div><div class="eyebrow">Memori aktivitas lokal</div><h1>WorkMemory <span style="color:var(--accent)">AI</span></h1><div class="sub">Riwayat kerja tersimpan di perangkat ini.</div></div><div class="status"><i id="dot" class="dot"></i><span id="state">Memuat...</span><button id="pause" class="primary">Jeda</button></div></header>
<section class="cards"><article class="card"><div class="label">Waktu tercatat hari ini</div><div id="total" class="value">—</div></article><article class="card"><div class="label">Aplikasi digunakan</div><div id="appsCount" class="value">—</div></article><article class="card"><div class="label">Aktivitas terakhir</div><div id="last" class="value" style="font-size:18px">—</div></article></section>
<div class="grid"><section class="panel"><div class="summary-head"><div><h2>Prompt kesimpulan hari ini</h2><div id="summaryHint" class="foot">Berisi catatan waktu, judul aplikasi/halaman, dan cuplikan topik yang tersedia. Tinjau sebelum disalin ke AI web.</div></div><div class="summary-actions"><button id="refreshPrompt">Perbarui prompt</button><button id="copyPrompt" class="primary">Salin prompt</button></div></div><textarea id="summaryText" class="summary-text" rows="10" aria-label="Prompt kesimpulan harian" placeholder="Prompt aktivitas akan muncul di sini"></textarea><div id="summaryStatus" class="foot"></div></section></div>
<div class="grid"><section class="panel"><h2>Aktivitas per jam</h2><div class="filters"><input id="day" type="date"><input id="search" type="search" placeholder="Cari judul jendela atau aplikasi"><button id="clear">Bersihkan tanggal</button><a id="export" href="/api/export.csv" style="text-decoration:none"><button>Ekspor CSV</button></a></div><div id="timeline"><div class="empty">Memuat aktivitas…</div></div><div class="foot">Aktivitas dikelompokkan menurut jam mulai; jam tanpa catatan tetap ditampilkan.</div></section>
<aside class="panel"><h2>Penggunaan aplikasi</h2><div id="usage" class="muted">Belum ada catatan.</div><hr style="border:0;border-top:1px solid var(--line);margin:22px 0"><h2>Pengaturan agent</h2><div class="settings"><label>Interval pemeriksaan jendela (detik)<input id="interval" type="number" min="1" max="30" value="2"></label><label>Aplikasi dikecualikan (pisahkan dengan koma)<input id="excluded" placeholder="contoh: 1Password.exe"></label><label class="check-setting"><span><input id="browserTracking" type="checkbox"> Catat judul dan URL tab browser aktif</span></label><div class="foot">Fitur browser memerlukan ekstensi lokal di folder <b>browser-extension</b>. Hanya metadata tab aktif yang dicatat, bukan isi halaman.</div><label class="check-setting"><span><input id="screenTracking" type="checkbox"> Catat topik dari teks layar</span></label><div class="foot">OCR lokal tiap 60 detik pada jendela aktif; petikan singkat disimpan, bukan screenshot. Tambahkan aplikasi sensitif ke daftar pengecualian.</div><button id="save" class="primary">Simpan pengaturan</button></div><div class="foot">Nama proses yang dikecualikan tidak akan dicatat.</div></aside></div>
<footer class="foot">Lokal saja · Tanpa keylogging · Screenshot tidak aktif · API terikat ke 127.0.0.1</footer></main>
<script>
const $=id=>document.getElementById(id);const today=new Date();$('day').value=new Date(today.getTime()-today.getTimezoneOffset()*60000).toISOString().slice(0,10);function fmt(s){let h=Math.floor(s/3600),m=Math.floor((s%3600)/60);return h?`${h}j ${m}m`:m?`${m}m`:s?`${s}d`:"<1m"}function esc(x){return String(x??"").replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}function appIcon(name){const n=String(name||'').toLowerCase();if(n.includes('chrome')||n.includes('msedge')||n.includes('firefox')||n.includes('brave'))return '◉';if(n.includes('excel'))return 'X';if(n.includes('winword')||n.includes('word'))return 'W';if(n.includes('powerpnt')||n.includes('powerpoint'))return 'P';if(n.includes('code'))return '&lt;/&gt;';if(n.includes('explorer'))return '📁';if(n.includes('discord'))return '◉';if(n.includes('outlook'))return '✉';if(n.includes('teams'))return 'T';if(n.includes('taskmgr'))return '▥';if(n.includes('terminal')||n.includes('cmd'))return '&gt;_';if(n.includes('chatgpt'))return '✳';return '▣'}
async function load(){let d=$('day').value,q=$('search').value;let [ar,sr,cr,sm]=await Promise.all([fetch(`/api/activities?day=${d}&q=${encodeURIComponent(q)}`).then(r=>r.json()),fetch(`/api/stats?day=${d}`).then(r=>r.json()),fetch('/api/settings').then(r=>r.json()),fetch(`/api/daily-summary?day=${d}`).then(r=>r.json())]);$('total').textContent=fmt(sr.total_seconds);$('appsCount').textContent=sr.app_count;$('last').textContent=ar[0]?.app_name||'Belum ada';$('state').textContent=cr.tracking_paused==='true'?'Dijeda':'Tracking aktif';$('dot').className='dot'+(cr.tracking_paused==='true'?' paused':'');$('pause').textContent=cr.tracking_paused==='true'?'Lanjutkan':'Jeda';$('interval').value=cr.poll_interval_seconds;$('excluded').value=cr.excluded_apps;$('browserTracking').checked=cr.browser_tracking_enabled==='true';$('screenTracking').checked=cr.screen_context_enabled==='true';if(!summaryDirty)$('summaryText').value=sm.copy_prompt;const promptCount=sm.prompt_evidence_count??sm.evidence_count;const activityCount=sm.activity_record_count??0,activityGroups=sm.activity_group_count??activityCount,omitted=sm.omitted_evidence_count??0;$('summaryStatus').textContent=activityCount?`${activityCount} rekaman aplikasi dirangkum menjadi ${activityGroups} kelompok; ${sm.browser_record_count??0} rekaman tab dan ${sm.screen_unique_count??0} petikan OCR unik. ${omitted?`${omitted} petunjuk tidak dimuat karena batas ukuran. `:''}Periksa, edit bila perlu, lalu salin.`:promptCount?`${promptCount} petunjuk kronologis tersedia. Periksa, edit bila perlu, lalu salin.`:'Belum ada rekaman pada tanggal ini; prompt akan meminta AI menyebutkan bahwa konteks belum cukup.';const buckets=Array.from({length:24},(_,h)=>({hour:h,items:[]}));for(const a of ar){const start=new Date(a.started_at),end=new Date(a.ended_at),h=start.getHours();buckets[h].items.push({...a,clock:start.toLocaleTimeString('id-ID',{hour:'2-digit',minute:'2-digit'})+'–'+end.toLocaleTimeString('id-ID',{hour:'2-digit',minute:'2-digit'})})}$('timeline').innerHTML='<div class="hour-list">'+buckets.map(b=>`<section class="hour-row"><div class="hour-label">${String(b.hour).padStart(2,'0')}.00–${String(b.hour+1).padStart(2,'0')}.00</div><div class="hour-items">${b.items.length?[...new Set(b.items.map(a=>a.process_name))].map((proc,i)=>{const group=b.items.filter(a=>a.process_name===proc);return `<button class="app-chip" type="button" data-hour="${b.hour}" data-app="${esc(proc)}" aria-expanded="false" title="${esc(group[0].app_name)} — ${group.length} sesi"><span class="app-glyph">${appIcon(proc)}</span>${group.length>1?`<span class="app-count">${group.length}</span>`:''}</button>`}).join(''):'<div class="hour-empty">—</div>'}</div></section>`).join('')+'</div>';let max=Math.max(1,...sr.apps.map(a=>a.duration_seconds));$('usage').innerHTML=sr.apps.length?sr.apps.map(a=>`<div class="barrow"><div class="barlabel"><span>${esc(a.app_name)}</span><span>${fmt(a.duration_seconds)}</span></div><div class="bar"><i style="width:${Math.max(2,100*a.duration_seconds/max)}%"></i></div></div>`).join(''):'Belum ada catatan.';$('export').href=`/api/export.csv?day=${d}`}
async function patch(x){await fetch('/api/settings',{method:'PATCH',headers:{'content-type':'application/json'},body:JSON.stringify(x)});load()}$('pause').onclick=()=>patch({tracking_paused:$('pause').textContent==='Jeda'?'true':'false'});$('save').onclick=()=>patch({poll_interval_seconds:$('interval').value,excluded_apps:$('excluded').value,browser_tracking_enabled:$('browserTracking').checked?'true':'false',screen_context_enabled:$('screenTracking').checked?'true':'false'});let summaryDirty=false;$('refreshPrompt').onclick=()=>{summaryDirty=false;load()};$('copyPrompt').onclick=async()=>{const text=$('summaryText').value;if(!text.trim())return;try{await navigator.clipboard.writeText(text);$('summaryStatus').textContent='Prompt berhasil disalin. Tempel ke ChatGPT, Claude, atau AI web pilihan Anda.'}catch(e){const box=$('summaryText');box.focus();box.select();if(document.execCommand('copy'))$('summaryStatus').textContent='Prompt disalin. Tempel ke AI web pilihan Anda.';else $('summaryStatus').textContent='Tidak bisa menyalin otomatis; pilih teks lalu salin manual.'}};$('summaryText').oninput=()=>{summaryDirty=true;$('summaryStatus').textContent='Prompt diedit. Klik Salin prompt jika sudah siap.'};$('day').onchange=()=>{summaryDirty=false;load()};$('timeline').onclick=e=>{const btn=e.target.closest('.app-chip');if(!btn)return;const row=btn.closest('.hour-row'),open=row.querySelector('.hour-detail');if(open)open.remove();row.querySelectorAll('.app-chip').forEach(x=>x.setAttribute('aria-expanded','false'));if(btn._expanded){btn._expanded=false;btn.setAttribute('aria-expanded','false');return}btn._expanded=true;btn.setAttribute('aria-expanded','true');const d=$('day').value,h=btn.dataset.hour,proc=btn.dataset.app;fetch(`/api/activities?day=${d}&q=${encodeURIComponent(proc)}`).then(r=>r.json()).then(async rows=>{const items=rows.filter(a=>new Date(a.started_at).getHours()===Number(h)&&a.process_name===proc);let contexts=[];if(/chrome|edge|firefox|brave/i.test(proc))contexts=await fetch(`/api/browser-contexts?day=${d}&hour=${h}`).then(r=>r.json());const screens=await fetch(`/api/screen-contexts?day=${d}&hour=${h}&process_name=${encodeURIComponent(proc)}`).then(r=>r.json());const detail=document.createElement('div');detail.className='hour-detail';const native=items.map(a=>`<div class="detail-item"><div class="detail-time">${esc(new Date(a.started_at).toLocaleTimeString('id-ID',{hour:'2-digit',minute:'2-digit'}))}–${esc(new Date(a.ended_at).toLocaleTimeString('id-ID',{hour:'2-digit',minute:'2-digit'}))} · ${fmt(a.duration_seconds)}</div><div>${esc(a.window_title||'(tanpa judul)')}</div></div>`);const browser=contexts.map(c=>`<div class="detail-item browser-detail"><div class="detail-time">${esc(c.browser_name)} · ${esc(new Date(c.started_at).toLocaleTimeString('id-ID',{hour:'2-digit',minute:'2-digit'}))}–${esc(new Date(c.ended_at).toLocaleTimeString('id-ID',{hour:'2-digit',minute:'2-digit'}))} · ${fmt(c.duration_seconds)}</div><div>${esc(c.page_title||c.page_url)}</div><div><a href="${esc(c.page_url)}" target="_blank" rel="noreferrer">${esc(new URL(c.page_url).hostname)}</a></div></div>`);const ocr=screens.map(x=>`<div class="detail-item"><div class="detail-time">Teks layar · ${esc(new Date(x.captured_at).toLocaleTimeString('id-ID',{hour:'2-digit',minute:'2-digit'}))}</div><div>${esc(x.topic_excerpt).replace(/\n/g,' · ')}</div></div>`);detail.innerHTML=[...native,...browser,...ocr].join('')||'<div class="hour-empty">Belum ada konteks tambahan. Aktifkan OCR atau konteks tab browser di pengaturan.</div>';row.querySelector('.hour-items').appendChild(detail)})};let timer; $('search').oninput=()=>{clearTimeout(timer);timer=setTimeout(load,250)};$('clear').onclick=async()=>{if(confirm('Hapus aktivitas untuk tanggal yang dipilih? Tindakan ini tidak dapat dibatalkan.')){await fetch('/api/activities?start='+encodeURIComponent($('day').value)+'&end='+encodeURIComponent($('day').value),{method:'DELETE'});load()}};load();setInterval(load,10000);
</script></body></html>'''
