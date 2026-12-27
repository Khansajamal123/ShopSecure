async function post(url,body={}){
  const res=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  const data=await res.json();
  if(!res.ok)throw new Error(data.error||"Request failed");
  return data;
}

let alarmEnabled=true,audioContext=null,alarmTimer=null,cartItems=[];
let currentIncidentActive=false,currentLoad=18;
let automaticIncidentTimer=null,telemetryInFlight=false;
let currentTrafficHistory=[];

function applyPageView(view){
  const dashboard=view==="dashboard";
  document.getElementById("storefrontView").hidden=dashboard;
  document.getElementById("dashboardView").hidden=!dashboard;
  document.body.classList.toggle("dashboard-mode",dashboard);
  if(!dashboard)document.body.classList.remove("nav-open");
}

function showDashboard(section="monitor"){
  applyPageView("dashboard");
  history.replaceState(null,"",`${window.location.pathname}${window.location.search}#${section}`);
  if(section==="monitor")window.scrollTo(0,0);
  else requestAnimationFrame(()=>document.getElementById(section)?.scrollIntoView({behavior:"smooth",block:"start"}));
}

function showStorefront(section="shop"){
  applyPageView("storefront");
  const hash=section==="shop"?"":`#${section}`;
  history.replaceState(null,"",`${window.location.pathname}${window.location.search}${hash}`);
  if(section==="shop")window.scrollTo(0,0);
  else requestAnimationFrame(()=>document.getElementById(section)?.scrollIntoView({behavior:"smooth",block:"start"}));
}

function syncPageViewFromHash(){
  const section=window.location.hash.slice(1);
  if(!section||section==="shop"||section==="products"||section==="about"){
    applyPageView("storefront");
    if(section)requestAnimationFrame(()=>document.getElementById(section)?.scrollIntoView({block:"start"}));
    return;
  }
  applyPageView("dashboard");
  requestAnimationFrame(()=>document.getElementById(section)?.scrollIntoView({block:"start"}));
}

function primeAudio(){
  const AudioCtx=window.AudioContext||window.webkitAudioContext;
  if(!AudioCtx)return;
  audioContext=audioContext||new AudioCtx();
  if(audioContext.state==="suspended")audioContext.resume();
}

function updateSoundLabels(){
  const toggleLabel=alarmEnabled?"🔊 Alarm sound: ON":"🔇 Alarm sound: OFF";
  document.getElementById("soundToggle").textContent=toggleLabel;
  document.getElementById("shopSoundToggle").textContent=toggleLabel;
  document.getElementById("alarmEnableButton").textContent=alarmEnabled?"🔊 Alarm sound ready":"🔇 Enable alarm sound";
}

function enableAlarmAudio(){
  alarmEnabled=true;
  primeAudio();
  updateSoundLabels();
  if(currentIncidentActive)startAlarm();
}

function startAlarm(){
  if(!alarmEnabled||alarmTimer)return;
  primeAudio();
  if(!audioContext)return;
  const playSiren=()=>{
    if(!alarmEnabled||!audioContext)return;
    const now=audioContext.currentTime;
    const oscillator=audioContext.createOscillator();
    const gain=audioContext.createGain();
    oscillator.type="sawtooth";
    oscillator.frequency.setValueAtTime(520,now);
    oscillator.frequency.exponentialRampToValueAtTime(1040,now+.32);
    oscillator.frequency.exponentialRampToValueAtTime(520,now+.68);
    gain.gain.setValueAtTime(.0001,now);
    gain.gain.exponentialRampToValueAtTime(.075,now+.04);
    gain.gain.setValueAtTime(.075,now+.56);
    gain.gain.exponentialRampToValueAtTime(.0001,now+.7);
    oscillator.connect(gain);
    gain.connect(audioContext.destination);
    oscillator.start(now);
    oscillator.stop(now+.72);
  };
  playSiren();
  alarmTimer=setInterval(playSiren,760);
}

function stopAlarm(){
  if(alarmTimer){clearInterval(alarmTimer);alarmTimer=null;}
}

function toggleSound(){
  alarmEnabled=!alarmEnabled;
  if(alarmEnabled)primeAudio();
  updateSoundLabels();
  if(!alarmEnabled)stopAlarm();
  else if(currentIncidentActive){primeAudio();startAlarm();}
}

