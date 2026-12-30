// Run node export.cjs destination with sharp installed. 30 fps, straight alpha.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const sharp=require('sharp')
const {names,take}=require('./everyday.cjs')
const {draw}=require('./surprise.cjs')
const root=process.argv[2]
if(!root) throw Error('Supply a destination folder')
const size=512, count=96, fps=30
const duration=Array.from({length:count},(_,i)=>Math.round((i+1)*1000/fps)-Math.round(i*1000/fps))
fs.mkdirSync(root,{recursive:true})
function pixels(id,i){
  const svg=take(id,i/fps,1024,false)
  assert(!/NaN|undefined|Infinity/.test(svg))
  return sharp(Buffer.from(svg)).resize(size).ensureAlpha().raw().toBuffer()
}
async function exportTake(id){
  const frames=[]
  let largest=0
  for(let i=0;i<count;i++){
    const buf=await pixels(id,i)
    assert.equal(buf.length,size*size*4)
    if(id==='big-surprise')assert.equal(take(id,i/fps),draw(i/fps))
    if(i){
      let d=0
      for(let p=0;p<buf.length;p+=4)d+=Math.abs(buf[p]-frames.at(-1)[p])
      largest=Math.max(largest,d/(size*size))
    }
    frames.push(buf)
  }
  assert.deepEqual(frames[0],await pixels(id,count))
  assert(largest<(id==='big-surprise'?17:10))
  const file=root+'/'+id+'.webp'
  await sharp(Buffer.concat(frames),{raw:{width:size,height:size*count,channels:4,pageHeight:size}})
    .webp({loop:0,quality:94,alphaQuality:100,effort:2,delay:duration}).toFile(file)
  const result=await sharp(file,{animated:true}).metadata()
  assert.equal(result.pages,count)
  assert(result.hasAlpha)
  assert.equal(result.delay.reduce((a,b)=>a+b),3200)
  console.log(id,result.pages,largest.toFixed(2))
}
async function main(){
  for(const name of [...names,'big-surprise'])await exportTake(name)
  const row=(s)=>'<a href="'+s+'.webp" download><img src="'+s+'.webp" alt=""><span>'+s.replace('-',' ')+'</span></a>'
  fs.writeFileSync(root+'/Open.html',`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RUNE • Stevan</title>
<style>body{background:#191715;color:#fff3df;max-width:1030px;margin:auto;padding:4vw;font:16px system-ui}h1{font-size:1.65em}main{display:grid;grid-template-columns:repeat(3,1fr);gap:22px 14px}a{color:inherit;text-decoration:none;text-transform:capitalize;display:block}img{width:100%;display:block;background:#fbeddb;border-radius:8px;margin-bottom:7px}a:hover img{background:#fff9f1}aside{max-width:330px}p{color:#d4c3af;line-height:1.6}h2{font-size:1.2em;margin-top:2em}@media(max-width:700px){main{grid-template-columns:repeat(2,1fr)}}</style>
<h1>RUNE / Stevan</h1><p>Choose a reaction to save the transparent animation. Each loop runs for 3.2 seconds at 30 fps.</p><main>${names.map(row).join('')}</main><h2>Original take</h2><aside>${row('big-surprise')}</aside></html>`)
}
main().catch(err=>{console.error(err);process.exitCode=1})
