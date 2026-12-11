const {chromium}=require('playwright');const {spawn}=require('child_process');
(async()=>{const outp=process.argv[2],only=process.argv[3];const fps=30;
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+process.cwd()+'/video.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(1200);
const dur=await p.evaluate(()=>DUR);
if(only){for(const s of only.split(',')){await p.evaluate(ms=>seek(ms),s*1000);await p.screenshot({path:`f-${s}.jpg`,type:'jpeg',quality:85});}await b.close();return;}
const ff=spawn('ffmpeg',['-y','-f','image2pipe','-framerate',''+fps,'-c:v','png','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','18','-preset','slow','-movflags','+faststart',outp],{stdio:['pipe','inherit','inherit']});
for(let i=0;i<dur*fps;i++){await p.evaluate(ms=>seek(ms),i*1000/fps);const buf=await p.screenshot({type:'png'});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();})()
