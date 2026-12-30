// Transparent upper cel, registered to the existing RUNE body in source pixels.
const {defs,portrait}=require('./surprise.cjs')
const {acting}=require('./everyday.cjs')
const sharp=require('sharp')
const fs=require('node:fs')
const svg=(size,box,art)=>Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${size[0]}" height="${size[1]}" viewBox="${box}" stroke-linejoin="round" stroke-linecap="round"><defs>${defs}</defs>${art}</svg>`)
const {shape,lips}=require('./visemes.cjs')
function head({name,time,v,nod,gazeX,gazeY,smile}){
 const c=acting(name,time)
 c.head+=nod
 c.acting.dx+=gazeX
 c.acting.dy+=gazeY
 const model=shape(v)
 c.jaw=model[8]
 c.dialogue=()=>lips(v,smile,model)
 const dx=-7*c.head,dy=-2.6*c.head-1.3*c.breath
 const neck=`<path d="M${268+dx} 194Q${286+dx} 219 277 295L360 349L379 332L371 322L377 247Z" fill="url(#skin)" stroke="#201108" stroke-width="4"/>
 <path d="M${279+dx} 207L375 248L370 297Q335 286 305 256L342 327Q304 262 299 244Z" fill="#c98252"/>
 <path d="M301 224Q339 249 374 261L370 287Q330 275 301 242Z" fill="#49200e"/>`
 const art=neck+`<g transform="translate(${120+dx} ${1+dy}) scale(.74) rotate(${-3*c.head} 259 290)">${portrait(c)}</g>`
 return svg([720,770],'140 -30 360 385',art)
}
async function torso(dest){
 const dir='assets/characters/rune/ink/'
 const raw=await sharp(dir+'matte.png').greyscale().raw().toBuffer()
 const mask=svg([640,1280],'0 0 640 1280','<path fill="white" d="M0 240H274L275 293L360 345L380 332L370 322L372 283Q400 274 411 274L465 242H640V1280H0Z"/>')
 const torso=await sharp(dir+'stevan.webp').joinChannel(raw,{raw:{width:1024,height:1536,channels:1}}).png().toBuffer()
 await sharp(torso).extract({left:160,top:0,width:640,height:1280}).composite([{input:mask,blend:'dest-in'}]).png().toFile(dest+'/body.png')
}
async function run(){
 const dir=process.argv[2],batch=JSON.parse(fs.readFileSync(dir+'/takes.json'))
 await torso(dir)
 for(let i=0;i<batch.length;i+=6){
  await Promise.all(batch.slice(i,i+6).map(row=>sharp(head(row)).png({compressionLevel:1}).toFile(dir+'/'+row.id+'.png')))
 }
}
if(require.main===module)run().catch(err=>{console.error(err);process.exitCode=1})
module.exports={head}
