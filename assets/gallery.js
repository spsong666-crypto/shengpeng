const works=[["1.jpg","1_2.jpg","1_3_side.jpg","1_4_detail_1.jpg","1_5_detail_2.jpg"],["2.jpg","2_2.jpg","2_3_side.jpg","2_4_detail_1.jpg","2_5_detail_2.jpg"],["3.jpg","3_2_side.jpg","3_3_detail_1.jpg","3_4_detail_2.jpg"],["4.jpg","4_2_side.jpg","4_3_detail_1.jpg","4_4_detail_2.jpg"],["5.jpg","5_2_restored.jpg","5_3_side.jpg","5_4_detail.jpg"],["6.jpg","6_2_side.jpg","6_3_detail_1.jpg","6_4_detail_2.jpg"],["7.jpg","7_2_side.jpg","7_3_detail.jpg"],["8.jpg","8_2_side.jpg","8_3_detail_1.jpg","8_4_detail_2.jpg"],["9.jpg","9_2_side.jpg","9_3_detail_1.jpg","9_4_detail_2.jpg"],["10.jpg","10_2.jpg","10_3_side.jpg","10_4_detail_1.jpg","10_5_detail_2.jpg","10_6_detail_3.jpg"],["11.jpg","11_2_side.jpg","11_3_detail_1.jpg","11_4_detail_2.jpg"],["12.jpg","12_2.jpg","12_3 side.jpg","12_4_detail_1.jpg","12_5_detail_2.jpg","12_6_detail_3.jpg"]];const workTitles=["Looking Within I","The Shared Void III","A Quiet Presence II","A Quiet Presence I","Embrace I","Embrace II","Field of Rest I","Field of Rest IV","Field of Rest III","Among Us I","Stillness IV","Stillness I"];const workSizes=["40 × 30 cm","50 × 70 cm","50 × 50 cm","70 × 50 cm","50 × 50 cm","50 × 50 cm","50 × 50 cm","50 × 50 cm","50 × 50 cm","50 × 70 cm","70 × 50 cm","70 × 50 cm"];const url=n=>"selected-works/"+encodeURIComponent(n),grid=document.querySelector("#grid"),dlg=document.querySelector("#detail"),galleryViewport=dlg&&dlg.querySelector(".gallery-viewport"),galleryTrack=dlg&&dlg.querySelector(".gallery-track"),thumbs=dlg&&dlg.querySelector(".thumbs"),galleryCount=dlg&&dlg.querySelector(".gallery-count"),detailTitle=dlg&&dlg.querySelector(".work-title"),detailDescription=dlg&&dlg.querySelector(".description"),zoomDialog=document.querySelector("#zoom-view"),zoomCanvas=zoomDialog&&zoomDialog.querySelector(".zoom-canvas"),zoomImage=zoomDialog&&zoomDialog.querySelector(".zoom-image");function optInfo(originalUrl){const decoded=decodeURIComponent(originalUrl);const prefix=(decoded.match(/^(\.\.\/)+/)||[""])[0];const rel=decoded.slice(prefix.length);const info=(window.optImages||{})[rel];if(!info||!info.variants||!info.variants.length)return null;const stem=rel.replace(/\.[^.]+$/,"");const variant=tier=>prefix+"assets/opt/"+stem.split("/").map(encodeURIComponent).join("/")+"-"+tier+".jpg";return{variants:info.variants,variant}}
function setResponsive(image,originalUrl,sizes){const opt=optInfo(originalUrl);if(!opt){image.src=originalUrl;return}image.src=opt.variant(opt.variants[opt.variants.length-1]);image.srcset=opt.variants.map(tier=>opt.variant(tier)+" "+tier+"w").join(", ");image.sizes=sizes}
function setThumb(image,originalUrl){const opt=optInfo(originalUrl);image.src=opt?opt.variant(opt.variants[0]):originalUrl}
let activeIndex=0,activeImages=[],activeResolver=null,activeLabel="",scrollFrame=0,zoomScale=1,zoomX=0,zoomY=0,pointerPoints=new Map(),pinchDistance=0,pinchScale=1,panPoint=null;function syncGallery(){if(!galleryViewport||!activeImages.length)return;const next=Math.max(0,Math.min(activeImages.length-1,Math.round(galleryViewport.scrollLeft/Math.max(1,galleryViewport.clientWidth))));if(next===activeIndex)return;activeIndex=next;thumbs.querySelectorAll("button").forEach((b,i)=>b.setAttribute("aria-pressed",String(i===activeIndex)));galleryCount.textContent=(activeIndex+1)+" / "+activeImages.length}function renderGallery(images,resolver,label,info){const altBase=label+((info&&info.year)?", "+info.year:"")+((info&&info.medium)?", "+info.medium:"");activeImages=images;activeResolver=resolver;activeLabel=label;activeIndex=0;galleryTrack.replaceChildren();thumbs.replaceChildren();images.forEach((file,i)=>{const slide=document.createElement("div");slide.className="gallery-slide";const trigger=document.createElement("button");trigger.type="button";trigger.className="zoom-trigger";trigger.setAttribute("aria-label","Enlarge image "+(i+1)+" of "+images.length+" for "+label);const image=document.createElement("img");image.className="large";image.loading=i===0?"eager":"lazy";image.decoding="async";setResponsive(image,resolver(file),"(max-width: 800px) 92vw, 640px");image.alt=altBase+" — image "+(i+1);trigger.append(image);trigger.addEventListener("click",()=>openZoom(i));slide.append(trigger);galleryTrack.append(slide);const thumb=document.createElement("button");thumb.type="button";thumb.setAttribute("aria-label","View image "+(i+1)+" of "+label);thumb.setAttribute("aria-pressed",String(i===0));const thumbImage=document.createElement("img");thumbImage.loading="lazy";setThumb(thumbImage,resolver(file));thumbImage.alt="";thumb.append(thumbImage);thumb.addEventListener("click",()=>galleryViewport.scrollTo({left:i*galleryViewport.clientWidth,behavior:"smooth"}));thumbs.append(thumb)});galleryViewport.scrollLeft=0;galleryCount.textContent=images.length?"1 / "+images.length:""}function openDetail(images,resolver,label,info){detailTitle.textContent=label;const details=typeof info==="string"?["Acrylic on canvas",info]:[info&&info.year,info&&info.medium,info&&(info.size||info.dimensions)].filter(Boolean);details.push("Price on request");detailDescription.textContent=details.join("\n");detailDescription.style.whiteSpace="pre-line";const enquireLink=dlg.querySelector(".detail-copy .link");if(enquireLink){const year=typeof info==="string"?"":(info&&info.year)||"";const medium=typeof info==="string"?"Acrylic on canvas":(info&&info.medium)||"";const size=typeof info==="string"?info:(info&&(info.size||info.dimensions))||"";const subject="Enquiry: "+[label,year,size].filter(Boolean).join(", ");const body="Hello Shengpeng,\n\nI am interested in \""+label+"\""+([year,medium,size].filter(Boolean).length?" ("+[year,medium,size].filter(Boolean).join(", ")+")":"")+". Could you please share its availability and price?\n\nThank you.";enquireLink.href="mailto:spsong.art@gmail.com?subject="+encodeURIComponent(subject)+"&body="+encodeURIComponent(body)}renderGallery(images,resolver,label,typeof info==="string"?{medium:"Acrylic on canvas"}:info);const workLink=dlg.querySelector(".work-page-link");if(workLink){const prefix=location.pathname.includes("/gallery/series/")?"../../../":"";workLink.href=prefix+"works/"+label.toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"")+".html"}dlg.showModal()}window.openArtworkDetail=openDetail;if(galleryViewport)galleryViewport.addEventListener("scroll",()=>{if(scrollFrame)return;scrollFrame=requestAnimationFrame(()=>{scrollFrame=0;syncGallery()})},{passive:true});function resetZoom(){zoomScale=1;zoomX=0;zoomY=0;pointerPoints.clear();panPoint=null;if(zoomImage)zoomImage.style.transform="translate3d(0,0,0) scale(1)"}function applyZoom(){if(zoomImage)zoomImage.style.transform="translate3d("+zoomX+"px,"+zoomY+"px,0) scale("+zoomScale+")"}function openZoom(index){if(!zoomDialog||!activeResolver)return;resetZoom();zoomImage.src=activeResolver(activeImages[index]);zoomImage.alt=activeLabel+" — enlarged image "+(index+1);zoomDialog.showModal()}if(zoomDialog){zoomDialog.querySelector(".zoom-close").addEventListener("click",()=>zoomDialog.close());zoomDialog.addEventListener("click",e=>{if(e.target===zoomDialog)zoomDialog.close()});zoomDialog.addEventListener("close",resetZoom);zoomCanvas.addEventListener("wheel",e=>{e.preventDefault();if(zoomScale===1)zoomScale=Math.min(5,Math.max(1.5,1.25*zoomCanvas.clientHeight/Math.max(1,zoomImage.clientHeight)));zoomX-=e.deltaX;zoomY-=e.deltaY;const maxX=Math.max(0,(zoomImage.clientWidth*zoomScale-zoomCanvas.clientWidth)/2),maxY=Math.max(0,(zoomImage.clientHeight*zoomScale-zoomCanvas.clientHeight)/2);zoomX=Math.max(-maxX,Math.min(maxX,zoomX));zoomY=Math.max(-maxY,Math.min(maxY,zoomY));applyZoom()},{passive:false});zoomCanvas.addEventListener("pointerdown",e=>{e.preventDefault();zoomCanvas.setPointerCapture(e.pointerId);pointerPoints.set(e.pointerId,{x:e.clientX,y:e.clientY});if(pointerPoints.size===2){const p=[...pointerPoints.values()];pinchDistance=Math.hypot(p[1].x-p[0].x,p[1].y-p[0].y);pinchScale=zoomScale}else panPoint={x:e.clientX,y:e.clientY}});zoomCanvas.addEventListener("pointermove",e=>{if(!pointerPoints.has(e.pointerId))return;const previous=pointerPoints.get(e.pointerId);pointerPoints.set(e.pointerId,{x:e.clientX,y:e.clientY});if(pointerPoints.size>=2){const p=[...pointerPoints.values()];const distance=Math.hypot(p[1].x-p[0].x,p[1].y-p[0].y);zoomScale=Math.max(1,Math.min(5,pinchScale*distance/Math.max(1,pinchDistance)))}else if(zoomScale>1){zoomX+=e.clientX-previous.x;zoomY+=e.clientY-previous.y}applyZoom()});const endPointer=e=>{pointerPoints.delete(e.pointerId);panPoint=null;if(pointerPoints.size===1)pinchScale=zoomScale};zoomCanvas.addEventListener("pointerup",endPointer);zoomCanvas.addEventListener("pointercancel",endPointer);zoomCanvas.addEventListener("lostpointercapture",endPointer)}if(dlg){}if(dlg){dlg.querySelector(".close").addEventListener("click",()=>dlg.close());dlg.addEventListener("click",e=>{if(e.target===dlg)dlg.close()})}function makeArtworkCaption(title,year,medium,size){const label=document.createElement("span");label.className="card-label";const first=document.createElement("span");first.className="caption-row";const name=document.createElement("span");name.className="artwork-name";name.textContent=title;const date=document.createElement("span");date.className="caption-year";date.textContent=year?", "+year:"";first.append(name,date);const details=document.createElement("span");details.className="caption-row caption-details";details.textContent=[medium,size].filter(Boolean).join(", ");label.append(first,details);return label}
const seriesData=window.seriesData||[];
/* Static cards (injected by tools/generate-work-pages.py) open the modal;
   without JS they link straight to the work page. */