function drawTrafficChart(){
  const xValues=[48,95,142,189,236,283,330,377,424,471,518,565,612,659,706,750];
  const history=currentTrafficHistory.slice(-16);
  const values=history.length?history.map(point=>Number(point.rps)||0):[0];
  const maximum=Math.max(100,...values)*1.12;
  const baseline=values.map((value,index)=>{
    const x=xValues[Math.round(index*(xValues.length-1)/Math.max(1,values.length-1))];
    const y=200-(value/maximum)*180;
    return {x,y:Math.max(20,Math.min(200,y))};
  });
  const alerts=xValues.map((x,index)=>{
    const point=baseline[Math.round(index*(baseline.length-1)/(xValues.length-1))];
    return {x,y:point?.y||198};
  });
  const toPath=points=>points.map((point,index)=>`${index?"L":"M"}${point.x} ${point.y.toFixed(1)}`).join(" ");
  const basePath=toPath(baseline),alertPath=toPath(alerts);
  document.getElementById("trafficBaseLine").setAttribute("d",basePath);
  document.getElementById("trafficBaseArea").setAttribute("d",`${basePath}V200H48Z`);
  document.getElementById("trafficAlertLine").setAttribute("d",alertPath);
  document.getElementById("trafficAlertArea").setAttribute("d",`${alertPath}V200H48Z`);
}

function setIncidentChart(active,intensity=0){
  currentIncidentActive=active;
  currentLoad=intensity;
  drawTrafficChart();
}

function updateStoreIncident(active,data){
  const banner=document.getElementById("storeIncident");
  banner.hidden=!active;
  if(!active)return;
  document.getElementById("storeAttackTitle").textContent=`SECURITY ALERT · ${data.attack_type.replaceAll("_"," ")} SIMULATION`;
  document.getElementById("storeAlertDetails").textContent=
    `${data.customer_errors} illustrative customer errors. Alarm is active; no real traffic was sent.`;
}

function renderTimeline(events){
  const timeline=document.getElementById("eventTimeline");
  timeline.dataset.events=JSON.stringify(events||[]);
  timeline.replaceChildren();
  if(!events||events.length===0){
    const empty=document.createElement("p");
    empty.className="empty-state";
    empty.textContent="No events yet. Run a safe simulation to populate the timeline.";
    timeline.appendChild(empty);
    return;
  }
  events.forEach(event=>{
    const item=document.createElement("article");
    item.className="timeline-item "+(event.type==="ALERT"?"timeline-alert":"timeline-recovery");
    const dot=document.createElement("span");
    dot.className="timeline-dot";
    const content=document.createElement("div");
    content.className="timeline-copy";
    const heading=document.createElement("strong");
    heading.textContent=event.type==="ALERT"?`ALERT · ${event.attack_type.replaceAll("_"," ")}`:"RECOVERY";
    const description=document.createElement("span");
    description.textContent=event.message;
    const time=document.createElement("time");
    time.textContent=event.time;
    content.append(heading,description);
    item.append(dot,content,time);
    timeline.appendChild(item);
  });
}

function updateSourceActivity(data){
  const sourceCounts=data.source_counts||{};
  const counts=[
    Number(sourceCounts["192.0.2.21"]||0),
    Number(sourceCounts["198.51.100.42"]||0),
    Number(sourceCounts["203.0.113.17"]||0)
  ];
  document.getElementById("sourceCountA").textContent=`${counts[0]} flows`;
  document.getElementById("sourceCountB").textContent=`${counts[1]} flows`;
  document.getElementById("sourceCountC").textContent=`${counts[2]} flows`;
  document.querySelectorAll(".source-dot").forEach((dot,index)=>{
    dot.classList.toggle("source-active",!!data.alert_active&&counts[index]>0);
  });
}

function formatPrice(value){
  return `PKR ${new Intl.NumberFormat("en-PK").format(value)}`;
}

function cartQuantity(){
  return cartItems.reduce((total,item)=>total+item.quantity,0);
}

