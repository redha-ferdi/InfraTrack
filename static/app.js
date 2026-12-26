"use strict";
const $=id=>document.getElementById(id);
let incidents=[], activeView="all", editingId=null, visible=[];
const statusClass={"Ouvert":"open","En cours":"progress","En attente":"waiting","Résolu":"resolved"};
const labels={all:"Tous les incidents",open:"Incidents actifs",breached:"SLA dépassés",resolved:"Incidents résolus"};
const dateFmt=new Intl.DateTimeFormat("fr-FR",{day:"2-digit",month:"short",hour:"2-digit",minute:"2-digit"});
const idLabel=id=>"INC-"+String(id).padStart(4,"0");
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function setError(id,message){const el=$(id);el.textContent=message||"";el.hidden=!message;}
async function request(path,options={}){
 const response=await fetch(path,{...options,headers:{"Content-Type":"application/json",...(options.headers||{})}});
 const data=await response.json();if(!response.ok)throw new Error(data.error||"Erreur serveur.");return data;
}
function chart(id,labels,values,classes){
 const parent=$(id);parent.replaceChildren();const max=Math.max(1,...values);
 labels.forEach((label,i)=>{
  const row=node("div",undefined,"bar-row");
  const track=node("div",undefined,"bar-track");
  const fill=node("div",undefined,"bar-fill "+classes[i]);fill.style.width=(100*values[i]/max)+"%";
  track.append(fill);row.append(node("span",label),track,node("span",values[i],"bar-value"));parent.append(row);
 });
}
function render(){
 const open=incidents.filter(i=>i.status!=="Résolu"),resolved=incidents.filter(i=>i.status==="Résolu");
 $("active").textContent=open.length;$("p1").textContent=open.filter(i=>i.priority==="P1").length;$("breached").textContent=open.filter(i=>i.sla_breached).length;
 $("mttr").textContent=resolved.length?(resolved.reduce((a,i)=>a+i.resolution_hours,0)/resolved.length).toLocaleString("fr-FR",{maximumFractionDigits:1})+" h":"—";
 const ps=["P1","P2","P3","P4"], ss=["Ouvert","En cours","En attente","Résolu"];
 chart("priority-chart",ps,ps.map(p=>open.filter(i=>i.priority===p).length),ps.map(p=>"bar-"+p.toLowerCase()));
 chart("status-chart",ss,ss.map(s=>incidents.filter(i=>i.status===s).length),["bar-p4","bar-p3","bar-wait","bar-resolved"]);
 const q=$("search").value.trim().toLocaleLowerCase("fr"),p=$("priority").value,s=$("status").value;
 visible=incidents.filter(i=>{
   if(activeView==="open"&&i.status==="Résolu")return false;
   if(activeView==="breached"&&(i.status==="Résolu"||!i.sla_breached))return false;
   if(activeView==="resolved"&&i.status!=="Résolu")return false;
   return (!p||i.priority===p)&&(!s||i.status===s)&&(!q||[i.title,i.service,i.assignee,idLabel(i.id)].some(v=>v.toLocaleLowerCase("fr").includes(q)));
 });
 $("table-title").textContent=labels[activeView];$("count").textContent=visible.length+" ticket"+(visible.length===1?"":"s");
 $("rows").replaceChildren();$("empty").hidden=visible.length>0;
 for(const i of visible){
   const tr=node("tr");const title=node("td");title.append(node("div",i.title,"ticket-title"),node("span",idLabel(i.id),"sub"));tr.append(title,node("td",i.service));
   for(const [text,cls] of [[i.priority,i.priority.toLowerCase()],[i.status,statusClass[i.status]]]){const td=node("td");td.append(node("span",text,"badge "+cls));tr.append(td);}
   tr.append(node("td",i.assignee));
   const sla=node("td");sla.append(node("span",i.sla_breached?"Dépassé":"Dans les délais","badge "+(i.sla_breached?"late":"ok")),node("span",dateFmt.format(new Date(i.sla_due)),"sub"));tr.append(sla);
   const td=node("td");const edit=node("button","Modifier","edit");edit.type="button";edit.setAttribute("aria-label","Modifier "+idLabel(i.id));edit.onclick=()=>openForm(i);td.append(edit);tr.append(td);$("rows").append(tr);
 }
}
async function load(){try{incidents=await request("/api/incidents");setError("error","");render();}catch(e){setError("error",e.message);}}
function openForm(i){
 editingId=i?.id??null;$("form").reset();setError("form-error","");$("form-title").textContent=i?"Modifier "+idLabel(i.id):"Nouvel incident";
 if(i)for(const k of ["title","service","priority","assignee","status","description"])$("form").elements.namedItem(k).value=i[k];
 $("dialog").showModal();$("form").elements.namedItem("title").focus();
}
function closeForm(){$("dialog").close();}
$("new").onclick=()=>openForm(null);$("close").onclick=closeForm;$("cancel").onclick=closeForm;
$("form").addEventListener("submit",async e=>{
 e.preventDefault();$("save").disabled=true;
 try{const data=Object.fromEntries(new FormData($("form")));await request(editingId?"/api/incidents/"+editingId:"/api/incidents",{method:editingId?"PUT":"POST",body:JSON.stringify(data)});closeForm();await load();}
 catch(err){setError("form-error",err.message);}finally{$("save").disabled=false;}
});
document.querySelectorAll(".nav").forEach(btn=>btn.onclick=()=>{activeView=btn.dataset.view;document.querySelectorAll(".nav").forEach(b=>b.classList.toggle("active",b===btn));$("status").value="";render();});
for(const id of ["search","priority","status"])$(id).addEventListener(id==="search"?"input":"change",render);
function csv(value){let text=String(value??"");if(/^\s*[=+\-@]/.test(text))text="'"+text;return '"'+text.replaceAll('"','""')+'"';}
$("export").onclick=()=>{
 const fields=["id","title","service","priority","status","assignee","created_at","sla_due","sla_breached"];
 const content="\uFEFF"+[fields.map(csv).join(";"),...visible.map(i=>fields.map(k=>csv(i[k])).join(";"))].join("\r\n");
 const url=URL.createObjectURL(new Blob([content],{type:"text/csv;charset=utf-8"}));
 const a=document.createElement("a");a.href=url;a.download="infratrack-incidents.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
load();