function bindStaticCards(scope){document.querySelectorAll(scope+" .card[data-images]").forEach(card=>{card.addEventListener("click",event=>{event.preventDefault();let images=[];try{images=JSON.parse(card.dataset.images)}catch(e){}if(!images.length)return;const base=card.dataset.base||"";const prefix=location.pathname.includes("/gallery/series/")?"../../../":"";const resolver=file=>prefix+base.split("/").filter(Boolean).map(encodeURIComponent).join("/")+"/"+encodeURIComponent(file);openDetail(images,resolver,card.dataset.title,{year:card.dataset.year,medium:card.dataset.medium,size:card.dataset.size})})})}
window.bindStaticCards=bindStaticCards;bindStaticCards("#grid");bindStaticCards("#archive");
/* Archive period switch + series filter. Default: latest period only
   (all periods stay in the static HTML, so no-JS visitors see everything;
   JS collapses to one period on init). Deep links: #archive-2020-2023
   opens that period, #archive-all opens all, #archive the latest.
   Series and period filters overlay; if a combination would empty the
   Archive, the other filter resets to All instead of showing a blank. */
const periodButtons=[...document.querySelectorAll("[data-period-filter]")];
const periodValues=periodButtons.map(b=>b.dataset.periodFilter).filter(v=>v!=="All");
const latestPeriod=periodValues[0]||"All";
let activeSeries="All",activePeriod=latestPeriod;
function periodFromHash(){
 const m=location.hash.match(/^#archive-(\d{4})-(\d{4})$/);
 if(m){const value=m[1]+"–"+m[2];if(periodValues.includes(value))return value}
 if(location.hash==="#archive-all")return "All";
 return null;
}
function hashForPeriod(value){
 return value==="All"?"#archive-all":"#archive-"+value.replace("–","-");
}
function archiveHasMatch(){
 return [...document.querySelectorAll("#archive .card")].some(card=>
  (activeSeries==="All"||card.dataset.series===activeSeries)&&
  (activePeriod==="All"||card.dataset.period===activePeriod));
}
function syncPressed(){
 document.querySelectorAll("[data-series-filter]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.seriesFilter===activeSeries)));
 periodButtons.forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.periodFilter===activePeriod)));
}
function applyFilters(){
 document.querySelectorAll("#grid .card").forEach(card=>{card.hidden=activeSeries!=="All"&&card.dataset.series!==activeSeries});
 document.querySelectorAll("#archive .card").forEach(card=>{card.hidden=(activeSeries!=="All"&&card.dataset.series!==activeSeries)||(activePeriod!=="All"&&card.dataset.period!==activePeriod)});
 const sel=document.querySelector("#selected-works");
 if(sel)sel.hidden=![...document.querySelectorAll("#grid .card")].some(c=>!c.hidden);
 document.querySelectorAll(".archive-period").forEach(period=>{period.hidden=![...period.querySelectorAll(".card")].some(c=>!c.hidden)});
 const arch=document.querySelector("#archive");
 if(arch)arch.hidden=![...document.querySelectorAll("#archive .card")].some(c=>!c.hidden);
 syncPressed();
}
function scrollToArchive(){
 const arch=document.querySelector("#archive");
 if(arch)requestAnimationFrame(()=>arch.scrollIntoView({block:"start"}));
}
function setPeriod(value,scroll){
 activePeriod=value;
 if(!archiveHasMatch())activeSeries="All";
 applyFilters();
 if(scroll)scrollToArchive();
}
document.querySelectorAll("[data-series-filter]").forEach(btn=>{btn.addEventListener("click",()=>{
 activeSeries=btn.dataset.seriesFilter;
 if(!archiveHasMatch())activePeriod="All";
 applyFilters();
})});
periodButtons.forEach(btn=>{btn.addEventListener("click",()=>{
 setPeriod(btn.dataset.periodFilter,true);
 history.replaceState(null,"",hashForPeriod(activePeriod));
})});
if(periodButtons.length){
 const fromHash=periodFromHash();
 if(fromHash!==null)activePeriod=fromHash;
 applyFilters();
 if(fromHash!==null||location.hash==="#archive")scrollToArchive();
 window.addEventListener("hashchange",()=>{
  const value=periodFromHash();
  if(value!==null){setPeriod(value,true)}
  else if(location.hash==="#archive"){setPeriod(latestPeriod,true)}
 });
}