function updateCartUI(){
  const quantity=cartQuantity();
  document.getElementById("bagCount").textContent=quantity;
  document.querySelector(".shop-cart").setAttribute("aria-label",`View shopping bag, ${quantity} ${quantity===1?"item":"items"}`);
  document.getElementById("cartItemCount").textContent=`${quantity} ${quantity===1?"item":"items"}`;
  document.getElementById("cartSubtotal").textContent=formatPrice(
    cartItems.reduce((total,item)=>total+item.price*item.quantity,0)
  );
  document.getElementById("cartIncidentNote").hidden=!currentIncidentActive;
  document.getElementById("checkoutButton").disabled=currentIncidentActive||quantity===0;

  const list=document.getElementById("cartItems");
  list.replaceChildren();
  if(cartItems.length===0){
    const empty=document.createElement("p");
    empty.className="cart-empty";
    empty.textContent="Your bag is empty. Add a product to see it here.";
    list.appendChild(empty);
  }else{
    cartItems.forEach(item=>{
      const row=document.createElement("article");
      row.className="cart-item";
      const art=document.createElement("span");
      art.className="cart-item-art";
      art.textContent=item.emoji;
      const details=document.createElement("div");
      details.className="cart-item-details";
      const name=document.createElement("strong");
      name.textContent=item.name;
      const price=document.createElement("span");
      price.textContent=`${formatPrice(item.price)} each`;
      details.append(name,price);
      const actions=document.createElement("div");
      actions.className="cart-item-actions";
      const decrement=document.createElement("button");
      decrement.type="button";
      decrement.className="cart-quantity-button";
      decrement.textContent="−";
      decrement.setAttribute("aria-label",`Remove one ${item.name}`);
      decrement.addEventListener("click",()=>changeCartQuantity(item.name,-1));
      const quantityLabel=document.createElement("span");
      quantityLabel.textContent=item.quantity;
      const increment=document.createElement("button");
      increment.type="button";
      increment.className="cart-quantity-button";
      increment.textContent="+";
      increment.disabled=currentIncidentActive;
      increment.setAttribute("aria-label",`Add one ${item.name}`);
      increment.addEventListener("click",()=>changeCartQuantity(item.name,1));
      actions.append(decrement,quantityLabel,increment);
      const lineTotal=document.createElement("strong");
      lineTotal.className="cart-item-total";
      lineTotal.textContent=formatPrice(item.price*item.quantity);
      row.append(art,details,actions,lineTotal);
      list.appendChild(row);
    });
  }
  const note=document.getElementById("cartNote");
  if(note&&!currentIncidentActive){
    note.classList.remove("cart-error");
    note.textContent=quantity?`${quantity} sample item(s) in your bag. No purchase is made.`:"Your bag is empty.";
  }
}

function openCart(){
  updateCartUI();
  document.getElementById("cartDrawer").hidden=false;
  document.body.classList.add("cart-open");
  document.querySelector(".cart-close").focus();
}

function closeCart(){
  document.getElementById("cartDrawer").hidden=true;
  document.body.classList.remove("cart-open");
  document.querySelector(".shop-cart").focus();
}

function changeCartQuantity(name,change){
  if(change>0&&currentIncidentActive){
    document.getElementById("cartActionStatus").textContent="Adding items is paused during this simulated incident.";
    return;
  }
  const item=cartItems.find(entry=>entry.name===name);
  if(!item)return;
  item.quantity+=change;
  if(item.quantity<=0)cartItems=cartItems.filter(entry=>entry.name!==name);
  document.getElementById("cartActionStatus").textContent="";
  updateCartUI();
}

function clearCart(){
  cartItems=[];
  document.getElementById("cartActionStatus").textContent="Bag cleared.";
  updateCartUI();
}

function demoCheckout(){
  const status=document.getElementById("cartActionStatus");
  if(currentIncidentActive)status.textContent="Checkout is paused until the simulated incident is recovered.";
  else if(cartItems.length===0)status.textContent="Add an item before continuing.";
  else status.textContent="Demo only: no order was placed and no payment was processed.";
}

function showClientError(error){
  document.getElementById("incidentBanner").hidden=false;
  document.getElementById("incidentText").textContent="The local demo could not complete this action: "+error;
  document.getElementById("incidentErrorCount").textContent="!";
  document.getElementById("message").textContent="Demo error: "+error;
  document.getElementById("eventBadge").textContent="Action failed";
  document.querySelector(".sidebar-status").classList.add("incident");
  document.getElementById("storeStatus").textContent="Demo action error";
  document.getElementById("systemAlert").textContent="Error";
  document.getElementById("alertMeter").style.width="100%";
  document.getElementById("eventBadge").textContent="Action failed";
  renderTimeline([{time:new Date().toLocaleTimeString(),type:"ALERT",attack_type:"LOCAL DEMO ERROR",message:error}]);
  currentIncidentActive=true;
  document.getElementById("storeIncident").hidden=false;
  document.getElementById("storeAttackTitle").textContent="LOCAL DEMO ERROR";
  document.getElementById("storeAlertDetails").textContent="The simulation action failed: "+error;
  setIncidentChart(true,65);
  startAlarm();
}

