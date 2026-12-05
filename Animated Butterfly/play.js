/* 10-second looping playback; Space restarts, Escape stops/resumes. */
const canvas=document.querySelector('canvas'), renderer=new Renderer(canvas,canvas.dataset.scene);
let start=performance.now(),raf=0,running=true;
function animate(now){if(!running)return;renderer.draw(((now-start)/1000)%10);raf=requestAnimationFrame(animate);}
function restart(){cancelAnimationFrame(raf);renderer.first.fill(Infinity);renderer.last=-1;renderer.rand=rng(5);start=performance.now();running=true;raf=requestAnimationFrame(animate);}
window.addEventListener('keydown',e=>{if(e.code==='Space'){e.preventDefault();restart();}else if(e.code==='Escape'){e.preventDefault();if(running){running=false;cancelAnimationFrame(raf);renderer.ctx.fillStyle='#000';renderer.ctx.fillRect(0,0,W,H);}else restart();}});
canvas.addEventListener('click',restart);
// Expose a deterministic inspection helper, without changing normal playback.
window.renderAt=(t)=>{running=false;cancelAnimationFrame(raf);renderer.first.fill(Infinity);renderer.last=-1;renderer.draw(t);};
raf=requestAnimationFrame(animate);
