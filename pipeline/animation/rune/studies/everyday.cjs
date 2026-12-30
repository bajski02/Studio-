// Separate acting tracks for the approved Stevan portrait.
// Outputs an SVG at a recording-relative time. Same neutral seam on every take.
const {controls,pose,track}=require('./surprise.cjs')
const lids={
 warm:[
  ['M293 210C305 197 332 192 344 202C339 212 314 215 293 210Z','M285 209C302 193 334 186 348 201C333 194 308 200 296 212Z'],
  ['M383 205C389 192 407 191 411 206C411 214 395 217 383 205Z','M382 205C389 189 409 189 412 208C406 194 389 199 382 205Z']],
 down:[
  ['M293 210C311 213 329 212 344 208C339 224 311 224 293 210Z','M286 208C306 211 332 210 348 205C335 214 310 216 295 212Z'],
  ['M383 210C390 214 404 214 411 210C411 226 393 230 383 210Z','M382 208C393 211 405 211 412 208C408 216 391 217 382 208Z']],
 tight:[
  ['M293 206C306 202 325 205 344 211C338 223 313 219 293 206Z','M285 204C303 199 325 201 348 211C329 209 307 202 295 208Z'],
  ['M383 214C391 208 404 203 411 204C408 216 399 224 383 214Z','M382 214C388 206 404 200 412 203C402 205 392 210 382 214Z']],
 doubt:[
  ['M293 210C305 204 327 203 344 205C340 222 309 222 293 210Z','M285 208C303 201 332 199 348 207C328 205 304 206 296 212Z'],
  ['M383 207C390 194 404 194 411 206C410 226 392 232 383 207Z','M382 207C388 191 405 190 412 207C405 196 392 198 382 207Z']]
}
const expression={
 amused:{
  lids:lids.warm,teeth:true,
  lip:'M332 295C348 299 363 298 377 297C384 297 395 295 400 294C396 301 393 305 389 307C373 314 347 309 332 295Z',
  brows:['M271 187C291 144 305 151 356 159Q367 160 361 179C324 174 302 160 271 187Z','M385 183Q385 163 395 162C408 157 417 158 419 182Q412 170 385 183Z']},
 hurt:{
  lids:lids.down,
  lip:'M338 310C350 300 366 296 378 296C387 296 394 298 399 305C395 302 391 300 386 300C370 298 354 302 338 310Z',
  brows:['M272 190C301 153 315 176 353 151Q364 144 363 165C327 193 308 164 272 190Z','M384 174Q382 147 390 155C406 170 412 167 419 187Q399 188 384 174Z']},
 annoyed:{
  lids:lids.tight,
  lip:'M338 305C353 299 366 299 377 300C386 300 392 299 398 304C393 303 390 303 386 303C370 304 352 302 338 305Z',
  brows:['M271 184C293 146 315 159 360 178Q372 183 361 197C324 188 303 162 271 184Z','M384 198Q381 181 392 177C404 171 412 158 418 179Q406 175 384 198Z']},
 skeptical:{
  lids:lids.doubt,
  lip:'M342 299C352 302 362 302 374 301C386 300 389 298 396 304C391 302 389 302 384 303C369 306 351 306 342 299Z',
  brows:['M271 194C298 159 313 170 356 169Q367 170 360 188C327 191 305 173 271 194Z','M383 176Q379 154 390 149C403 141 409 149 415 171Q401 156 383 176Z']}
}
const names=['listening','amused','surprised','hurt','annoyed','skeptical']
function acting(name,t){
 const base=controls(t)
 if(name==='big-surprise') return base
 if(!names.includes(name))throw Error('Unknown expression '+name)
 let c={eyes:0,brow:0,gaze:0,blink:0,jaw:0,head:0,bun:0,shoulder:0,breath:base.breath*.62}
 // Catch, settle, hold, release. Pause lengths differ across reactions.
 const beat=(a,b,d,f,g=1)=>track(t,[a,0],[b,1],[b+(d-b)*.49,g],[d,g],[f,0])
 const close=start=>track(t,[start,0],[start+.088,1],[start+.123,1],[start+.252,0])
 const shift=beat(.38,.497,1.93,2.075)
 const act={...expression[name],dx:0,dy:0,amount:0,brow:0,squint:0}
 c.acting=act
 if(name==='listening'){
    c.blink=close(1.36)
    act.dx=-3*beat(.67,.775,1.35,1.48)
    c.head=-.12*beat(.8,1.25,1.35,1.92)
 }else if(name==='surprised'){
    c.eyes=base.eyes*.42
    c.brow=base.brow*.46
    c.jaw=base.jaw*.238
    c.gaze=base.gaze*.52
    c.head=base.head*.34
    c.shoulder=base.shoulder*.27
    c.bun=base.bun*.25
    c.blink=base.blink
 }else if(name==='amused'){
    const grin=beat(.46,.96,1.69,2.54,.87)
    act.amount=.86*grin
    act.squint=.78*beat(.42,.92,1.71,2.44,.81)
    act.brow=beat(.33,.75,1.37,2.19,.54)
    act.dy=-2*grin
    c.jaw=.24*grin
    c.blink=close(1.065)
    const exhale=beat(.84,1.105,1.16,1.48)
    c.head=.2*grin-.4*exhale
    c.shoulder=.41*exhale+.095*grin
 }else if(name==='hurt'){
    act.brow=beat(.48,1.09,1.99,2.75,.9)
    act.squint=.89*beat(.49,.93,1.94,2.45)
    act.amount=.89*beat(.68,1.31,2.04,2.73)
    act.dx=-5*shift
    act.dy=6*shift
    c.head=-.64*beat(.58,1.32,1.97,2.86)
    c.shoulder=-.39*beat(.69,1.45,2,2.89)
    c.blink=close(1.89)
 }else if(name==='annoyed'){
    act.brow=.84*beat(.49,.86,1.87,2.52,.94)
    act.squint=.77*beat(.405,.79,1.79,2.23)
    act.amount=.88*beat(.59,1.06,1.88,2.61)
    act.dx=-3.9*shift
    c.head=-.38*beat(.5,.94,1.85,2.67,.83)
    c.shoulder=.28*beat(.61,1.19,1.5,2.54)
    c.blink=close(1.88)
 }else{
    act.brow=beat(.472,.876,1.95,2.6,.9)
    act.squint=.87*beat(.35,.727,1.96,2.35)
    act.amount=beat(.69,1.19,1.84,2.42)
    act.dx=-17*shift; act.farX=-6*shift
    c.head=.405*beat(.57,1,1.89,2.58,.84)
    c.blink=close(1.92)
 }
 return c
}
function take(name,t,width=512,paper=true){return pose(acting(name,t),width,paper)}
module.exports={names,take,acting}