function update(data){
  currentTrafficHistory=Array.isArray(data.traffic_history)?data.traffic_history:[];
  document.getElementById("rps").textContent=data.requests_per_second;
  document.getElementById("load").textContent=data.server_load+"%";
  document.getElementById("records").textContent=data.total_records;
  document.getElementById("normalRecords").textContent=data.normal_records||0;
  document.getElementById("scenarioNumber").textContent=data.scenario_number||0;
  document.getElementById("errors").textContent=data.customer_errors||0;
  document.getElementById("message").textContent=data.last_message;
  document.getElementById("systemRecords").textContent=data.total_records;
  document.getElementById("systemLoad").textContent=data.server_load+"%";
  document.getElementById("recordsMeter").style.width=Math.min(100,data.total_records/30)+"%";
  document.getElementById("loadMeter").style.width=data.server_load+"%";

  const active=!!data.alert_active;
  document.getElementById("autoModeStatus").textContent=active
    ?"Incident active · auto mode resumes after recovery"
    :document.getElementById("autoModeToggle").checked?"System normal":"Automatic mode paused";
  currentIncidentActive=active;
  currentLoad=data.server_load;
  updateStoreIncident(active,data);
  updateSourceActivity(data);
  renderTimeline(data.recent_events);
  document.getElementById("incidentBanner").hidden=!active;
  document.getElementById("incidentText").textContent=active
    ?`${data.attack_type.replaceAll("_"," ")} pattern · Triggered by ${data.last_trigger}. No network traffic was sent.`:"";
  document.getElementById("incidentErrorCount").textContent=data.customer_errors||0;
  document.getElementById("eventBadge").textContent=active?"Simulated alert":data.last_trigger==="Reset"?"Reset":"No active alert";
  document.getElementById("systemAlert").textContent=active?"Active":"Normal";
  document.getElementById("alertMeter").style.width=active?"100%":"8%";
  document.querySelector(".sidebar-status").classList.toggle("incident",active);
  document.getElementById("storeStatus").textContent=active?"Incident simulated":"System operational";
  setIncidentChart(active,data.server_load);
  updateCartUI();
  if(active)startAlarm();else stopAlarm();

  const holder=document.getElementById("clusterBars");
  holder.innerHTML="";
  const entries=Object.entries(data.last_clusters||{});
  if(!entries.length){
    holder.innerHTML='<p class="empty-state">Run a scenario to see generated records grouped by cluster.</p>';
    return;
  }
  const max=Math.max(...entries.map(entry=>entry[1]));
  entries.sort((a,b)=>Number(a[0])-Number(b[0])).forEach(([id,count])=>{
    const row=document.createElement("div");
    row.className="cluster-row";
    row.innerHTML=`<span>Cluster ${id}<b>${count}</b></span><div class="cluster-track"><div class="cluster-fill" style="width:${count/max*100}%"></div></div>`;
    holder.appendChild(row);
  });
}

async function runScenario(trigger,attackType="RANDOM"){
  if(trigger!=="Automatic background simulation")cancelAutomaticIncident("Manual demo started");
  primeAudio();
  try{
    update(await post("/api/simulate",{attack_type:attackType,trigger}));
  }catch(error){showClientError(error.message);}
}

function storefrontSimulation(trigger="Storefront security demo"){
  runScenario(trigger,"RANDOM");
}

function scheduleAutomaticIncident(delayOverride=null){
  cancelAutomaticIncident();
  if(!document.getElementById("autoModeToggle").checked)return;
  if(currentIncidentActive){
    document.getElementById("autoModeStatus").textContent="Incident active · auto mode resumes after recovery";
    return;
  }
  const delay=delayOverride===null?Number(document.getElementById("autoInterval").value)*1000:delayOverride;
  document.getElementById("autoModeStatus").textContent=`Next incident in ${Math.ceil(delay/1000)} sec`;
  automaticIncidentTimer=setTimeout(()=>{
    automaticIncidentTimer=null;
    document.getElementById("autoModeStatus").textContent="Incident generated";
    if(document.getElementById("autoModeToggle").checked&&!currentIncidentActive)
      runScenario("Automatic background simulation","RANDOM");
  },delay);
}

