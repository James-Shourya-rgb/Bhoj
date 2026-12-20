
const $=id=>document.getElementById(id), repeat=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join('')
const blossom=n=>repeat(n,i=>`<g transform="rotate(${360*i/n})"><path d="M0 0 Q-8 -13 0 -25 Q8 -13 0 0Z"/><circle cy="-18" r="1"/></g>`)
$('flower').innerHTML=blossom(8)
const icons=['M14 20v-2a5 5 0 00-5-5H7a5 5 0 00-5 5v2M11 7a3 3 0 11-6 0 3 3 0 016 0M16 4q6 3 0 6m1 4q5 0 5 6','M2 18l7-7 4 4 9-10m-7 0h7v7','M3 3v6q3 4 6 0V3M6 3v18m12 0V3q-5 3-4 11h4','M2 16h20M4 16a8 8 0 0116 0M12 8V5m-2 0h4M4 20h16']
let s,timer,stream
const endpoint=window.BHOJ_API||'/api'
function notice(msg){
 const el=document.querySelector('aside')
 el.hidden=false;el.textContent=msg;clearTimeout(timer);timer=setTimeout(()=>el.hidden=true,3200)
}
async function api(data,msg){
 try{
 const res=await fetch(endpoint,{method:data?'POST':'GET',headers:{'Content-Type':'application/json','x-bhoj-key':sessionStorage.keyB||''},body:data?JSON.stringify({...data,version:s.version}):undefined})
 if(res.status===403){let k=prompt('Enter staff access key');if(k){sessionStorage.keyB=k;return api(data,msg)}throw Error('Staff access required')}
 const result=await res.json()
 if(result.error)throw Error(result.error)
 if(!data&&s?.version===result.version)return
 s=result;render();if(data)modal.close();if(msg)notice(msg)
 }catch(e){if(modal.open)$('error').textContent=e.message;else notice(e.message)}
}
const time=i=>`${6+Math.floor(i/4)}:${['00','15','30','45'][i%4]}`
function chart(){
 const w=innerWidth<640?365:640,x=i=>36+i*(w-54)/12,y=v=>191-170*v/s.invited
 const points=(a,start=0)=>a.map((v,i)=>x(i+start)+','+y(v)).join(' ')
 const i=s.history.length-1,a=s.history[i],future=[a,...s.projected.slice(i+1).map(v=>Math.max(a,v))]
 return `<svg class="chart" viewBox="0 0 ${w} 227" role="img" aria-label="Cumulative arrivals and projected attendance">
 <defs><linearGradient id="fade" x2="0" y2="1"><stop stop-color="#ac4370" stop-opacity=".22"/><stop offset="1" stop-color="#ac4370" stop-opacity=".01"/></linearGradient></defs>
 <g fill="#877880" font-size="12">${repeat(6,j=>`<path d="M36 ${191-j*34}H${w-18}" stroke="#eee7e5" stroke-dasharray="4 3"/><text x="0" y="${195-j*34}">${Math.round(s.invited*j/5)}</text>`)}
 ${repeat(7,j=>`<text x="${x(j*2)}" y="218" text-anchor="middle">${time(j*2)}</text>`)}</g>
 <polygon fill="url(#fade)" points="36,191 ${points(s.history)} ${x(i)},191"/>
 <g fill="none" stroke-width="3" stroke-linejoin="round"><polyline points="${points(s.history)}" stroke="#872450"/><polyline points="${points(future,i)}" stroke="#d38a30" stroke-dasharray="6 5"/></g>
 ${s.history.map((v,j)=>`<circle cx="${x(j)}" cy="${y(v)}" r="4" fill="white" stroke="#872450" stroke-width="2"><title>${time(j)} PM · ${v} guests</title></circle>`).join('')}
 <circle cx="${x(i)}" cy="${y(a)}" r="6" fill="#872450"/><circle cx="${x(12)}" cy="${y(s.total)}" r="4" fill="#d38a30"/>
 </svg>`
}

