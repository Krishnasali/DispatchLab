const $ = id=>document.getElementById(id);
const canvas = $('map'), ctx = canvas.getContext('2d');
const palette = ['#007859','#5355cb','#ce5729','#167fb1','#ac4178','#927013','#65428f','#385e71'];
let points = [], selected = 0, result, seed = 43, version = 0, before = false, dragging = false;
const km = value=>value.toFixed(2)+' km';
const depot = {x:10,y:6};
const position = p=>[p.x*80,p.y*80];
const color = i=>palette[i%palette.length];

function scenario(n) {
  let state = seed++;
  function random() {
    state = (Math.imul(state,1664525)+1013904223)>>>0;
    return state/4294967296;
  }
  points = [];
  while (points.length < n) {
    const x = 0.9+18.2*random(), y = 0.8+10.4*random();
    if ([depot,...points].some(p=>Math.hypot(x-p.x,y-p.y)<1.05)) continue;
    points.push({x,y,demand:1+Math.floor(7*random())});
  }
  selected = 0;
  select();
  solve();
}

function select() {
  const p = points[selected];
  $('size').textContent = points.length+' stops';
  $('stop').textContent = 'No. '+(selected+1);
  $('load').value = p.demand;
  $('units').value = p.demand+' units';
  $('remove').disabled = points.length===1;
  $('coords').textContent = p.x.toFixed(1)+' E · '+p.y.toFixed(1)+' S';
}

function draw() {
  ctx.fillStyle = '#edf1ec';
  ctx.fillRect(0,0,1600,960);
  for (let i=0;i<20;i++) {
    for (let j=0;j<12;j++) {
      const park = ((i*13+j*17)%29)<2;
      ctx.fillStyle = park?'#cce4ce':'#e2e8e2';
      ctx.beginPath();
      ctx.roundRect(80*i+4,80*j+4,72,72,7);
      ctx.fill();
    }
  }
  ctx.lineWidth = 8;
  ctx.lineJoin = 'round';
  const colors = [];
  const routes = result ? (before ? result.original : result.routes.map(r=>r.stops)) : [];
  routes.forEach((stops,i)=>{
    ctx.strokeStyle = color(i);
    ctx.beginPath();
    ctx.moveTo(...position(depot));
    for (const s of stops) {
      ctx.lineTo(...position(points[s-1]));
      colors[s-1] = color(i);
    }
    ctx.lineTo(...position(depot));
    ctx.stroke();
  });
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = 'bold 25px Arial';
  points.forEach((p,i)=>{
    const [x,y] = position(p);
    ctx.beginPath();
    ctx.arc(x,y,25,0,2*Math.PI);
    ctx.fillStyle = colors[i] || '#597067';
    ctx.fill();
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = 5;
    ctx.stroke();
    if (i === selected) {
      ctx.beginPath();
      ctx.arc(x,y,34,0,2*Math.PI);
      ctx.strokeStyle = '#132c26';
      ctx.lineWidth = 3;
      ctx.stroke();
    }
    ctx.fillStyle = '#fff';
    ctx.fillText(i+1,x,y+1);
  });
  ctx.fillStyle = '#122e25';
  ctx.beginPath();
  ctx.roundRect(767,447,66,66,12);
  ctx.fill();
  ctx.fillStyle = '#fff';
  ctx.fillText('D',800,482);
  $('distance').textContent = result ? km(before?result.baseline:result.distance) : '';
}

async function solve() {
  const current = ++version;
  result = null;
  $('export').disabled = true;
  $('solver').textContent = 'Solving';
  const capacity = +$('cap').value;
  $('capout').value = capacity+' units';
  const payload = {points,capacity,method:$('model').value};
  try {
    const response = await fetch('/api/run',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload)});
    const data = await response.json();
    if (current !== version) return;
    if (!response.ok) throw Error(data.error);
    result = data;
    $('error').textContent = '';
    $('solver').textContent = data.optimal?'Exact minimum':'Heuristic';
    const total = points.reduce((n,p)=>n+p.demand,0);
    [(data.saved*100).toFixed(1)+'%',data.distance.toFixed(2),data.routes.length,total]
      .forEach((v,i)=>$('m'+i).textContent=v);
    $('base').textContent = km(data.baseline);
    $('best').textContent = km(data.distance);
    $('routes').innerHTML = data.routes.map((r,i)=>
      `<tr><td style="color:${color(i)}">● ${i+1}</td><td>D → ${r.stops.join(' → ')} → D</td><td>${r.load} / ${capacity}</td><td>${km(r.km)}</td></tr>`).join('');
    $('export').disabled = false;
  } catch (e) {
    if (current !== version) return;
    $('solver').textContent = 'Unavailable';
    $('error').textContent = e.message;
  }
  draw();
}
function coordinates(e) {
  const rect = canvas.getBoundingClientRect();
  return {x:Math.min(19.5,Math.max(.5,(e.clientX-rect.left)*20/rect.width)),
          y:Math.min(11.5,Math.max(.5,(e.clientY-rect.top)*12/rect.height))};
}
function valid({x,y}, skip) {
  return Math.hypot(x-10,y-6)>.92 && points.every((p,i)=>i===skip || Math.hypot(p.x-x,p.y-y)>.8);
}
canvas.onpointerdown = e=>{
  const pos = coordinates(e);
  const idx = points.findIndex(p=>Math.hypot(p.x-pos.x,p.y-pos.y)<.48);
  if (idx<0) {
    if (points.length>=50 || !valid(pos,-1)) return;
    points.push({...pos,demand:3});
    selected = points.length-1;
    result = null;
  } else selected = idx;
  ++version;
  $('export').disabled = true;
  canvas.setPointerCapture(e.pointerId);
  dragging = true;
  select();
  draw();
};
canvas.onpointermove = e=>{
  if (!dragging) return;
  const pos = coordinates(e);
  if (valid(pos,selected)) Object.assign(points[selected],pos);
  select();
  draw();
};
canvas.onpointerup = canvas.onpointercancel = ()=>{
  if (dragging) solve();
  dragging = false;
};
$('remove').onclick = ()=>{
  points.splice(selected,1);
  selected = 0;
  select();
  solve();
};
$('load').oninput = ()=>{
  points[selected].demand = +$('load').value;
  select();
  solve();
};
$('model').onchange = $('cap').oninput = solve;
$('small').onclick = ()=>scenario(8);
$('large').onclick = ()=>scenario(30);
$('demo').onclick = ()=>scenario(points.length);
function toggle(value) {
  before = value;
  $('before').classList.toggle('primary',before);
  $('after').classList.toggle('primary',!before);
  draw();
}
$('before').onclick = ()=>toggle(true);
$('after').onclick = ()=>toggle(false);
$('export').onclick = ()=>{
  const rows = result.routes.flatMap((r,i)=>r.stops.map((s,j)=>{
    const p = points[s-1];
    return [i+1,j+1,s,p.x,p.y,p.demand,r.load,r.km].join(',');
  }));
  const a = document.createElement('a');
  const header = 'trip,sequence,stop,x_km,y_km,demand,trip_load,trip_km\n';
  a.download = 'optimized-routes.csv';
  a.href = URL.createObjectURL(new Blob([header+rows.join('\n')],{type:'text/csv'}));
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
scenario(18);
