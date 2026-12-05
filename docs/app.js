import {charts,specials,filterKana,normalize,fromRomaji,breakdown,toRomaji,guessName} from './kana.js?v=6607592c7083';
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
let names=[],meta={},mode='known',language='all',chart='basic',limit=7,selected=null,selectedName='',variantIndex=0,builder='',history=[],toastTimer;
const labels={en:'English',es:'Spanish',pt_BR:'Brazilian Portuguese'};
const featured=['Emma','John','Maria','José','João','Sofia','Christopher'];
let output={name:'Emma',kana:'エマ',kind:'known'},guessOutput={name:'',kana:'',kind:'guess'};
const mobileLayout=matchMedia('(max-width:900px)'),resultCard=$('.name-card');
function placeResultCard(){const parent=mobileLayout.matches?$('.workspace'):$('.preview-area');if(resultCard.parentElement!==parent)parent.prepend(resultCard)}
mobileLayout.addEventListener('change',placeResultCard);
placeResultCard();
const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e};
function toast(text){$('#toast').textContent=text;$('#toast').classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').classList.remove('show'),3000)}
function variants(row){return [...new Map(row.variants.map(v=>[v.kana,v])).values()]}
function otherSpellings(row,name){return [row.name,...(row.aliases||[])].filter(spelling=>normalize(spelling)!==normalize(name)).join(' · ')}
function enteredSpelling(row,raw){return [row.name,...(row.aliases||[])].some(name=>normalize(name)===normalize(raw))?raw:row.name}
function choose(row,index=0,interactive=false,name=row.name){if(mode==='known'){selected=row;selectedName=name;variantIndex=index}const v=variants(row)[index];setOutput({name,kana:v.kana,kind:'known',row,variant:v});renderResults();if(interactive&&matchMedia('(max-width:900px)').matches)resultCard.scrollIntoView({behavior:'smooth',block:'start'})}
function setOutput(value){output=value;if(mode==='guess')guessOutput=value;$('#undo').disabled=history.length===0;$('#selected-name').textContent=value.name||(value.kind==='build'?'Your creation':'Your name');$('#selected-kana').textContent=value.kana||'…';$('#selected-romaji').textContent=value.kana?toRomaji(value.kana):value.kind==='build'?'Add a sound to begin':'Enter a name to begin';
 $('#sound-breakdown').replaceChildren(...breakdown(value.kana).map(t=>{const d=el('span','sound-token');d.append(el('b','',t.kana),el('small','',t.romaji));return d}));
 $('#variants-area').replaceChildren();$('#source-area').replaceChildren();$('#source-area').hidden=value.kind==='build'||!value.kana;
 if(value.kind==='known'&&value.row){if(value.row.aliases?.length)$('#variants-area').append(el('div','','Also spelled: '+otherSpellings(value.row,value.name)));const vs=variants(value.row);if(vs.length>1){$('#variants-area').append(el('span','','Published alternatives: '));vs.forEach((v,i)=>{const b=el('button','variant-button'+(v.kana===value.kana?' active':''),v.kana);b.lang='ja';b.setAttribute('aria-pressed',String(v.kana===value.kana));b.onclick=()=>choose(value.row,i,false,value.name);$('#variants-area').append(b)});$('#variants-area').append(el('div','','Alternatives may reflect other languages or pronunciations.'))}
 const a=el('a','',value.variant.source==='jmnedict'?`JMnedict · entry ${value.variant.id}`:value.variant.label||'Published source');a.href=value.variant.url||'https://www.edrdg.org/enamdict/enamdict_doc.html';a.target='_blank';a.rel='noopener';$('#source-area').append('Source: ',a);}
 else $('#source-area').textContent=value.kind==='guess'?'Generated from simple spelling rules; not a verified name spelling.':'';
 $('#copy').disabled=!value.kana;$('#print-label-button').disabled=!value.kana;$('#edit-builder').hidden=mode==='build'||!value.kana;
 fitPreview();
}
// Use the larger preview size whenever the name fits; shrink longer names to
// keep every character visible within the card's available width and height.
function fitPreview(){
 const kana=$('#selected-kana');
 kana.style.fontSize='';
 const style=getComputedStyle(kana),maximum=parseFloat(style.fontSize),heightLimit=Math.ceil(parseFloat(style.maxHeight));
 // Font ascenders/descenders can extend beyond the rounded line box. Compare
 // against the fixed available height, rather than the shrinking line itself.
 for(let size=maximum;size>14&&(kana.scrollWidth>kana.clientWidth||kana.scrollHeight>heightLimit);){
  size=Math.max(14,size-1);kana.style.fontSize=size+'px';
 }
}
let previewWidth=0;
new ResizeObserver(([entry])=>{if(entry.contentRect.width!==previewWidth){previewWidth=entry.contentRect.width;fitPreview()}}).observe($('.card-center'));
document.fonts.addEventListener('loadingdone',fitPreview);
const nameFonts={system:'','dela-gothic-one':'Dela Gothic One','rampart-one':'Rampart One','mochiy-pop-p-one':'Mochiy Pop P One','noto-sans-jp-900':'Noto Sans JP'};
async function loadNameFont(){
 const family=nameFonts[$('#name-font').value];
 if(family)await document.fonts.load(`${family==='Noto Sans JP'?900:400} 36px "${family}"`,output.kana||'サメ');
 await document.fonts.ready;
}
$('#name-font').onchange=async()=>{
 const choice=$('#name-font').value,family=nameFonts[choice];
 document.body.dataset.kanaFont=choice;
 document.documentElement.style.setProperty('--name-font',family?`"${family}", var(--jp)`:'var(--jp)');
 try{await loadNameFont();fitPreview();if($('#print-dialog').open)updateLabel()}catch{toast('The font could not load. Try the system font.')}
};
// Measure using the selected font so long names fit without truncation.
function fitLabel(label){
 const lines=[...label.children].filter(line=>!line.hidden);
 const sizes=[14,36,11],minimums=[8,10,7];
 [...label.children].forEach((line,i)=>line.style.fontSize=sizes[i]+'pt');
 for(let step=0;step<64;step++){
  const style=getComputedStyle(label),available=label.clientHeight-parseFloat(style.paddingTop)-parseFloat(style.paddingBottom);
  const height=lines.reduce((sum,line)=>sum+line.getBoundingClientRect().height,0)+Math.max(0,lines.length-1)*parseFloat(style.rowGap);
  if(height<=available&&lines.every(line=>line.scrollWidth<=line.clientWidth))break;
  [...label.children].forEach((line,i)=>{sizes[i]=Math.max(minimums[i],sizes[i]-.5);line.style.fontSize=sizes[i]+'pt'});
 }
}
function updateLabel(){
 const name=output.kind==='build'?'':output.name;
 for(const label of $$('.thermal-label')){
  const [nameLine,kanaLine,romajiLine]=label.children;
  nameLine.textContent=name;nameLine.hidden=!name||!$('#label-show-name').checked;
  kanaLine.textContent=output.kana;
  romajiLine.textContent=toRomaji(output.kana);romajiLine.hidden=!$('#label-show-romaji').checked;
  fitLabel(label);
 }
}
function labelPdf(){
 const label=$('#print-label'),scale=900/label.clientWidth;
 const canvas=document.createElement('canvas');canvas.width=900;canvas.height=Math.round(label.clientHeight*scale);
 const ctx=canvas.getContext('2d');ctx.scale(scale,scale);ctx.fillStyle='#fff';ctx.fillRect(0,0,label.clientWidth,label.clientHeight);
 ctx.fillStyle='#000';ctx.textAlign='center';ctx.textBaseline='middle';
 const visible=[...label.children].filter(line=>!line.hidden),available=label.clientWidth-2*parseFloat(getComputedStyle(label).paddingLeft);
 const gap=parseFloat(getComputedStyle(label).rowGap);
 const parts=visible.map(line=>{const style=getComputedStyle(line);return{text:line.textContent,size:parseFloat(style.fontSize),weight:style.fontWeight,family:style.fontFamily}});
 function rows(part){
  ctx.font=`${part.weight} ${part.size}px ${part.family}`;
  const result=[];let row='';
  for(const char of part.text){if(row&&ctx.measureText(row+char).width>available){result.push(row);row=char}else row+=char}
  if(row)result.push(row);
  return result;
 }
 let lines=[],height=0;
 for(let attempt=0;attempt<100;attempt++){
  lines=parts.map(rows);height=lines.reduce((sum,row,i)=>sum+row.length*parts[i].size*1.2,0)+Math.max(0,parts.length-1)*gap;
  if(height<=label.clientHeight-2*parseFloat(getComputedStyle(label).paddingTop))break;
  parts.forEach(part=>part.size*=.96);
 }
 let y=(label.clientHeight-height)/2;
 parts.forEach((part,i)=>{ctx.font=`${part.weight} ${part.size}px ${part.family}`;for(const row of lines[i]){ctx.fillText(row,label.clientWidth/2,y+part.size*.6);y+=part.size*1.2}if(i<parts.length-1)y+=gap});
 return new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?blob.arrayBuffer().then(bytes=>resolve(makePdf(new Uint8Array(bytes),canvas.width,canvas.height))):reject(new Error('Could not render label')),'image/jpeg',.96));
}
function makePdf(image,width,height){
 const encoder=new TextEncoder(),chunks=[];let length=0;const offsets=[0];
 function add(data){const bytes=typeof data==='string'?encoder.encode(data):data;chunks.push(bytes);length+=bytes.length}
 function object(number,body){offsets[number]=length;add(`${number} 0 obj\n${body}\nendobj\n`)}
 add('%PDF-1.4\n');
 object(1,'<< /Type /Catalog /Pages 2 0 R >>');
 object(2,'<< /Type /Pages /Kids [3 0 R] /Count 1 >>');
 object(3,'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 216 144] /Resources << /XObject << /Im0 4 0 R >> >> /Contents 5 0 R >>');
 offsets[4]=length;add(`4 0 obj\n<< /Type /XObject /Subtype /Image /Width ${width} /Height ${height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${image.length} >>\nstream\n`);add(image);add('\nendstream\nendobj\n');
 const command='q\n216 0 0 144 0 0 cm\n/Im0 Do\nQ\n';
 object(5,`<< /Length ${encoder.encode(command).length} >>\nstream\n${command}endstream`);
 const xref=length;add('xref\n0 6\n0000000000 65535 f \n');
 for(let i=1;i<=5;i++)add(`${String(offsets[i]).padStart(10,'0')} 00000 n \n`);
 add(`trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
 return new Blob(chunks,{type:'application/pdf'});
}
$('#print-label-button').onclick=()=>{
 $('#label-show-name').disabled=output.kind==='build'||!output.name;
 $('#print-dialog').showModal();updateLabel();
};
$('#label-show-name').onchange=updateLabel;$('#label-show-romaji').onchange=updateLabel;
$('#close-print').onclick=()=>$('#print-dialog').close();
$('#print-confirm').onclick=async()=>{
 const button=$('#print-confirm');button.disabled=true;
 try{
  await loadNameFont();updateLabel();
  const pdf=await labelPdf(),url=URL.createObjectURL(pdf),a=document.createElement('a');
  a.href=url;a.download=`Kana Name - ${(output.kind==='build'?'Katakana':output.name||'Label').replace(/[\\/:*?"<>|]/g,'').slice(0,60)}.pdf`;
  document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
  $('#print-dialog').close();
 }catch{toast('Could not create the PDF. Please try again.')}finally{button.disabled=false}
};
new ResizeObserver(()=>{if($('#print-dialog').open)updateLabel()}).observe($('#label-preview-shell'));
function renderResults(){if(!names.length)return;const raw=$('#name-search').value.trim(),q=normalize(raw);let pool=names.filter(n=>(language==='all'||n.languages.includes(language))&&(!q||normalize(n.name).includes(q)||(n.aliases||[]).some(alias=>normalize(alias).includes(q))||n.variants.some(v=>v.kana.includes(q))));
 if(q)pool.sort((a,b)=>(normalize(a.name)===q?-2:normalize(a.name).startsWith(q)?-1:0)-(normalize(b.name)===q?-2:normalize(b.name).startsWith(q)?-1:0)||a.name.localeCompare(b.name));
 else if(language==='all'){const f=featured.map(n=>names.find(r=>normalize(r.name)===normalize(n))).filter(Boolean);pool=[...f,...pool.filter(n=>!f.includes(n))]}
 $('#results-label').textContent=q?`${pool.length.toLocaleString()} MATCH${pool.length===1?'':'ES'}`:language==='all'?'A FEW FAMILIAR NAMES':`${pool.length.toLocaleString()} NAMES IN THIS SUBSET`;
 const container=$('#results');container.replaceChildren();pool.slice(0,limit).forEach(row=>{const active=output.kind==='known'&&output.row===row,name=enteredSpelling(row,raw);const b=el('button','result'+(active?' selected':''));b.setAttribute('aria-pressed',String(active));const left=el('div');left.append(el('div','result-name',name),el('div','result-language',row.languages.length?row.languages.map(l=>labels[l]).join(' · '):'Expanded dictionary'));if(row.aliases?.length)left.append(el('div','result-language','Also spelled: '+otherSpellings(row,name)));const right=el('div','result-right');const kana=el('span','result-kana',active?output.kana:variants(row)[0].kana);kana.lang='ja';right.append(kana,el('span','selection-mark',active?'✓':''));b.append(left,right);b.onclick=()=>choose(row,0,true,name);container.append(b)});
 if(!pool.length)container.append(el('div','empty-state','No documented match in this subset. Try All names, make a best guess, or build the sounds yourself.'));
 $('#load-more').hidden=pool.length<=limit;
}
function switchMode(next){mode=next;document.body.dataset.mode=next;placeResultCard();$('#edit-builder').hidden=next==='build'||!output.kana;for(const m of ['known','guess','build'])$('#'+m+'-panel').hidden=m!==next;$$('.mode').forEach(b=>{b.classList.toggle('active',b.dataset.mode===next);b.setAttribute('aria-pressed',String(b.dataset.mode===next))});if(next==='build')setOutput({name:'Your creation',kana:builder,kind:'build'});if(next==='known'){if(selected)choose(selected,variantIndex,false,selectedName);else setOutput({name:'',kana:'',kind:'known'})}if(next==='guess')setOutput(guessOutput)}
function changeBuilder(value){history.push(builder);builder=value;setOutput({name:'Your creation',kana:builder,kind:'build'})}
function renderChart(){
 const query=$('#romaji-input').value.trim();
 $('.builder-tabs').hidden=!!query;
 const matches=query?filterKana(query):[];
 const rows=query?matches.filter(row=>!specials.includes(row)):charts[chart];
 const marks=query?matches.filter(row=>specials.includes(row)):specials;
 const c=$('#kana-chart');
 c.style.gridTemplateColumns=!query&&chart==='combinations'?'repeat(3,1fr)':'repeat(5,1fr)';
 c.replaceChildren(...rows.map(row=>row?keyButton(row):el('span','kana-key empty')));
 $('#special-chart').replaceChildren(...marks.map(keyButton));
 $('#special-chart').hidden=marks.length===0;$('#special-heading').hidden=marks.length===0;
 $('#kana-no-matches').hidden=!query||matches.length>0;
 $('#kana-filter-status').textContent=query?`${matches.length} matching sound${matches.length===1?'':'s'} · all groups`:'';
 $('#clear-kana-filter').hidden=!query;$('.kana-filter-summary').hidden=!query;
 $$('.chart-tab').forEach(b=>{const active=!query&&b.dataset.chart===chart;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active))});
}
function resetKanaFilter(){
 $('#romaji-input').value='';renderChart();$('#romaji-input').focus();
}
const specialKeyLabels={'ァ':'small a','ィ':'small i','ゥ':'small u','ェ':'small e','ォ':'small o','ャ':'small ya','ュ':'small yu','ョ':'small yo','ッ':'consonant pause','ー':'long vowel','・':'separator'};
function keyButton(row){const b=el('button','kana-key'),label=specialKeyLabels[row[1]]||row[0];b.setAttribute('aria-label',`${label}: ${row[1]}`);if(specialKeyLabels[row[1]])b.title=`Type “${row[1]==='・'?'.':row[0]}” and press Add or Enter`;const k=el('b','',row[1]);k.lang='ja';b.append(k,el('small','',label));b.onclick=()=>{if(builder.length>=60){toast('Keep your name under 60 characters.');return}changeBuilder(builder+row[1]);resetKanaFilter();$('#romaji-feedback').textContent='Added. Type to find the next sound, or choose a key below.'};return b}
function generate(){const raw=$('#guess-name').value.trim(),lang=$('#guess-language').value;if(!raw){toast('Enter your first name to begin.');$('#guess-name').focus();return}
 const match=names.find(n=>normalize(n.name)===normalize(raw))||names.find(n=>(n.aliases||[]).some(alias=>normalize(alias)===normalize(raw)));if(match){const vs=variants(match);const jose=normalize(raw)==='jose'?vs.find(v=>v.kana===(lang==='es'?'ホセ':'ジョゼ')):null;const latin=lang!=='en'&&normalize(raw)==='gabriel'?vs.find(v=>v.kana==='ガブリエル'):null;const v=jose||latin||vs[0];setOutput({name:raw,kana:v.kana,kind:'known',row:match,variant:v});toast('Found a published spelling in the name library.');return}
 const r=guessName(raw,lang);if(r.error){toast(r.error);return}setOutput({name:raw,kana:r.kana,kind:'guess'});
}
$$('.mode').forEach(b=>b.onclick=()=>switchMode(b.dataset.mode));$$('.filter').forEach(b=>b.onclick=()=>{language=b.dataset.language;limit=7;$$('.filter').forEach(x=>{x.classList.toggle('active',x===b);x.setAttribute('aria-pressed',String(x===b))});renderResults()});
$('#name-search').oninput=()=>{limit=7;renderResults()};$('#load-more').onclick=()=>{limit+=40;renderResults()};$('#try-guess').onclick=()=>{if($('#name-search').value)$('#guess-name').value=$('#name-search').value;switchMode('guess');$('#guess-name').focus()};$('#try-build').onclick=()=>switchMode('build');const generateAndReveal=()=>{const before=output;generate();if(output!==before&&matchMedia('(max-width:900px)').matches)resultCard.scrollIntoView({behavior:'smooth',block:'start'})};$('#generate').onclick=generateAndReveal;$('#clear-guess').onclick=()=>{$('#guess-name').value='';setOutput({name:'',kana:'',kind:'guess'});$('#guess-name').focus()};$('#guess-name').onkeydown=e=>{if(e.key==='Enter')generateAndReveal()};
$('#edit-builder').onclick=()=>{builder=output.kana;history=[];switchMode('build');if(matchMedia('(max-width:900px)').matches)resultCard.scrollIntoView({behavior:'smooth',block:'start'})};
$$('.chart-tab').forEach(b=>b.onclick=()=>{chart=b.dataset.chart;$('#romaji-input').value='';renderChart()});
$('#romaji-input').oninput=()=>{renderChart();$('#romaji-feedback').textContent='Type to filter all sounds. Choose a key, or press Add / Enter to add your romaji.'};
$('#clear-kana-filter').onclick=resetKanaFilter;renderChart();
$('#add-romaji').onclick=()=>{const value=$('#romaji-input').value;if(!value.trim())return;const r=fromRomaji(value);if(r.error){$('#romaji-feedback').textContent=r.error;return}if((builder+r.kana).length>60){toast('Keep your name under 60 characters.');return}changeBuilder(builder+r.kana);resetKanaFilter();$('#romaji-feedback').textContent='Added. Type to find the next sound, or choose a key below.'};$('#romaji-input').onkeydown=e=>{if(e.key==='Enter')$('#add-romaji').click()};$('#clear-builder').onclick=()=>changeBuilder('');$('#undo').onclick=()=>{if(history.length){builder=history.pop();setOutput({name:'Your creation',kana:builder,kind:'build'})}};
$('#copy').onclick=async()=>{try{await navigator.clipboard.writeText(output.kana);toast('Katakana copied.')}catch{const t=el('textarea');t.value=output.kana;t.style.position='fixed';t.style.opacity='0';document.body.append(t);t.select();const ok=document.execCommand('copy');t.remove();toast(ok?'Katakana copied.':'Copy unavailable. Select the katakana text to copy it.')}};
function showAbout(){$('#about-dialog').showModal()}$('#about-button').onclick=showAbout;$('#sources-footer').onclick=showAbout;$('#close-about').onclick=()=>$('#about-dialog').close();$('#about-dialog').onclick=e=>{if(e.target===$('#about-dialog')){const r=e.target.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)e.target.close()}};
document.addEventListener('keydown',e=>{if(e.key==='/'&&!/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)&&!$('#about-dialog').open){e.preventDefault();switchMode('known');$('#name-search').focus()}});
try{const responses=await Promise.all([fetch('names.json'),fetch('meta.json')]);if(responses.some(r=>!r.ok))throw Error('Fetch failed');[names,meta]=await Promise.all(responses.map(r=>r.json()));$('#library-count').textContent=`${names.length.toLocaleString()} documented names`;$('#about-count').textContent=`${names.length.toLocaleString()} name records, including ${meta.languageCounts.en.toLocaleString()} in the English subset, ${meta.languageCounts.es.toLocaleString()} Spanish, and ${meta.languageCounts.pt_BR.toLocaleString()} Brazilian Portuguese. Subsets overlap. Dictionary snapshot: ${meta.dictionaryDate.replace(/\s*-->.*/,'')}.`;selected=names.find(n=>n.name==='Emma')||names[0];if(mode==='known')choose(selected);else renderResults();}catch(error){$('#library-count').textContent='Library unavailable';$('#results').append(el('div','empty-state','The name library could not load. Refresh to retry. Best guess and the syllabary builder are still available.'));if(mode==='known')setOutput({name:'Your name',kana:'',kind:'known'})}