function cancelAutomaticIncident(message="Automatic mode paused"){
  if(automaticIncidentTimer){clearTimeout(automaticIncidentTimer);automaticIncidentTimer=null;}
  const status=document.getElementById("autoModeStatus");
  if(status)status.textContent=message;
}

function toggleAutoMode(enabled){
  if(enabled)scheduleAutomaticIncident();
  else cancelAutomaticIncident();
}

function rescheduleAutomaticIncident(){
  if(document.getElementById("autoModeToggle").checked&&!currentIncidentActive)scheduleAutomaticIncident();
}

function manualSimulation(){runScenario("Manual control panel",document.getElementById("attackType").value);}
function triggerSuspiciousLink(event){event.preventDefault();runScenario("Suspicious product link","RANDOM");}

async function normalTraffic(){
  try{
    update(await post("/api/normal"));
    scheduleAutomaticIncident();
  }
  catch(error){showClientError(error.message);}
}

async function resetDemo(){
  try{
    update(await post("/api/reset"));
    scheduleAutomaticIncident();
  }
  catch(error){showClientError(error.message);}
}

async function pollTelemetry(){
  if(document.hidden||!currentIncidentActive||telemetryInFlight)return;
  telemetryInFlight=true;
  try{update(await post("/api/telemetry"));}
  catch(error){showClientError(error.message);}
  finally{telemetryInFlight=false;}
}

let uploadedCsvText="";

async function loadExplorer(){
  try{
    const result=await fetch("/api/explorer").then(response=>{
      if(!response.ok)throw new Error("Could not load cluster explorer");
      return response.json();
    });
    const plot=document.getElementById("explorerPlot");
    plot.replaceChildren();
    const grid=document.createElementNS("http://www.w3.org/2000/svg","g");
    grid.setAttribute("class","plot-grid");
    for(let index=0;index<5;index++){
      const line=document.createElementNS("http://www.w3.org/2000/svg","line");
      line.setAttribute("x1","40");line.setAttribute("x2","680");
      line.setAttribute("y1",String(30+index*50));line.setAttribute("y2",String(30+index*50));
      grid.appendChild(line);
    }
    plot.appendChild(grid);
    const xs=result.points.map(point=>point.x),ys=result.points.map(point=>point.y);
    const minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);
    const colors=["#4389ff","#32d583","#f6a83b","#ff4d61","#9b78ff","#61d6df"];
    result.points.forEach(point=>{
      const dot=document.createElementNS("http://www.w3.org/2000/svg","circle");
      dot.setAttribute("cx",String(40+(point.x-minX)/(maxX-minX||1)*640));
      dot.setAttribute("cy",String(230-(point.y-minY)/(maxY-minY||1)*200));
      dot.setAttribute("r","2.2");
      dot.setAttribute("fill",colors[point.cluster%colors.length]);
      dot.setAttribute("opacity",".48");
      dot.setAttribute("tabindex","0");
      dot.setAttribute("role","button");
      dot.setAttribute("aria-label",`Cluster ${point.cluster}`);
      const show=()=>showCluster(point.cluster,result.clusters);
      dot.addEventListener("click",show);
      dot.addEventListener("keydown",event=>{
        if(event.key==="Enter"||event.key===" "){event.preventDefault();show();}
      });
      plot.appendChild(dot);
    });
  }catch(error){
    document.getElementById("clusterDetail").textContent=error.message;
  }
}

function showCluster(cluster,details){
  const detail=details[String(cluster)];
  if(!detail)return;
  const mix=Object.entries(detail.label_mix).sort((a,b)=>b[1]-a[1]);
  document.getElementById("clusterDetail").innerHTML=
    `<strong>Cluster ${cluster}</strong> · ${detail.size} records · `+
    mix.map(([label,count])=>`${label}: ${count}`).join(" · ");
}