const money=n=>'₹'+n.toLocaleString('en-IN'),kg=g=>+(g/1000).toFixed(3)+' kg'
function impactPanel(){
 const a=s.impact,closed=!!s.discarded,diff=a.plan-a.expected
 const metrics=[[money(Math.abs(diff)),diff>=0?'Below plan':'Over plan'],[kg(Math.abs(a.grams)),a.grams>=0?'Less surplus':'Extra surplus'],[kg(a.unserved),closed?'Unserved food':'Expected surplus']]
 if(closed)metrics.push([kg(a.discarded),'Discarded · '+money(a.discardCost)])
 return `<section id="impact"><div class="row"><h2>${s.demo?'Simulated':'Kitchen'} costs &amp; surplus</h2>${closed?'<strong>Event closed</strong>':'<button class="link" onclick="editPlan()">Edit plan &amp; costs</button>'}</div>
 <p>${money(a.plan)} original plan · ${money(a.expected)} ${closed?'prepared':'if all recommended portions are prepared'}</p>
 <div class="impactStats">${metrics.map(([v,l])=>`<div><small>${l}</small><strong>${v}</strong></div>`).join('')}</div>
 <div class="row"><small>${a.short?`Original plan falls short by ${a.short} portions. `:''}${closed?'Discarded weight uses logged counts and portion weights.':'Estimated against the same demand. Surplus may be reused or donated.'}</small>${closed?'':'<button onclick="editPlan(true)">Close event &amp; log waste</button>'}</div></section>`
}
function editPlan(finish=false){
 const fields=finish?['Discarded']:['Plan','₹ each','Grams']
 show(finish?'Record discarded portions':'Original catering plan',`<p>${finish?'Enter only discarded portions. Closing freezes counts until a new event starts.':'Set original portions, variable cost and weight per portion. Defaults are illustrative.'}</p>
 <form id="planForm">${s.dishes.map((d,i)=>`<div>${d.name} ${finish?'· '+(d.made-d.served)+' left':''}</div><div class="row inputs">${fields.map((label,j)=>`<label>${label}<input type="number" id="v${i}${j}" required min="${j===2?1:0}" max="${finish?d.made-d.served:[500,10000,5000][j]}" value="${finish?'':[d.plan,d.cost,d.grams][j]}"></label>`).join('')}</div>`).join('')}
 <button class="primary">${finish?'Confirm closure':'Save plan'}</button></form>`)
 $('planForm').onsubmit=e=>{
  e.preventDefault()
  const rows=s.dishes.map((d,i)=>finish?+$('v'+i+'0').value:fields.map((_,j)=>+$('v'+i+j).value))
  api({op:finish?'finish':'budget',rows},finish?'Event closed':'Plan updated')
 }
}


