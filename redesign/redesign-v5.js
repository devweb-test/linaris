/* Local store search and a connected map with a same-size offline fallback. */
(() => {
 const section=document.querySelector('.rd-stores');
 if(!section)return;
 const config=JSON.parse(document.getElementById('redesign-store-data').textContent);
 const stores=config.stores, search=section.querySelector('input[type="search"]');
 const count=section.querySelector('.rd-store-count'),empty=section.querySelector('.rd-store-empty');
 const shell=section.querySelector('.rd-store-map-shell'),canvas=document.getElementById('store-map');
 const fallback=section.querySelector('.rd-map-fallback'),retry=section.querySelector('.rd-map-retry');
 const rows=[...section.querySelectorAll('.rd-store')];
 let filter='all',visible=stores,selected=null,map=null,tiles=null,markers=null,timeout=null,activated=false;
 const normalize=value=>value.toLocaleLowerCase('ru').replace(/ё/g,'е').trim();
 function unavailable(state){shell.dataset.mapState=state;canvas.inert=true;fallback.hidden=false;}
 function ready(){shell.dataset.mapState='ready';canvas.inert=false;fallback.hidden=true;clearTimeout(timeout);}
 function popup(record){
  const box=document.createElement('div');box.className='rd-store-popup';
  const title=document.createElement('strong');title.textContent=record.address;box.append(title);
  const phone=document.createElement('a');phone.href='tel:'+record.phone.replace(/[^+\d]/g,'');phone.textContent=record.phone;box.append(phone);
  const route=document.createElement('a');route.href=record.map_url;route.target='_blank';route.rel='noopener';route.textContent='Построить маршрут';box.append(route);
  return box;
 }
 function selectStore(id,fromMarker=false){
  selected=id;
  rows.forEach(row=>{row.open=row.dataset.storeId===id;row.classList.toggle('is-selected',row.open);});
  const record=stores.find(store=>store.id===id);
  if(fromMarker){const row=rows.find(row=>row.dataset.storeId===id);row?.scrollIntoView({block:'nearest',behavior:'smooth'});}
  if(map&&record){
   const marker=markers?.getLayers().find(marker=>marker.storeId===id);
   if(marker){map.setView(marker.getLatLng(),14,{animate:!matchMedia('(prefers-reduced-motion: reduce)').matches});marker.openPopup();}
  }
 }
 function paintMarkers(){
  shell.dataset.visibleStores=String(visible.length);
  if(!map)return;
  markers.clearLayers();
  visible.forEach(record=>{
   const marker=L.marker([record.lat,record.lng],{title:record.address,icon:L.divIcon({className:'rd-map-marker'+(record.auto_service?' rd-map-marker-auto':''),html:'<span><b>'+record.id+'</b></span>',iconSize:[34,42],iconAnchor:[17,42],popupAnchor:[0,-40]})});
   marker.storeId=record.id;marker.bindPopup(popup(record));marker.on('click',()=>selectStore(record.id,true));markers.addLayer(marker);
  });
  shell.dataset.visibleStores=String(visible.length);
  if(visible.length){map.fitBounds(visible.map(record=>[record.lat,record.lng]),{padding:[45,45],maxZoom:13,animate:false});}
 }
 function loadTiles(){
  if(!activated)return;
  if(!navigator.onLine){unavailable('offline');return;}
  if(!window.L){unavailable('unavailable');return;}
  if(!map){
   const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
   map=L.map(canvas,{scrollWheelZoom:false,zoomControl:true,attributionControl:true,fadeAnimation:!reduced,zoomAnimation:!reduced});
   markers=L.featureGroup().addTo(map);paintMarkers();
   new ResizeObserver(()=>map.invalidateSize({pan:false})).observe(shell);
  }
  clearTimeout(timeout);unavailable('loading');
  if(tiles)tiles.remove();
  let successful=0;
  tiles=L.tileLayer(config.tile_url||'https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,updateWhenIdle:true,keepBuffer:1,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors'});
  tiles.on('tileload',event=>{if(event.tile.naturalWidth>0){successful++;shell.dataset.loadedTiles=String(successful);}});
  tiles.on('load',()=>{if(successful>=4)ready();});
  tiles.addTo(map);
  timeout=setTimeout(()=>{if(shell.dataset.mapState!=='ready')unavailable('unavailable');},10000);
 }
 function update(){
  const query=normalize(search.value);
  visible=stores.filter(record=>(filter!=='auto'||record.auto_service)&&normalize(record.address+' '+record.phone).includes(query));
  const ids=new Set(visible.map(record=>record.id));rows.forEach(row=>{row.hidden=!ids.has(row.dataset.storeId);});
  count.textContent='Найдено центров: '+visible.length;empty.hidden=visible.length>0;
  paintMarkers();
  if(selected&&!ids.has(selected)){selected=null;rows.forEach(row=>row.open=false);}
 }
 rows.forEach(row=>row.querySelector('summary').addEventListener('click',event=>{event.preventDefault();if(row.open){row.open=false;row.classList.remove('is-selected');selected=null;}else selectStore(row.dataset.storeId);}));
 search.addEventListener('input',update);
 section.querySelectorAll('[data-store-filter]').forEach(button=>button.addEventListener('click',()=>{
  filter=button.dataset.storeFilter;section.querySelectorAll('[data-store-filter]').forEach(other=>other.setAttribute('aria-pressed',String(other===button)));update();
 }));
 empty.querySelector('button').addEventListener('click',()=>{search.value='';filter='all';section.querySelectorAll('[data-store-filter]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.storeFilter==='all')));update();search.focus();});
 retry.addEventListener('click',()=>{activated=true;loadTiles();});
 window.addEventListener('online',loadTiles);window.addEventListener('offline',()=>unavailable('offline'));
 shell.dataset.mapState=navigator.onLine?'waiting':'offline';shell.dataset.visibleStores=String(stores.length);
 const observer=new IntersectionObserver(entries=>{if(entries.some(entry=>entry.isIntersecting)){activated=true;loadTiles();observer.disconnect();}},{rootMargin:'350px'});observer.observe(shell);
 // Contact data remains usable even when the map cannot connect.
 rows[0].open=true;rows[0].classList.add('is-selected');selected=stores[0].id;
})();