function drawMetricChart(svgId,kValues,key,color){
  const svg=document.getElementById(svgId);
  svg.replaceChildren();
  const entries=Object.entries(kValues).map(([k,value])=>[Number(k),Number(value[key])]);
  const min=Math.min(...entries.map(entry=>entry[1])),max=Math.max(...entries.map(entry=>entry[1]));
  const points=entries.map(([k,value])=>{
    const x=35+(k-2)/(8)*(340);
    const y=125-(value-min)/(max-min||1)*95;
    return [x,y,k,value];
  });
  points.forEach(([x,y,k,value])=>{
    const circle=document.createElementNS("http://www.w3.org/2000/svg","circle");
    circle.setAttribute("cx",String(x));circle.setAttribute("cy",String(y));
    circle.setAttribute("r","4");circle.setAttribute("fill",color);
    svg.appendChild(circle);
  });
  for(let index=1;index<points.length;index++){
    const previous=points[index-1],current=points[index];
    const line=document.createElementNS("http://www.w3.org/2000/svg","line");
    line.setAttribute("x1",String(previous[0]));
    line.setAttribute("y1",String(previous[1]));
    line.setAttribute("x2",String(current[0]));
    line.setAttribute("y2",String(current[1]));
    line.setAttribute("stroke",color);line.setAttribute("stroke-width","2");
    svg.appendChild(line);
  }
}

async function loadEvaluation(){
  try{
    const result=await fetch("/api/evaluation").then(response=>{
      if(!response.ok)throw new Error("Could not load model evaluation");
      return response.json();
    });
    document.getElementById("evaluationMetrics").innerHTML=
      `<span><strong>ARI</strong> ${result.ari}</span>`+
      `<span><strong>NMI</strong> ${result.nmi}</span>`+
      `<small>${result.explanation}</small>`;
    drawMetricChart("elbowChart",result.k_values,"inertia","#4389ff");
    drawMetricChart("silhouetteChart",result.k_values,"silhouette","#32d583");
    document.getElementById("elbowChart").setAttribute("aria-label","Elbow chart");
    document.getElementById("silhouetteChart").setAttribute("aria-label","Silhouette chart");
    document.getElementById("anomalySummary").innerHTML=
      `<strong>${result.anomaly.threshold}</strong><span>Suggested benign P95 threshold</span>`+
      `<small>${result.anomaly.limits}</small>`;
    const heatmap=document.getElementById("labelHeatmap");
    heatmap.replaceChildren();
    Object.entries(result.heatmap).forEach(([cluster,mix])=>{
      const row=document.createElement("div");
      row.className="heatmap-row";
      row.innerHTML=`<strong>Cluster ${cluster}</strong>`;
      Object.entries(mix).forEach(([label,count])=>{
        const cell=document.createElement("span");
        cell.textContent=`${label}: ${count}`;
        row.appendChild(cell);
      });
      heatmap.appendChild(row);
    });
  }catch(error){
    document.getElementById("evaluationMetrics").textContent=error.message;
  }
}

async function toggleDefence(button){
  const enabled=!button.classList.contains("enabled");
  try{
    const result=await post("/api/defence",{defence:button.dataset.defence,enabled});
    button.classList.toggle("enabled",enabled);
    button.textContent=`${enabled?"Disable":"Enable"} ${button.dataset.defence.replaceAll("_"," ")}`;
    const active=Object.entries(result.defences).filter(([,value])=>value).map(([name])=>name.replaceAll("_"," "));
    document.getElementById("defenceStatus").textContent=
      active.length?`Active simulation defences: ${active.join(", ")}. No real systems are changed.`
        :"All simulation defences are off.";
  }catch(error){showClientError(error.message);}
}

async function analyseCsv(event){
  event.preventDefault();
  const file=document.getElementById("csvFile").files[0];
  if(!file)return;
  if(file.size>1000000){
    document.getElementById("uploadStatus").textContent="Error: file exceeds the 1 MB limit.";
    return;
  }
  const status=document.getElementById("uploadStatus");
  status.textContent="Analysing in memory...";
  const form=new FormData();
  form.append("file",file);
  try{
    const response=await fetch("/api/analyse",{method:"POST",body:form});
    const result=await response.json();
    if(!response.ok)throw new Error(result.error||"Upload failed");
    uploadedCsvText=result.csv;
    status.textContent=`${result.rows} rows analysed. ${Object.entries(result.cluster_sizes).map(([cluster,count])=>`Cluster ${cluster}: ${count}`).join(" · ")}`;
    document.getElementById("downloadAssignments").hidden=false;
  }catch(error){
    status.textContent=`Error: ${error.message}`;
  }
}

