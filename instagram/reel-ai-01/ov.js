const {chromium}=require('playwright');const T=[
['ov1','SABAH, KAPIDA','Veli kartını okuttu. <span>Yoklama işlendi.</span>'],
['ov2','SINIFTA','Öğretmen <span>anında</span> haberdar.'],
['ov3','AKŞAM, EVDE','Günün raporu ve fotoğraflar <span>telefonda.</span>']];
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/ov.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(800);
for(const [n,k,h] of T){await p.evaluate(([k,h])=>{document.getElementById('k').textContent=k;document.getElementById('h').innerHTML=h},[k,h]);
await p.screenshot({path:__dirname+'/'+n+'.png',omitBackground:true});}await b.close();})()