function render(){
 const i=s.history.length-1,a=s.history[i],d=s.dishes.reduce((a,b)=>a.need>=b.need?a:b),n=s.dishes.indexOf(d)
 $('screen').innerHTML=`<div class="row top"><div><div class="tag"><button class="link storage" onclick="storageDetails()">${s.storage}</button> ${s.demo?'Wedding simulation':'Wedding service'}</div><h1 id="title"></h1><p>Dinner reception &nbsp; · &nbsp; 6–9 PM &nbsp; · &nbsp; ${time(i)} PM ${s.demo?'simulated':'service time'}</p></div>
 <div class="actions"><button onclick="api({op:'advance'})" ${i===12?'disabled':''}>${i===12?'Service ended':(s.demo?'▷  Simulate':'Advance')+' 15 min'}</button><button class="primary" onclick="checkin()">＋ Check in guests</button></div></div>
 <div class="stats">${[['Checked in',a,Math.round(100*a/s.invited)+'% of invited guests'],['Expected turnout',s.total,s.discarded?'Final check-ins':'Model range '+s.band.join('–')],['Diners served',s.diners,(a-s.diners)+' guests yet to eat'],['Portions prepared',s.dishes.reduce((v,d)=>v+d.made,0),s.dishes.reduce((v,d)=>v+d.served,0)+' portions served']].map(([l,v,t],j)=>`<article><div class="label"><span class="icon"><svg width="20" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.8" stroke-linecap="round"><path d="${icons[j]}"/></svg></span>${l}</div><div class="num">${v.toLocaleString()}${!j?` <span>/ ${s.invited}</span>`:''}</div><small>${t}</small></article>`).join('')}</div>
 <div class="grid"><section><div class="row"><h2>Guest arrivals</h2><div class="legend"><span>Checked in</span><span>Forecast</span></div></div>${chart()}</section>
 <section class="feature"><svg class="pattern" viewBox="-28 -28 56 56">${blossom(24)}<g transform="scale(.6)">${blossom(16)}</g></svg><div class="tag">✦ &nbsp; Kitchen recommendation</div><h2>${d.need?`Prepare ${d.need} more portions of ${d.name.toLowerCase()}`:'Hold off on cooking more'}</h2>
 <p>${d.need?`You have ${d.made-d.served} portions left. We expect ${d.target-d.served} more to be served by 9 PM.`:'Current stock covers projected demand for all four dishes.'}</p>
 <button onclick="kitchen(${n})">${d.need?'Update preparation':'Review kitchen'} &nbsp; →</button></section></div>
 ${planning()}
 ${impactPanel()}
 <section><div class="row"><h2>Kitchen inventory</h2><button class="link" onclick="kitchen()">＋ Log kitchen activity</button></div><div class="scroll"><table><thead><tr>${['Dish','Prepared','Served','Remaining','XGBoost','Live demand','Action'].map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${s.dishes.map((v,j)=>`<tr><td>${v.name}</td><td>${v.made}</td><td>${v.served}</td><td>${v.made-v.served}</td><td>${v.baseline}</td><td>${v.target}</td><td><button class="link" onclick="kitchen(${j})"><b class="${v.need?'need':''}">${v.need?'Prepare +'+v.need:'Enough'}</b></button></td></tr>`).join('')}</tbody></table></div></section>
 <footer><button class="link" onclick="storageDetails()">${s.storage} &middot; Storage details</button> &nbsp; <button class="link" onclick="explain()">How is demand estimated?</button></footer>`
 $('title').textContent=s.name
 if(s.discarded){
  document.querySelector('.actions').hidden=true
  document.querySelector('.actions').style.display='none'
  document.querySelector('.feature').innerHTML='<h2>Service complete</h2><p>Review costs and recorded waste below.</p>'
  document.querySelectorAll('button[onclick^="kitchen"],button[onclick^="checkin"]').forEach(b=>b.disabled=true)
 }else document.querySelectorAll('nav button').forEach(b=>b.disabled=false)
}
function show(title,html){
 stopCamera()
 modal.innerHTML=`<div class="row"><h2>${title}</h2><button aria-label="Close" class="link" onclick="modal.close()">✕</button></div>${html}<div role="alert" id="error"></div>`
 modal.showModal()
}
function explain(){show('About the forecast','<p>We compare the timing of arrivals with early, typical and late weddings. A Bayesian model updates the likelihood of each turnout scenario. The range is illustrative. It covered 71.6% of 500 simulated outcomes at 7:30 PM and has not been tested on real weddings. At 9 PM only actual check-ins count.</p><p>Each guest is expected to dine once. XGBoost estimates servings from the team’s synthetic weddings, weather and delay. We convert that estimate into a rate with the weight of 80 diners and update it with actual servings. Below 150 invitations we scale a 150-guest prediction. The kitchen sees the largest projected shortfall first.</p><p>These are illustrative assumptions. Review the numbers before cooking.</p>')}
function kitchen(j=0){
 show('Kitchen activity',`<p>Record new diners first, then add the portions served for each dish.</p><form onsubmit="event.preventDefault();api({op:$('kind').value,index:+$('dish').value,count:+$('qty').value},'Kitchen updated')"><select id="kind" aria-label="Activity" onchange="$('dish').hidden=this.value==='diners';$('qty').value=1"><option value="made">Portions prepared</option><option value="diners">New diners served</option><option value="served">Portions served</option></select><select id="dish" aria-label="Dish" onchange="$('qty').value=$('kind').value==='made'?s.dishes[this.value].need||1:1">${s.dishes.map((v,i)=>`<option value="${i}" ${j===i?'selected':''}>${v.name}</option>`).join('')}</select><label>Quantity to add<input id="qty" type="number" min="1" required value="${s.dishes[j].need||1}"></label><button class="primary">Save update</button></form>`)
}
function setup(){
 show('Manage event',`<p>Starting a new event or restoring the demo replaces the current event and all its counts.</p><form onsubmit="event.preventDefault();if(confirm('Replace current event?'))api({op:'new',name:$('ename').value,invited:+$('size').value})"><label>Wedding name<input id="ename" required maxlength="50" placeholder="Names of the couple"></label><label>Invited guests<input id="size" type="number" min="1" max="500" required value="500"></label><button class="primary">Start empty event</button></form><button onclick="if(confirm('Replace with sample wedding?'))api({op:'reset'})">Restore demo</button>`)
}

function checkin(){
 show('Guest check-in',`<form onsubmit="event.preventDefault();api({op:'arrival',count:+$('group').value},'Guests checked in')"><label>Guests without passes<input type="number" min="1" required value="1" id="group"></label><button class="primary">Check in group</button></form>
 <form onsubmit="event.preventDefault();submitPass($('code').value)"><label>Single guest pass<input required id="code" placeholder="BHOJ-001"></label><button>Redeem pass</button></form>
 <button onclick="scan()">Scan QR</button> <button onclick="passList()">View QR passes</button><video id="camera" hidden muted playsinline></video>`)
}
function passList(){
 show('Guest passes',`<p>Share one pass per guest. Codes are reusable across events for this prototype.</p><select aria-label="Pass" id="pass" onchange="draw()">${repeat(s.invited,i=>`<option>BHOJ-${String(i+1).padStart(3,'0')}</option>`)}</select><canvas width="330" height="330" id="qr" style="object-fit:contain"></canvas><div class="row"><button onclick="checkin()">Back</button><a id="save">Save QR</a><button id="use" onclick="submitPass($('pass').value)">Check in</button></div>`)
 draw()
}
function draw(){
 const el=$('pass'),ctx=$('qr').getContext('2d')
 ctx.fillStyle='white';ctx.fillRect(0,0,330,330);ctx.fillStyle='black'
 Array.from(passes[el.selectedIndex]).forEach((v,i)=>{if(v==='1')ctx.fillRect(40+i%25*10,40+Math.floor(i/25)*10,10,10)})
 $('save').href=$('qr').toDataURL();$('save').download=el.value+'.png'
 $('use').disabled=s.passes.includes(el.value);$('use').textContent=$('use').disabled?'Used':'Check in'
}
function submitPass(code){
 if(code.trim())api({op:'arrival',code:code.trim().toUpperCase()},'Guest checked in')
}
function stopCamera(){stream?.getTracks().forEach(t=>t.stop());stream=null}
modal.onclose=stopCamera
async function scan(){
 const video=$('camera')
 try{
 stopCamera()
 const cameraStream=await navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'}})
 if(!modal.open||!video.isConnected){cameraStream.getTracks().forEach(t=>t.stop());return}
 stream=cameraStream;video.srcObject=stream;video.hidden=false;await video.play()
 const canvas=document.createElement('canvas'),detector=window.BarcodeDetector?new BarcodeDetector({formats:['qr_code']}):null
 if(!detector&&(window.BHOJ_API||location.hostname!=='127.0.0.1'))throw Error()
 canvas.width=640;canvas.height=640*video.videoHeight/video.videoWidth
 while(stream===cameraStream){
 let code
 if(detector)code=(await detector.detect(video))[0]?.rawValue
 else{
 canvas.getContext('2d').drawImage(video,0,0,canvas.width,canvas.height)
 code=(await (await fetch('/decode',{method:'POST',headers:{'Content-Type':'application/json'},body:await new Promise(r=>canvas.toBlob(r,'image/jpeg'))})).json()).code
 }
 if(stream!==cameraStream)return
 if(code){stopCamera();video.hidden=true;submitPass(code);return}
 await new Promise(r=>setTimeout(r,400))
 }
 }catch{stopCamera();if($('error'))$('error').textContent='Camera unavailable. Type the pass code instead.'}
}
api()
setInterval(()=>{if(s&&!modal.open&&!document.hidden)api()},8000)


const clock=m=>`${6+Math.floor(m/60)}:${String(m%60).padStart(2,'0')}`
const fogNames=['Clear','Light fog','Moderate fog','Dense fog']
function planning(){
 const c=s.settings,now=(s.history.length-1)*15
 const late=Math.max(0,...s.tasks.map(t=>t.late))
 return `<section id="planning">
 <div class="row"><h2>Cooking schedule</h2>${s.discarded?'':`<button class="link" onclick="conditions()">Edit conditions &amp; stations</button>`}</div>
 <p>${c.temp}°C &nbsp; · &nbsp; ${fogNames[c.fog]} &nbsp; · &nbsp; ${c.delay} min baraat delay &nbsp; · &nbsp; ${c.stations} stations</p>
 ${s.tasks.length?`<div class="callout ${late?'risk':''}"><strong>${late?`${late} min behind schedule`:'All batches fit'}</strong> &nbsp; ${s.tasks.length} batches due by ${clock(c.deadline)} PM</div>
 <div class="scroll"><table><thead><tr><th>Station</th><th>Dish</th><th>Portions</th><th>Start PM</th><th>Ready PM</th><th>Timing</th><th>Stock</th></tr></thead><tbody>
 ${s.tasks.map((t,j)=>`<tr><td>Station ${t.station}</td><td>${s.dishes[t.dish].name}</td><td>${t.qty}</td><td>${clock(now+t.start)}</td><td>${clock(now+t.end)}</td><td><b class="${t.late?'need':''}">${t.late?t.late+' min late':'On time'}</b></td><td><button class="link" onclick="batch(${j})">Log ready</button></td></tr>`).join('')}
 </tbody></table></div><small>Proposed batches only. Logging a finished batch updates stock and replans the remaining work.</small>`:'<p>No outstanding batches.</p>'}
 </section>`
}
function batch(j){
 const t=s.tasks[j]
 kitchen(t.dish)
 $('qty').value=t.qty
}
function conditions(){
 const c=s.settings
 show('Service conditions',`<form id="conditions"><label>Temperature (°C)<input id="temp" type="number" min="1" max="25" required value="${c.temp}"></label>
 <label>Visibility<select id="fog">${fogNames.map((v,i)=>`<option value="${i}" ${i===c.fog?'selected':''}>${v}</option>`).join('')}</select></label>
 <label>Baraat delay (minutes)<input id="delay" type="number" min="0" max="150" required value="${c.delay}"></label>
 <label>Cooking stations<input id="stations" type="number" min="1" max="6" required value="${c.stations}"></label>
 <label>Ready by (PM)<select id="deadline">${repeat(13,i=>`<option value="${i*15}" ${i*15===c.deadline?'selected':''}>${time(i)}</option>`)}</select></label>
 <small>Weather and delay affect predicted servings. Station count and deadline change the cooking schedule.</small>
 <button class="primary">Recalculate schedule</button></form>`)
 $('conditions').onsubmit=e=>{
 e.preventDefault()
 api({op:'settings',...Object.fromEntries(['temp','fog','delay','stations','deadline'].map(k=>[k,+$(k).value]))},'Forecast updated')
 }
}


function storageDetails(){
 const db=s.table
 show('Event storage',db?'<h2>'+s.storage+'</h2><p>AWS SDK for Python (Boto3)</p><p>Table <strong>'+db+'</strong></p><p>Item key <strong>active</strong></p><p>Last consistent read <strong>'+s.revision.slice(0,12)+'</strong></p><p>'+s.history.at(-1)+' guests checked in &middot; '+s.passes.length+' passes redeemed</p><small>Each update checks the previous revision before writing. '+(s.storage.includes('Local')?'This demo runs locally without cloud credentials.':'Running on AWS Lambda.')+'</small>':'<p>Local SQLite mode. Run Start-AWS.cmd to use DynamoDB Local.</p>')
 if(db){
  const button=document.createElement('button')
  button.textContent='View read result'
  button.onclick=()=>{
    show('Boto3 · get_item','<p>Selected fields from '+s.storage+'</p><pre id="dbread" style="background:#35192e;color:#ffce90;font:13px/1.8 monospace;padding:12px;white-space:pre-wrap;overflow-wrap:anywhere;border-radius:9px"></pre>')
    $('dbread').textContent=JSON.stringify({TableName:s.table,ConsistentRead:true,id:'active',revision:s.revision,guests:s.history.at(-1),passes:s.passes},null,2)
  }
  modal.append(button)
 }
}
