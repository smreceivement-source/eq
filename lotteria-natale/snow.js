document.querySelectorAll('.snow').forEach(s=>{let seed=7;const r=()=>(seed=(seed*9301+49297)%233280)/233280;
for(let k=0;k<140;k++){const i=document.createElement('i');const z=2+r()*9;i.style.cssText=`left:${r()*100}%;top:${r()*100}%;width:${z}px;height:${z}px;opacity:${.2+r()*.6}`;s.appendChild(i)}});
