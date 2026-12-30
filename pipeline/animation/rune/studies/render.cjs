// Node + sharp. node render.cjs output_directory
// Export lossless frames and verify the end pose equals frame zero.
const {draw}=require('./surprise.cjs'), sharp=require('sharp')
const fs=require('node:fs'), assert=require('node:assert')
const dir=process.argv[2]
if(!dir)throw new Error('Supply a destination for the PNG frames')
fs.mkdirSync(dir,{recursive:true})
const fps=30, count=96
const render=t=>sharp(Buffer.from(draw(t,1024))).resize(512).removeAlpha().raw().toBuffer()
async function run(){
 let first,last,stats=[]
 for(let i=0;i<=count;i++){
   const frame=await render(i/fps)
   if(!first)first=frame
   if(last){
      let change=0
      for(let k=0;k<frame.length;k++)change+=Math.abs(frame[k]-last[k])
      stats.push([i,change/frame.length])
   }
   if(i===count){assert.deepEqual(frame,first);break}
   await sharp(frame,{raw:{width:512,height:512,channels:3}}).png().toFile(dir+'/'+String(i).padStart(3,'0')+'.png')
   last=frame
 }
 console.log('Loop closes exactly. Five largest frame changes',stats.sort((a,b)=>b[1]-a[1]).slice(0,5))
}
run().catch(err=>{console.error(err);process.exitCode=1})
