// Registered 3/4-view mouth drawings. Blend control points, never the opacity
// of two mouths. Coordinates are in the portrait's 512-unit space.
//                 center, half-width, top, gap, curvature, corners, teeth, tongue, chin
const keys={
 X: [368,31,300, 0,.46, 2,   0,0,0],
 A: [369,28,301, 0,.52, 0,   0,0,0],
 B: [369,31,298, 7,.63, 2, 4.7,0,.10],
 C: [369,32,297,14,.66, 1, 5.2,2,.32],
 D: [368,29,295,24,.69, 4, 5.4,6,.63],
 E: [372,22,296,18,.86, 7, 2.3,3,.49],
 F: [375,14,299,10,.97, 5,   0,0,.20],
 G: [369,28,298, 5,.65, 1, 5.2,0,.06],
 H: [369,29,297,12,.69, 2, 4.4,8,.25]
}
function shape(v){
 const a=keys.X.map((_,i)=>Object.entries(v.weights).reduce((n,[key,k])=>n+keys[key][i]*k,0))
 const intensity=.84+.18*v.energy
 a[3]*=intensity
 a[8]*=intensity
 return a
}
function lips(v,smile,model){
 const [x,r,y,h,bow,corners,tooth,tongue]=model
 const seal=v.weights.A,bite=v.weights.G,round=v.weights.F+.66*v.weights.E
 const l=x-r,b=x+r
 const yl=y+corners-7*smile+1,yr=y+corners*.56-4*smile-1
 const k=r*bow
 const top=`M${l} ${yl}C${x-k} ${y+.6} ${x+k} ${y-1.9} ${b} ${yr}`
 const boundary=top+`C${x+k} ${y-1.9+h*1.32} ${x-k} ${y+.6+h*1.32} ${l} ${yl}Z`
 const gum=y+Math.min(tooth,h*.85)-1
 const tip=y+h-tongue
 return `<defs><clipPath id="speechWindow"><path d="${boundary}"/></clipPath></defs>
 <path d="M${l-2} ${yl} Q${x+3} ${y+h*1.5+5} ${b+2} ${yr}Q${x} ${y+h*1.5+11+bite} ${l-2} ${yl}" fill="#b2603a" opacity="${.27+.17*round}"/>
 <path d="${boundary}" fill="url(#cavity)"/>
 <g clip-path="url(#speechWindow)">
  <path d="M335 330Q${x+4} ${tip-13} ${x+16} ${tip}Q${x+27} ${tip+4} 403 332Z" fill="#b84b35" opacity="${Math.min(1,tongue*.58)}"/>
  <path d="M${x-r*.82} 282L${x+r*.92} 282L${x+r*.86} ${gum-2} Q${x+3} ${gum+2.4} ${x-r*.76} ${gum-1}Z" fill="#fff0d8" opacity="${Math.min(1,tooth*.56)}"/>
 </g>
 <path d="${boundary}" stroke="#3d1a10" stroke-width="${1.75+.61*seal}" fill="none"/>
 <path d="${top}" stroke="#351709" stroke-width="2.05" fill="none"/>
 <path d="M${l-1.5} ${yl+2}q-1.7 -3 3 -5" stroke="#723a22" stroke-width="1.1" opacity="${.38+smile*.37}" fill="none"/>`
}
module.exports={shape,lips}
