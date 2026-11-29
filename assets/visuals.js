(() => {
  'use strict';
  const root = document.querySelector('#network');
  const svg = root && root.querySelector('#relationshipMap');
  if (!svg) return;
  const frame = root.querySelector('#networkFrame');
  const stage = root.querySelector('#networkStage');
  const nodes = [...svg.querySelectorAll('[data-map-node]')];
  const edges = [...svg.querySelectorAll('[data-map-relation]')];
  const records = [...root.querySelectorAll('[data-relation-record]')];
  const selection = root.querySelector('#networkSelection');
  const related = root.querySelector('#networkRelated');
  const locate = root.querySelector('#networkLocate');
  const empty = root.querySelector('#networkEvidenceEmpty');
  const evidence = root.querySelector('#networkEvidence');
  const clear = root.querySelector('#networkClear');
  const fullscreen = root.querySelector('#networkFullscreen');
  const width = Number(svg.dataset.width), height = Number(svg.dataset.height);
  const camera = {x:width/2, y:height/2, zoom:1};
  let viewWidth = width, viewHeight = height;
  let selectedNode = null, selectedRelation = null;
  let suppressClickUntil = 0;
  const clamp = (n, min, max) => Math.min(max, Math.max(min, n));

  function drawCamera() {
    const ratio = stage.clientWidth / Math.max(stage.clientHeight, 1);
    const w = Math.max(width, height * ratio) / camera.zoom;
    const h = Math.max(height, width / ratio) / camera.zoom;
    viewWidth = w; viewHeight = h;
    camera.x = w >= width + 140 ? width/2 : clamp(camera.x, w/2 - 70, width - w/2 + 70);
    camera.y = h >= height + 110 ? height/2 : clamp(camera.y, h/2 - 55, height - h/2 + 55);
    svg.setAttribute('viewBox', `${camera.x-w/2} ${camera.y-h/2} ${w} ${h}`);
    root.querySelector('#networkZoom').textContent = Math.round(camera.zoom*100) + '%';
    root.querySelector('[data-map-zoom="out"]').disabled = camera.zoom <= 1;
    root.querySelector('[data-map-zoom="in"]').disabled = camera.zoom >= 4;
  }
  function centerView() {
    Object.assign(camera, stage.clientWidth < 600 ? {x:730,y:310,zoom:2.5} : {x:700,y:340,zoom:1.5});
    drawCamera();
  }
  function zoomBy(factor) { camera.zoom = clamp(camera.zoom*factor, 1, 4); drawCamera(); }
  function showRecord(id) {
    records.forEach(record => { record.hidden = record.dataset.relationRecord !== id; if (!record.hidden) record.open = true; });
    empty.hidden = !!id;
  }
  function highlight() {
    const relevantEdges = selectedNode ? edges.filter(e => [e.dataset.subject,e.dataset.object].includes(selectedNode)) : selectedRelation ? edges.filter(e => e.dataset.mapRelation === selectedRelation) : edges;
    const actors = new Set(relevantEdges.flatMap(e => [e.dataset.subject,e.dataset.object]));
    const focused = !!(selectedNode || selectedRelation);
    edges.forEach(edge => {
      edge.classList.toggle('is-muted', focused && !relevantEdges.includes(edge));
      edge.classList.toggle('is-related', focused && relevantEdges.includes(edge));
      edge.classList.toggle('is-selected', edge.dataset.mapRelation === selectedRelation);
    });
    nodes.forEach(node => {
      node.classList.toggle('is-muted', focused && !actors.has(node.dataset.mapNode));
      node.classList.toggle('is-related', focused && actors.has(node.dataset.mapNode));
      node.classList.toggle('is-selected', node.dataset.mapNode === selectedNode);
    });
    clear.hidden = !focused;
    related.replaceChildren();
    if (selectedNode) {
      const node = nodes.find(n => n.dataset.mapNode === selectedNode);
      selection.textContent = `${node.dataset.label} · ${node.dataset.role} · ${relevantEdges.length} 段直接关系`;
      relevantEdges.forEach(edge => {
        const button = document.createElement('button');
        button.type = 'button'; button.textContent = edge.dataset.label;
        button.addEventListener('click', () => selectRelation(edge.dataset.mapRelation, true));
        related.append(button);
      });
    } else if (selectedRelation) {
      const edge = edges.find(e => e.dataset.mapRelation === selectedRelation);
      selection.textContent = edge.getAttribute('aria-label').replace('，查看原始出处','');
    } else selection.textContent = '14 个人物与机构 · 14 段关系';
  }
  function selectNode(id, updateUrl = true, focusCamera = false) {
    const node = nodes.find(n => n.dataset.mapNode === id);
    if (!node) return;
    selectedNode = id; selectedRelation = null; locate.value = id;
    showRecord(null); highlight();
    if (focusCamera) {
      camera.zoom = Math.max(camera.zoom, stage.clientWidth < 600 ? 2.6 : 1.5);
      camera.x = Number(node.dataset.x); camera.y = Number(node.dataset.y); drawCamera();
    }
    if (updateUrl) history.replaceState(null,'','#actor-'+id);
  }
  function selectRelation(id, updateUrl = true) {
    if (!edges.some(e => e.dataset.mapRelation === id)) return;
    selectedNode = null; selectedRelation = id; locate.value = 'all';
    showRecord(id); highlight();
    if (updateUrl) history.replaceState(null,'','#relation-'+id);
  }
  function clearHighlight(updateUrl = true) {
    selectedNode = selectedRelation = null; locate.value = 'all';
    showRecord(null); highlight();
    if (updateUrl) history.replaceState(null,'','#network');
  }
  nodes.forEach(node => {
    node.addEventListener('click', event => {event.preventDefault(); if (Date.now() >= suppressClickUntil) selectNode(node.dataset.mapNode);});
    node.addEventListener('keydown', event => {if(event.key === ' '){event.preventDefault();selectNode(node.dataset.mapNode);}});
  });
  edges.forEach(edge => {
    edge.addEventListener('click', event => {event.preventDefault(); if (Date.now() >= suppressClickUntil) selectRelation(edge.dataset.mapRelation);});
    edge.addEventListener('keydown', event => {if(event.key === ' '){event.preventDefault();selectRelation(edge.dataset.mapRelation);}});
  });
  locate.addEventListener('change', () => locate.value === 'all' ? clearHighlight() : selectNode(locate.value,true,true));
  clear.addEventListener('click', () => clearHighlight());
  root.querySelectorAll('[data-map-zoom]').forEach(button => button.addEventListener('click', () => zoomBy(button.dataset.mapZoom === 'in' ? 1.3 : 1/1.3)));
  root.querySelector('#networkReset').addEventListener('click', () => {camera.x=width/2;camera.y=height/2;camera.zoom=1;drawCamera();clearHighlight();});
  const centerButton = root.querySelector('#networkCenter');
  if (centerButton) centerButton.addEventListener('click', () => {centerView();clearHighlight();});
  stage.addEventListener('keydown', event => {
    if (event.target.closest('button,select')) return;
    const step = 65/camera.zoom;
    if (event.key === '+' || event.key === '=') zoomBy(1.3);
    else if (event.key === '-') zoomBy(1/1.3);
    else if (event.key === '0') {camera.x=width/2;camera.y=height/2;camera.zoom=1;drawCamera();}
    else if (event.key === 'ArrowLeft') {camera.x-=step;drawCamera();}
    else if (event.key === 'ArrowRight') {camera.x+=step;drawCamera();}
    else if (event.key === 'ArrowUp') {camera.y-=step;drawCamera();}
    else if (event.key === 'ArrowDown') {camera.y+=step;drawCamera();}
    else return;
    event.preventDefault();
  });
  svg.addEventListener('wheel', event => {if(event.ctrlKey || document.fullscreenElement===frame || frame.classList.contains('is-fullscreen')){event.preventDefault();zoomBy(event.deltaY<0?1.1:1/1.1);}}, {passive:false});

  const pointers = new Map();
  let gesture = null;
  function beginGesture() {
    const points = [...pointers.values()];
    if (!points.length) {gesture=null;return;}
    const rect=svg.getBoundingClientRect();
    gesture={x:camera.x,y:camera.y,zoom:camera.zoom,px:points[0].x,py:points[0].y,scale:Math.max(viewWidth/rect.width,viewHeight/rect.height),moved:false};
    if(points.length>=2){gesture.distance=Math.max(1,Math.hypot(points[1].x-points[0].x,points[1].y-points[0].y));gesture.px=(points[0].x+points[1].x)/2;gesture.py=(points[0].y+points[1].y)/2;}
  }
  svg.addEventListener('pointerdown', event => {
    if(event.pointerType==='mouse' && event.button!==0)return;
    pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});beginGesture();
  });
  svg.addEventListener('pointermove', event => {
    if(!pointers.has(event.pointerId)||!gesture)return;
    pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});
    const points=[...pointers.values()];
    let px=points[0].x,py=points[0].y;
    if(points.length>=2){px=(points[0].x+points[1].x)/2;py=(points[0].y+points[1].y)/2;camera.zoom=clamp(gesture.zoom*Math.hypot(points[1].x-points[0].x,points[1].y-points[0].y)/gesture.distance,1,4);}
    const dx=px-gesture.px,dy=py-gesture.py;
    if(Math.hypot(dx,dy)>4 || points.length>=2){gesture.moved=true;suppressClickUntil=Date.now()+300;stage.classList.add('is-dragging');svg.setPointerCapture(event.pointerId);camera.x=gesture.x-dx*gesture.scale;camera.y=gesture.y-dy*gesture.scale;drawCamera();}
  });
  function endPointer(event) {
    if(gesture&&gesture.moved)suppressClickUntil=Date.now()+300;
    pointers.delete(event.pointerId);
    if(svg.hasPointerCapture(event.pointerId))svg.releasePointerCapture(event.pointerId);
    stage.classList.remove('is-dragging');beginGesture();
  }
  svg.addEventListener('pointerup',endPointer);svg.addEventListener('pointercancel',endPointer);svg.addEventListener('pointerleave',event=>{if(!svg.hasPointerCapture(event.pointerId))endPointer(event);});
  svg.addEventListener('click',event=>{if(Date.now()>=suppressClickUntil&&!event.target.closest('[data-map-node],[data-map-relation]'))clearHighlight();});

  function fullscreenState() {
    const active=document.fullscreenElement===frame||frame.classList.contains('is-fullscreen');
    fullscreen.setAttribute('aria-pressed',String(active));fullscreen.textContent=active?'退出全屏':'全屏';
    if(active&&evidence.parentElement!==frame)frame.append(evidence);
    else if(!active&&evidence.parentElement===frame)related.after(evidence);
  }
  fullscreen.addEventListener('click',async()=>{
    if(document.fullscreenElement===frame)await document.exitFullscreen();
    else if(frame.classList.contains('is-fullscreen'))frame.classList.remove('is-fullscreen');
    else {try{if(!frame.requestFullscreen)throw new Error('fallback');await frame.requestFullscreen();}catch(_){frame.classList.add('is-fullscreen');}}
    fullscreenState();
  });
  document.addEventListener('fullscreenchange',fullscreenState);
  document.addEventListener('keydown',event=>{if(event.key==='Escape'&&frame.classList.contains('is-fullscreen')){frame.classList.remove('is-fullscreen');fullscreenState();}});
  let printCamera=null, printRecords=null;
  addEventListener('beforeprint',()=>{
    printCamera={...camera}; printRecords=records.map(record=>record.open);
    records.forEach(record=>{record.open=true;});
    Object.assign(camera,{x:width/2,y:height/2,zoom:1});drawCamera();
  });
  addEventListener('afterprint',()=>{
    if(printCamera){Object.assign(camera,printCamera);printCamera=null;drawCamera();}
    if(printRecords){records.forEach((record,i)=>{record.open=printRecords[i];});printRecords=null;}
  });
  function openAnchor() {
    let hash;try{hash=decodeURIComponent(location.hash.slice(1));}catch(_){return;}
    if(hash.startsWith('relation-')){const id=hash.slice(9);selectRelation(id,false);const record=records.find(r=>r.dataset.relationRecord===id);if(record)requestAnimationFrame(()=>record.scrollIntoView({block:'start'}));}
    else if(hash.startsWith('actor-')){selectNode(hash.slice(6),false,true);requestAnimationFrame(()=>root.scrollIntoView({block:'start'}));}
  }
  records.forEach(record=>{record.hidden=true;});
  if(stage.clientWidth<600)centerView();else drawCamera();
  highlight();
  new ResizeObserver(()=>drawCamera()).observe(stage);
  addEventListener('hashchange',openAnchor);openAnchor();
})();
