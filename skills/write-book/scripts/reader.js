'use strict';
const root=document.documentElement, one=s=>document.querySelector(s);
let size=100;
function resize(delta){
  size=Math.max(90,Math.min(200,size+delta));
  root.style.fontSize=size+'%';
  one('#smaller').disabled=size===90;
  one('#larger').disabled=size===200;
}
one('#larger').onclick=()=>resize(10);
one('#smaller').onclick=()=>resize(-10);
one('#theme').onclick=e=>{
  e.currentTarget.setAttribute('aria-pressed',String(root.classList.toggle('night')));
};
document.querySelectorAll('.quiz').forEach(q=>{
  const msg=q.querySelector('[role="status"]'),buttons=Array.from(q.querySelectorAll('.choice'));
  const hint=q.querySelector('.hint'), tip=q.querySelector('.tip');
  const reset=q.querySelector('.reset');
  let helped=false;
  hint.onclick=()=>{helped=true;tip.hidden=false;hint.setAttribute('aria-expanded','true')};
  buttons.forEach((b,i)=>b.onclick=()=>{
    buttons.forEach(el=>el.removeAttribute('data-result'));
    const ok=i===Number(q.dataset.correct);
    b.dataset.result=ok?'yes':'no';
    if(ok)msg.textContent=(helped?q.dataset.guided:q.dataset.good)+' '+q.dataset.why;
    else{helped=true;msg.textContent=q.dataset.retry}
  });
  q.querySelector('.sol').onclick=()=>{helped=true};
  reset.onclick=()=>{
    buttons.forEach(el=>el.removeAttribute('data-result'));
    msg.textContent='';tip.hidden=true;hint.setAttribute('aria-expanded','false');
    helped=true;buttons[0].focus()
  }
});
function locate(){
  document.querySelectorAll('nav a').forEach(a=>{
    if(a.hash===location.hash)a.setAttribute('aria-current','location');
    else a.removeAttribute('aria-current');
  });
}
window.addEventListener('hashchange',locate);locate();