function downloadAssignments(){
  if(!uploadedCsvText)return;
  const blob=new Blob([uploadedCsvText],{type:"text/csv;charset=utf-8"});
  const url=URL.createObjectURL(blob);
  const link=document.createElement("a");
  link.href=url;link.download="shopsecure-cluster-assignments.csv";
  document.body.appendChild(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}

async function runGuidedDemo(){
  const steps=document.querySelectorAll("#guidedSteps li");
  steps.forEach(step=>step.classList.remove("active","complete"));
  const delay=900;
  for(let index=0;index<steps.length;index++){
    const step=steps[index];
    step.classList.add("active");
    if(step.dataset.step==="attack")await runScenario("Guided demo","SYN_FLOOD");
    if(step.dataset.step==="defence")await post("/api/defence",{defence:"rate_limit",enabled:true});
    if(step.dataset.step==="recovery")await normalTraffic();
    await new Promise(resolve=>setTimeout(resolve,delay));
    step.classList.remove("active");step.classList.add("complete");
  }
}

function exportReport(){
  const snapshot={
    generated_at:new Date().toISOString(),
    alert_active:currentIncidentActive,
    attack_type:document.getElementById("incidentText").textContent,
    total_synthetic_records:document.getElementById("records").textContent,
    normal_baseline_records:document.getElementById("normalRecords").textContent,
    simulated_customer_errors:document.getElementById("errors").textContent,
    illustrative_server_load:document.getElementById("load").textContent,
    recent_events:JSON.parse(document.getElementById("eventTimeline").dataset.events||"[]")
  };
  const escape=value=>`"${String(value??"").replaceAll('"','""')}"`;
  const lines=["section,time,event,scenario,details",
    `summary,${escape(snapshot.generated_at)},${escape(snapshot.alert_active?"Active alert":"No active alert")},${escape(snapshot.attack_type)},${escape(`flows=${snapshot.total_synthetic_records}; errors=${snapshot.simulated_customer_errors}; illustrative load=${snapshot.illustrative_server_load}`)}`];
  snapshot.recent_events.forEach(event=>lines.push(
    `event,${escape(event.time)},${escape(event.type)},${escape(event.attack_type)},${escape(event.message)}`
  ));
  const blob=new Blob([lines.join("\r\n")],{type:"text/csv;charset=utf-8"});
  const url=URL.createObjectURL(blob);
  const link=document.createElement("a");
  link.href=url;
  link.download="shopsecure-simulation-report.csv";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}

function addCart(name="Sample product",price=0,emoji="📦"){
  const note=document.getElementById("cartNote");
  if(currentIncidentActive){
    note.textContent="⚠ Simulated request error: the demo is showing an incident. Recover to continue.";
    note.classList.add("cart-error");
    if(!document.getElementById("cartDrawer").hidden)
      document.getElementById("cartActionStatus").textContent="Adding items is paused during this simulated incident.";
    return;
  }
  const item=cartItems.find(entry=>entry.name===name);
  if(item)item.quantity++;
  else cartItems.push({name,price,emoji,quantity:1});
  document.getElementById("cartActionStatus").textContent="";
  updateCartUI();
}

window.addEventListener("hashchange",syncPageViewFromHash);
document.addEventListener("pointerdown",primeAudio,{once:true});
document.addEventListener("visibilitychange",()=>{
  if(document.hidden)cancelAutomaticIncident("Paused while this tab is hidden");
  else if(document.getElementById("autoModeToggle").checked&&!currentIncidentActive)scheduleAutomaticIncident();
});
document.addEventListener("keydown",event=>{
  if(event.key==="Escape"&&!document.getElementById("cartDrawer").hidden)closeCart();
});
applyPageView(window.location.hash&&window.location.hash!=="#shop"&&window.location.hash!=="#products"&&window.location.hash!=="#about"?"dashboard":"storefront");
fetch("/api/status").then(response=>response.json()).then(data=>{
  update(data);
  scheduleAutomaticIncident(12000+Math.random()*8000);
}).catch(()=>{
  document.getElementById("message").textContent="Start the Flask server to use the dashboard.";
});
loadExplorer();
loadEvaluation();
setInterval(drawTrafficChart,850);
setInterval(pollTelemetry,2000);
