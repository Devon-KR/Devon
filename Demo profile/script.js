// 간단한 UI 스크립트
document.addEventListener('DOMContentLoaded', ()=>{
  // Smooth scroll for nav
  document.querySelectorAll('header nav a').forEach(a=>{
    a.addEventListener('click', e=>{
      e.preventDefault(); const id = a.getAttribute('href'); const el = document.querySelector(id); if(el) el.scrollIntoView({behavior:'smooth'});
    });
  });

  // Make iframe responsive: keep 16:9 aspect
  const iframe = document.getElementById('simtosVideo');
  function resizeVideo(){
    const wrap = iframe.parentElement; const w = wrap.clientWidth; iframe.style.height = `${Math.round(w*9/16)}px`;
  }
  window.addEventListener('resize', resizeVideo); resizeVideo();