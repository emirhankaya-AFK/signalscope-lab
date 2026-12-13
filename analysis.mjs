export function parseCSV(text) {
  const lines=text.trim().split(/\r?\n/).filter(l=>l.trim());
  const sep=lines[0]?.includes(';')?';':',';
  let start=0;
  if (/^\s*time\s*[,;]\s*value\s*$/i.test(lines[0]??'')) start=1;
  if(lines.length-start>65536) throw Error('Maximum 65,536 samples.');
  return lines.slice(start).map((line,i)=>{
    const a=line.split(sep).map(s=>s.trim());
    if(a.length!==2||a.some(s=>s===''||!Number.isFinite(Number(s)))) throw Error('Invalid row '+(i+start+1)+': expected two numbers.');
    return a.map(Number);
  });
}
export function analyze(rows) {
  const n=rows.length;
  if(n<8||n>65536) throw Error('Use 8–65,536 samples.');
  if(rows.some(r=>r.length!==2||r.some(v=>!Number.isFinite(v)))) throw Error('Samples must be finite time/value pairs.');
  const dt=(rows[n-1][0]-rows[0][0])/(n-1);
  if(!(dt>0&&Number.isFinite(dt))) throw Error('Timestamps must increase.');
  for(let i=1;i<n;i++) if(Math.abs((rows[i][0]-rows[i-1][0])/dt-1)>.01) throw Error('Sampling must be uniform within 1%.');
  const vals=rows.map(r=>r[1]);
  let min=Infinity,max=-Infinity;
  for(const v of vals){min=Math.min(min,v);max=Math.max(max,v);}
  const scale=Math.max(Math.abs(min),Math.abs(max));
  // Leave headroom for intermediate FFT sums and differences.
  if(scale>Number.MAX_VALUE/(4*n)||!Number.isFinite(max-min)) throw Error('Signal magnitude is too large.');
  let sum=0, correction=0, squares=0;
  if(scale!==0) for(const v of vals){
    const normalized=v/scale;
    const term=normalized-correction;
    const next=sum+term;
    correction=(next-sum)-term;
    sum=next;
    squares+=normalized*normalized;
  }
  const mean=min===max?min:(sum/n)*scale;
  const rms=scale*Math.sqrt(squares/n);
  let size=1; while(size<n) size*=2;
  const re=new Float64Array(size), im=new Float64Array(size);
  let wsum=0,centeredPeak=0;
  for(let i=0;i<n;i++){const w=.5-.5*Math.cos(2*Math.PI*i/(n-1));const centered=vals[i]-mean;centeredPeak=Math.max(centeredPeak,Math.abs(centered));re[i]=centered*w;wsum+=w;}
  for(let i=1,j=0;i<size;i++){let bit=size>>1;for(;j&bit;bit>>=1)j^=bit;j^=bit;if(i<j)[re[i],re[j]]=[re[j],re[i]];}
  for(let len=2;len<=size;len*=2){const half=len/2;for(let j=0;j<half;j++){const angle=-2*Math.PI*j/len,c=Math.cos(angle),s=Math.sin(angle);for(let i=j;i<size;i+=len){const k=i+half,tr=c*re[k]-s*im[k],ti=s*re[k]+c*im[k];re[k]=re[i]-tr;im[k]=im[i]-ti;re[i]+=tr;im[i]+=ti;}}}
  const sampleRate=1/dt;
  if(!Number.isFinite(sampleRate)) throw Error('Invalid sample rate.');
  const spectrum=Array.from({length:size/2+1},(_,i)=>[i*(sampleRate/size),Math.hypot(re[i],im[i])*(i===0||i===size/2?1:2)/wsum]);
  if(spectrum.some(p=>p.some(v=>!Number.isFinite(v)))) throw Error('Spectrum overflow.');
  // Rank by raw DFT magnitude: one-sided display scaling would otherwise
  // over-rank the adjacent Hann leakage bin for a Nyquist-frequency tone.
  let peakIndex=1,peakMagnitude=0;
  for(let i=1;i<=size/2;i++){const magnitude=Math.hypot(re[i],im[i]);if(magnitude>peakMagnitude){peakMagnitude=magnitude;peakIndex=i;}}
  const peak=spectrum[peakIndex];
  return {n,sampleRate,mean,rms,min,max,peakToPeak:max-min,dominantFrequency:centeredPeak>0&&peak[1]>centeredPeak*1e-12?peak[0]:null,binWidth:sampleRate/size,spectrum};
}
export function demo(n=1024, rate=1024){return Array.from({length:n},(_,i)=>[i/rate,2*Math.sin(2*Math.PI*50*i/rate)+.4*Math.sin(2*Math.PI*150*i/rate)]);}
