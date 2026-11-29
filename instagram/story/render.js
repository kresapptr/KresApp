const {chromium}=require('playwright');const path=require('path');
(async()=>{const dir=path.resolve(process.argv[2]||'.');const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
await p.goto('file://'+path.join(dir,'story.html'));await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(800);
const ids=await p.evaluate(()=>[...document.querySelectorAll('section.s')].map(s=>s.id));
for(const id of ids){await p.locator('[id="'+id+'"]').screenshot({path:path.join(dir,`kresapp-story-${id}.jpg`),type:'jpeg',quality:92});
 const o=await p.evaluate(i=>{const s=document.getElementById(i);const f=s.querySelector('.foot'),l=s.querySelector('.list');return l.getBoundingClientRect().bottom>f.getBoundingClientRect().top-20},id);console.log(id,'overflow',o)}
await b.close()})()
