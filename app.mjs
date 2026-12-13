import {parseCSV,analyze,demo} from './analysis.mjs';
const $=id=>document.getElementById(id);let current=null,rows=null,loadId=0;
const fmt=v=>v===null?'—':Number(v.toPrecision(5)).toString();
// Reduce dense traces to per-pixel extrema without dropping short spikes.
function displayPoints(points,width){
  const buckets=Math.max(1,Math.floor(width));
  if(points.length<=buckets*2)return points;
  const output=[points[0]], span=points.at(-1)[0]-points[0][0];
  if(!(span>0))return points;
  let previous=-1,lo=0,hi=0;
  function flush(){if(previous<0)return;output.push(points[Math.min(lo,hi)]);if(lo!==hi)output.push(points[Math.max(lo,hi)]);}
  for(let i=0;i<points.length;i++){
    const bucket=Math.min(buckets-1,Math.floor((points[i][0]-points[0][0])/span*buckets));
    if(bucket!==previous){flush();previous=bucket;lo=hi=i;}
    else{if(points[i][1]<points[lo][1])lo=i;if(points[i][1]>points[hi][1])hi=i;}
  }
  flush();output.push(points.at(-1));return output;
}
function plot(canvas,points,unit){const dpr=Math.min(devicePixelRatio||1,3),w=canvas.clientWidth,h=canvas.clientHeight;if(w<100||h<60)return;canvas.width=w*dpr;canvas.height=h*dpr;const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);const left=65,right=15,top=20,bottom=32,pw=w-left-right,ph=h-top-bottom;let ymin=Infinity,ymax=-Infinity;for(const p of points){ymin=Math.min(ymin,p[1]);ymax=Math.max(ymax,p[1]);}if(ymin===ymax){const pad=Math.max(Math.abs(ymin)*.05,Number.MIN_VALUE);ymin-=pad;ymax+=pad;if(ymin===ymax){ymin=-1;ymax=1;}}const xmin=points[0][0],xmax=points.at(-1)[0];const ticks=w<400?2:4;ctx.font='11px system-ui';ctx.strokeStyle='#34435c';ctx.fillStyle='#aab9ce';for(let i=0;i<=4;i++){const y=top+ph*i/4;ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(w-right,y);ctx.stroke();ctx.fillText(fmt(ymax-(ymax-ymin)*i/4),3,y+4);}for(let i=0;i<=ticks;i++){const x=left+pw*i/ticks;const label=fmt(xmin+(xmax-xmin)*i/ticks);ctx.fillText(label,Math.max(left-10,Math.min(x-ctx.measureText(label).width/2,w-ctx.measureText(label).width-4)),h-12);}ctx.fillText(unit,w-24,12);ctx.strokeStyle='#64e2cf';ctx.lineWidth=1.4;ctx.beginPath();displayPoints(points,pw).forEach(([x,y],i)=>{const px=left+(x-xmin)/(xmax-xmin)*pw,py=top+(ymax-y)/(ymax-ymin)*ph;i?ctx.lineTo(px,py):ctx.moveTo(px,py);});ctx.stroke();}
function render(){if(!current)return;const m=current;const items=[['Samples',m.n],['Sample rate',fmt(m.sampleRate)+' Hz'],['RMS',fmt(m.rms)],['Mean',fmt(m.mean)],['Peak-to-peak',fmt(m.peakToPeak)],['Dominant frequency',m.dominantFrequency===null?'—':fmt(m.dominantFrequency)+' Hz'],['Min',fmt(m.min)],['Max',fmt(m.max)]];$('metrics').replaceChildren(...items.map(([k,v])=>{const d=document.createElement('div');d.className='metric';const s=document.createElement('span'),b=document.createElement('strong');s.textContent=k;b.textContent=v;d.append(s,b);return d;}));plot($('wave'),rows,'s');plot($('fft'),m.spectrum,'Hz');$('waveinfo').textContent=m.n+' samples · '+fmt(rows.at(-1)[0]-rows[0][0])+' s span';$('fftinfo').textContent='Linear amplitude (input units). FFT bin spacing: '+fmt(m.binWidth)+' Hz. Nyquist: '+fmt(m.sampleRate/2)+' Hz.';}
function clear(){current=null;rows=null;$('export').disabled=true;$('metrics').replaceChildren();for(const id of ['wave','fft']){const c=$(id);c.getContext('2d').clearRect(0,0,c.width,c.height);}$('waveinfo').textContent='';$('fftinfo').textContent='';}
function load(data){try{const result=analyze(data);rows=data;current=result;render();$('status').textContent='Signal analyzed successfully.';$('export').disabled=false;}catch(e){clear();$('status').textContent=e.message;}}
$('demo').onclick=()=>{loadId++;$('file').value='';load(demo());};$('file').onchange=async e=>{const id=++loadId;const f=e.target.files[0];if(!f)return;clear();$('status').textContent='Reading CSV…';try{if(f.size>5_000_000)throw Error('CSV exceeds 5 MB.');const data=parseCSV(await f.text());if(id===loadId)load(data);}catch(err){if(id===loadId){clear();$('status').textContent=err.message;}}};$('export').onclick=()=>{if(!current)return;const {spectrum,...metrics}=current;const url=URL.createObjectURL(new Blob([JSON.stringify(metrics,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='signal-metrics.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};let resizeFrame=0;window.addEventListener('resize',()=>{cancelAnimationFrame(resizeFrame);resizeFrame=requestAnimationFrame(render);});load(demo());
